package io.opspilot;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.server.ResponseStatusException;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
class LifecycleTest {
 private final JdbcTemplate db=mock(JdbcTemplate.class);
 private final IncidentController c=new IncidentController(db,mock(JwtAccess.class));
 private final String auth="Bearer test";
 @Test void missingLatency(){
  assertEquals(400,assertThrows(ResponseStatusException.class,()->c.ingest(auth,new IncidentController.Telemetry("api",null,.1))).getStatusCode().value());
  verifyNoInteractions(db);
 }
 @Test void validTelemetry(){
  assertEquals(true,c.ingest(auth,new IncidentController.Telemetry("api",900.0,.1)).get("incident"));
  verify(db).update("INSERT INTO telemetry(service,latency,errors,incident) VALUES(?,?,?,?)","api",900.0,.1,true);
 }
 @Test void invalidTarget(){
  assertEquals(400,assertThrows(ResponseStatusException.class,()->c.transition(auth,1,Map.of("status","open"))).getStatusCode().value());
  verifyNoInteractions(db);
 }
 @Test void missingIncident(){
  when(db.queryForList("SELECT id FROM telemetry WHERE id=? AND incident=TRUE FOR UPDATE",1L)).thenReturn(List.of());
  assertEquals(404,assertThrows(ResponseStatusException.class,()->c.transition(auth,1,Map.of("status","acknowledged"))).getStatusCode().value());
 }
 @Test void rejectsSkippingAcknowledgement(){
  when(db.queryForList("SELECT id FROM telemetry WHERE id=? AND incident=TRUE FOR UPDATE",1L)).thenReturn(List.of(Map.of("id",1L)));
  when(db.queryForList("SELECT status FROM incident_state WHERE incident_id=?",1L)).thenReturn(List.of());
  assertEquals(409,assertThrows(ResponseStatusException.class,()->c.transition(auth,1,Map.of("status","resolved"))).getStatusCode().value());
 }
}
