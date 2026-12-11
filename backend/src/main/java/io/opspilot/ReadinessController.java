package io.opspilot;
import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.ResponseEntity;
@RestController
public class ReadinessController {
 static final List<String> CHECKS = List.of(
  "SELECT COUNT(*) FROM telemetry WHERE id=0",
  "SELECT COUNT(*) FROM incident_state WHERE incident_id=0",
  "SELECT COUNT(integrity_tag) FROM incident_audit WHERE id=0",
  "SELECT COUNT(*) FROM simulation_jobs WHERE id=0",
  "SELECT COUNT(*) FROM simulation_jobs_archive WHERE id=0",
  "SELECT COUNT(*) FROM simulation_queue_guard WHERE id=1"
 );
 private final JdbcTemplate db;
 public ReadinessController(JdbcTemplate db){this.db=db;}
 @GetMapping("/api/ready")
 public ResponseEntity<Map<String,String>> ready(){
  try{
   for(String query:CHECKS) db.queryForObject(query,Long.class);
   // The queue cannot accept jobs without its singleton guard row.
   if(!Long.valueOf(1).equals(db.queryForObject(CHECKS.getLast(),Long.class)))
    return ResponseEntity.status(503).body(Map.of("status","unavailable"));
   return ResponseEntity.ok(Map.of("status","ready"));
  }catch(org.springframework.dao.DataAccessException e){
   return ResponseEntity.status(503).body(Map.of("status","unavailable"));
  }
 }
}
