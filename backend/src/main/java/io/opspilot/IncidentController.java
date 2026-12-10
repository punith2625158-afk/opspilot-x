package io.opspilot;
import java.util.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
@RestController
@RequestMapping("/api")
public class IncidentController {
 private final JdbcTemplate db;
 private final String token;
 public IncidentController(JdbcTemplate db,@Value("${OPS_TOKEN:}") String token){this.db=db;this.token=token;}
 private void authorize(String header){
  if(token.isBlank()) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
  if(!MessageDigest.isEqual(("Bearer "+token).getBytes(StandardCharsets.UTF_8),header.getBytes(StandardCharsets.UTF_8))) throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
 }
 @GetMapping("/health") public Map<String,String> health(){return Map.of("status","ok");}
 @GetMapping("/incidents") public List<Map<String,Object>> incidents(@RequestHeader(value="Authorization",defaultValue="") String header){
  authorize(header);
  return db.queryForList("SELECT t.id,t.service,t.latency,t.errors,t.created_at,COALESCE(s.status,'open') AS status FROM telemetry t LEFT JOIN incident_state s ON s.incident_id=t.id WHERE t.incident=TRUE ORDER BY t.id DESC LIMIT 100");
 }
}
