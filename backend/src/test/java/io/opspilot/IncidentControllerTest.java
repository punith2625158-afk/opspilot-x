package io.opspilot;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.server.ResponseStatusException;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.anyString;
import java.util.List;
class IncidentControllerTest {
 @Test void rejectsUnauthorized(){
  var db=mock(JdbcTemplate.class);
  var c=new IncidentController(db,"secret");
  assertEquals(401,assertThrows(ResponseStatusException.class,()->c.incidents("wrong")).getStatusCode().value());
  verifyNoInteractions(db);
 }
 @Test void rejectsMissingConfiguration(){
  var db=mock(JdbcTemplate.class);
  assertEquals(503,assertThrows(ResponseStatusException.class,()->new IncidentController(db,"").incidents("")).getStatusCode().value());
  verifyNoInteractions(db);
 }
 @Test void authorizedQuery(){
  var db=mock(JdbcTemplate.class);
  when(db.queryForList(anyString())).thenReturn(List.of());
  assertTrue(new IncidentController(db,"secret").incidents("Bearer secret").isEmpty());
  verify(db).queryForList(anyString());
 }
}
