package io.opspilot;
import java.util.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
@RestController
@RequestMapping("/api")
public class IncidentController {
 private final JdbcTemplate db;
 private final JwtAccess auth;
 @Value("${OPS_AUDIT_KEY:}") private String auditKey="";
 public IncidentController(JdbcTemplate db,JwtAccess auth){this.db=db;this.auth=auth;}
 @GetMapping("/health") public Map<String,String> health(){return Map.of("status","ok");}
 @GetMapping("/incidents") public List<Map<String,Object>> incidents(@RequestHeader(value="Authorization",defaultValue="") String header){
  auth.require(header,JwtAccess.Permission.READ);
  return db.queryForList("SELECT t.id,t.service,t.latency,t.errors,t.created_at,COALESCE(s.status,'open') AS status FROM telemetry t LEFT JOIN incident_state s ON s.incident_id=t.id WHERE t.incident=TRUE ORDER BY t.id DESC LIMIT 100");
 }

 public record Telemetry(String service,Double latency,Double errors){}
 @PostMapping("/telemetry") public Map<String,Object> ingest(@RequestHeader(value="Authorization",defaultValue="") String header,@RequestBody Telemetry t){
  auth.require(header,JwtAccess.Permission.OPERATE);
  if(t==null || t.latency()==null || t.errors()==null || t.service()==null || !t.service().matches("[a-zA-Z0-9_.-]{1,80}") || !Double.isFinite(t.latency()) || t.latency()<0 || t.latency()>100000 || !Double.isFinite(t.errors()) || t.errors()<0 || t.errors()>1) throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
  boolean incident=t.latency()>500 || t.errors()>.05;
  if(!incident){
   var history=db.queryForList("SELECT latency FROM telemetry WHERE service=? AND incident=FALSE ORDER BY id DESC LIMIT 100",Double.class,t.service());
   if(history.size()>=20){
    var factory=new org.springframework.http.client.SimpleClientHttpRequestFactory();
    factory.setConnectTimeout(1000);factory.setReadTimeout(1500);
    try{
     var result=org.springframework.web.client.RestClient.builder().requestFactory(factory).build().post().uri(diagnosticsUrl+"/assess").body(Map.of("history",history,"latency",t.latency(),"errors",t.errors())).retrieve().body(Map.class);
     incident=result!=null && Boolean.TRUE.equals(result.get("incident"));
    }catch(org.springframework.web.client.RestClientException e){
     org.slf4j.LoggerFactory.getLogger(IncidentController.class).warn("Adaptive assessment unavailable; fixed thresholds retained");
    }
   }
  }
  db.update("INSERT INTO telemetry(service,latency,errors,incident) VALUES(?,?,?,?)",t.service(),t.latency(),t.errors(),incident);
  return Map.of("incident",incident);
 }

 @PostMapping("/incidents/{id}/transition")
 @org.springframework.transaction.annotation.Transactional
 public Map<String,Object> transition(@RequestHeader(value="Authorization",defaultValue="") String header,@PathVariable long id,@RequestBody Map<String,String> body){
  String actor=auth.require(header,JwtAccess.Permission.OPERATE);
  String target=body==null?null:body.get("status");
  if(!"acknowledged".equals(target)&&!"resolved".equals(target))throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
  var locked=db.queryForList("SELECT id FROM telemetry WHERE id=? AND incident=TRUE FOR UPDATE",id);
  if(locked.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND);
  var states=db.queryForList("SELECT status FROM incident_state WHERE incident_id=?",id);
  String current=states.isEmpty()?"open":states.getFirst().get("status").toString();
  if(current.equals(target))return Map.of("status",current,"changed",false);
  if(!((current.equals("open")&&target.equals("acknowledged"))||(current.equals("acknowledged")&&target.equals("resolved"))))throw new ResponseStatusException(HttpStatus.CONFLICT);
  if(!AuditIntegrity.configured(auditKey))throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Audit signing unavailable");
  var entries=integrityEntries(id);
  var verified=AuditIntegrity.verify(auditKey,id,entries,current);
  if(!verified.valid())throw new ResponseStatusException(HttpStatus.CONFLICT,"Audit integrity check failed");
  String tag=AuditIntegrity.sign(auditKey,id,entries.size()+1,verified.tail(),new AuditIntegrity.Entry(current,target,actor,null));
  if(states.isEmpty())db.update("INSERT INTO incident_state(incident_id,status) VALUES(?,?)",id,target);
  else db.update("UPDATE incident_state SET status=? WHERE incident_id=?",target,id);
  db.update("INSERT INTO incident_audit(incident_id,previous,current,actor,integrity_tag) VALUES(?,?,?,?,?)",id,current,target,actor,tag);
  return Map.of("status",target,"changed",true);
 }
 @GetMapping("/incidents/{id}/audit")
 public List<Map<String,Object>> audit(@RequestHeader(value="Authorization",defaultValue="") String header,@PathVariable long id){
  auth.require(header,JwtAccess.Permission.READ);
  return db.queryForList("SELECT previous,current,created_at,actor FROM incident_audit WHERE incident_id=? ORDER BY id LIMIT 100",id);
 }

 private List<AuditIntegrity.Entry> integrityEntries(long id){
  return db.query("SELECT previous,current,actor,integrity_tag FROM incident_audit WHERE incident_id=? ORDER BY id LIMIT 3",
   (row,n)->new AuditIntegrity.Entry(row.getString(1),row.getString(2),row.getString(3),row.getString(4)),id);
 }
 @GetMapping("/incidents/{id}/audit-integrity")
 @org.springframework.transaction.annotation.Transactional(readOnly=true)
 public Map<String,Object> auditIntegrity(@RequestHeader(value="Authorization",defaultValue="") String header,@PathVariable long id){
  auth.require(header,JwtAccess.Permission.READ);
  if(!AuditIntegrity.configured(auditKey))throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
  var states=db.queryForList("SELECT COALESCE(s.status,'open') AS status FROM telemetry t LEFT JOIN incident_state s ON s.incident_id=t.id WHERE t.id=? AND t.incident=TRUE",id);
  if(states.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND);
  var result=AuditIntegrity.verify(auditKey,id,integrityEntries(id),states.getFirst().get("status").toString());
  return Map.of("valid",result.valid(),"signed",result.signed(),"unsigned",result.unsigned(),
    "scope","transition and actor integrity; not externally anchored");
 }

 @Value("${DIAGNOSTICS_URL:http://diagnostics:8000}") private String diagnosticsUrl;
 @GetMapping("/incidents/{id}/recommendations")
 public Object recommendations(@RequestHeader(value="Authorization",defaultValue="") String header,@PathVariable long id){
  auth.require(header,JwtAccess.Permission.READ);
  var rows=db.queryForList("SELECT latency,errors FROM telemetry WHERE id=? AND incident=TRUE",id);
  if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND);
  var factory=new org.springframework.http.client.SimpleClientHttpRequestFactory();
  factory.setConnectTimeout(2000);factory.setReadTimeout(3000);
  try{return org.springframework.web.client.RestClient.builder().requestFactory(factory).build().post().uri(diagnosticsUrl+"/recommend").body(rows.getFirst()).retrieve().body(Map.class);}
  catch(org.springframework.web.client.RestClientException e){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Diagnostics unavailable");}
 }
}
