package io.opspilot;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.ResponseEntity;
@RestController
public class ReadinessController {
 private final JdbcTemplate db;
 public ReadinessController(JdbcTemplate db){this.db=db;}
 @GetMapping("/api/ready")
 public ResponseEntity<Map<String,String>> ready(){
  try{
   db.queryForObject("SELECT COUNT(*) FROM telemetry WHERE id=0",Long.class);
   return ResponseEntity.ok(Map.of("status","ready"));
  }catch(org.springframework.dao.DataAccessException e){
   return ResponseEntity.status(503).body(Map.of("status","unavailable"));
  }
 }
}
