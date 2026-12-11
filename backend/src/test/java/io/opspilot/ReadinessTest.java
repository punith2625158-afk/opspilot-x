package io.opspilot;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.dao.DataAccessResourceFailureException;
import static org.mockito.Mockito.*;
import static org.junit.jupiter.api.Assertions.*;
class ReadinessTest {
 @Test void ready(){
  var db=mock(JdbcTemplate.class);
  for(String query:ReadinessController.CHECKS) when(db.queryForObject(query,Long.class)).thenReturn(0L);
  when(db.queryForObject(ReadinessController.CHECKS.getLast(),Long.class)).thenReturn(1L);
  assertEquals(200,new ReadinessController(db).ready().getStatusCode().value());
  for(String query:ReadinessController.CHECKS) verify(db,atLeastOnce()).queryForObject(query,Long.class);
 }
 @Test void unavailable(){
  var db=mock(JdbcTemplate.class);
  when(db.queryForObject(ReadinessController.CHECKS.getFirst(),Long.class)).thenThrow(new DataAccessResourceFailureException("offline"));
  assertEquals(503,new ReadinessController(db).ready().getStatusCode().value());
 }
 @Test void missingQueueSchema(){
  var db=mock(JdbcTemplate.class);
  when(db.queryForObject(ReadinessController.CHECKS.get(3),Long.class)).thenThrow(new DataAccessResourceFailureException("missing table"));
  assertEquals(503,new ReadinessController(db).ready().getStatusCode().value());
 }
 @Test void missingQueueGuard(){
  var db=mock(JdbcTemplate.class);
  when(db.queryForObject(ReadinessController.CHECKS.getLast(),Long.class)).thenReturn(0L);
  assertEquals(503,new ReadinessController(db).ready().getStatusCode().value());
 }
}
