package io.opspilot;

import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.SimpleTransactionStatus;
import org.springframework.web.server.ResponseStatusException;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

class SimulationQueueTest {
    @Test
    void rejectsInvalidInputsBeforeOpeningATransaction() {
        var db = mock(JdbcTemplate.class);
        var manager = mock(PlatformTransactionManager.class);
        var queue = new SimulationQueue(db, manager);

        assertEquals(400, assertThrows(ResponseStatusException.class,
            () -> queue.enqueue(10, "short", "operator")).getStatusCode().value());
        assertEquals(400, assertThrows(ResponseStatusException.class,
            () -> queue.enqueue(10, "valid-key", "invalid\nsubject")).getStatusCode().value());
        verifyNoInteractions(db, manager);
    }

    @Test
    void completesOnlyTheLockedJobWithAFixedSyntheticResult() {
        var db = mock(JdbcTemplate.class);
        var manager = mock(PlatformTransactionManager.class);
        when(manager.getTransaction(any(TransactionDefinition.class)))
            .thenReturn(new SimpleTransactionStatus(true));
        var queue = new SimulationQueue(db, manager);
        when(db.query(contains("FOR UPDATE SKIP LOCKED"), org.mockito.ArgumentMatchers.<RowMapper<Long>>any()))
            .thenReturn(List.of(17L));
        when(db.update(contains("UPDATE simulation_jobs"), eq("SIMULATED_NO_EXTERNAL_EFFECT"), eq(17L)))
            .thenReturn(1);

        queue.processNext();

        var order = inOrder(db, manager);
        order.verify(manager).getTransaction(any(TransactionDefinition.class));
        order.verify(db).query(contains("FOR UPDATE SKIP LOCKED"), org.mockito.ArgumentMatchers.<RowMapper<Long>>any());
        order.verify(db).update(contains("UPDATE simulation_jobs"), eq("SIMULATED_NO_EXTERNAL_EFFECT"), eq(17L));
        order.verify(manager).commit(any());
        verifyNoMoreInteractions(db);
    }
}
