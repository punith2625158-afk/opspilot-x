package io.opspilot;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.dao.DataAccessResourceFailureException;
import static org.mockito.Mockito.*;
import static org.junit.jupiter.api.Assertions.*;
class ReadinessTest {
 @Test void ready(){var db=mock(JdbcTemplate.class);when(db.queryForObject("SELECT COUNT(*) FROM telemetry WHERE id=0",Long.class)).thenReturn(0L);assertEquals(200,new ReadinessController(db).ready().getStatusCode().value());}
 @Test void unavailable(){var db=mock(JdbcTemplate.class);when(db.queryForObject("SELECT COUNT(*) FROM telemetry WHERE id=0",Long.class)).thenThrow(new DataAccessResourceFailureException("offline"));assertEquals(503,new ReadinessController(db).ready().getStatusCode().value());}
}
