package io.opspilot;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.server.ResponseStatusException;
import static io.opspilot.JwtAccess.Permission.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.anyString;

class IncidentControllerTest {
    @Test void authorizesBeforeAccessingData() {
        var db = mock(JdbcTemplate.class);
        var auth = new JwtAccess("", "https://opspilot.local", "opspilot-gateway");
        assertEquals(503, assertThrows(ResponseStatusException.class,
            () -> new IncidentController(db, auth).incidents("")).getStatusCode().value());
        verifyNoInteractions(db);
    }
    @Test void viewerCanReadButInvalidTelemetryDoesNotWrite() {
        var db = mock(JdbcTemplate.class);
        var auth = mock(JwtAccess.class);
        var controller = new IncidentController(db, auth);
        when(db.queryForList(anyString())).thenReturn(List.of());
        assertTrue(controller.incidents("Bearer fixture").isEmpty());
        verify(auth).require("Bearer fixture", READ);
        clearInvocations(db);
        assertEquals(400, assertThrows(ResponseStatusException.class,
            () -> controller.ingest("Bearer fixture", new IncidentController.Telemetry("api", null, 0.0)))
            .getStatusCode().value());
        verify(auth).require("Bearer fixture", OPERATE);
        verifyNoInteractions(db);
    }
}
