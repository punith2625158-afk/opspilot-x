package io.opspilot;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import java.util.Map;
@SpringBootApplication
@RestController
public class Gateway {
 private final JdbcTemplate db;
 private final RestClient ai = RestClient.create(System.getenv().getOrDefault("ENGINE_URL","http://localhost:8000"));
 public Gateway(JdbcTemplate db){this.db=db;}
 public static void main(String[] args){SpringApplication.run(Gateway.class,args);}
 @GetMapping("/gateway/health") public Map<String,Object> health(){return Map.of("mysql",db.queryForObject("SELECT 1",Integer.class)==1);}
 @GetMapping("/gateway/incidents") public ResponseEntity<String> incidents(@RequestHeader("Authorization") String auth){return forward("/api/incidents",auth,null);}
 @PostMapping("/gateway/telemetry") public ResponseEntity<String> telemetry(@RequestHeader("Authorization") String auth,@RequestBody Map<String,Object> body){return forward("/api/telemetry",auth,body);}
 private ResponseEntity<String> forward(String path,String auth,Map<String,Object> body){try {var request=ai.method(body==null?HttpMethod.GET:HttpMethod.POST).uri(path).header("Authorization",auth); if(body!=null)request.contentType(MediaType.APPLICATION_JSON).body(body); return request.retrieve().toEntity(String.class);}catch(RestClientResponseException e){return ResponseEntity.status(e.getStatusCode()).contentType(MediaType.APPLICATION_JSON).body(e.getResponseBodyAsString());}}
}
