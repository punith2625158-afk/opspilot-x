package io.opspilot;

import java.util.Objects;
import java.util.Optional;
import java.util.regex.Pattern;

import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.server.ResponseStatusException;

/** Durable queue for a fixed dry run, with no command, network, or infrastructure execution. */
@Service
public final class SimulationQueue {
    private static final Pattern REQUEST_KEY = Pattern.compile("[A-Za-z0-9_.:-]{8,80}");
    private static final int MAX_PENDING = 250;
    private static final int MAX_RETAINED = 10_000;
    static final String ARCHIVE_INSERT = "INSERT INTO simulation_jobs_archive SELECT * FROM simulation_jobs WHERE status='completed' AND completed_at < UTC_TIMESTAMP(6) - INTERVAL 30 DAY ORDER BY id LIMIT 250";
    static final String ARCHIVE_REMOVE = "DELETE j FROM simulation_jobs j JOIN simulation_jobs_archive a ON a.id=j.id WHERE j.status='completed'";
    private static final String RESULT = "SIMULATED_NO_EXTERNAL_EFFECT";
    private static final String COLUMNS = "id, incident_id, created_by, status, result";
    private static final RowMapper<Job> JOB = (row, n) -> new Job(
        row.getLong("id"), row.getLong("incident_id"), row.getString("created_by"),
        row.getString("status"), row.getString("result"));

    private final JdbcTemplate db;
    private final TransactionTemplate tx;

    public SimulationQueue(JdbcTemplate db, PlatformTransactionManager manager) {
        this.db = db;
        this.tx = new TransactionTemplate(manager);
        this.tx.setIsolationLevel(TransactionDefinition.ISOLATION_READ_COMMITTED);
    }

    public record Job(long id, long incidentId, String requestedBy, String status, String result) {}

    public Job enqueue(long incidentId, String requestKey, String requestedBy) {
        if (requestKey == null || !REQUEST_KEY.matcher(requestKey).matches()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid simulation request key");
        }
        if (requestedBy == null || requestedBy.isBlank() || requestedBy.length() > 255
                || requestedBy.codePoints().anyMatch(Character::isISOControl)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid requester");
        }
        return Objects.requireNonNull(tx.execute(status -> {
            // Serialize admissions across Java instances. Workers never acquire this lock.
            db.queryForObject("SELECT id FROM simulation_queue_guard WHERE id=1 FOR UPDATE", Integer.class);
            var existing = byKey(incidentId, requestKey);
            if (existing.isPresent()) {
                if (!existing.get().requestedBy().equals(requestedBy)) {
                    throw new ResponseStatusException(HttpStatus.CONFLICT, "Simulation request key already used");
                }
                return existing.get();
            }
            if (db.queryForList("SELECT id FROM telemetry WHERE id=? AND incident=TRUE", incidentId).isEmpty()) {
                throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Incident not found");
            }
            int pending = Objects.requireNonNull(db.queryForObject(
                "SELECT COUNT(*) FROM simulation_jobs WHERE status='queued'", Integer.class));
            int retained = Objects.requireNonNull(db.queryForObject("SELECT COUNT(*) FROM simulation_jobs", Integer.class));
            if (pending >= MAX_PENDING || retained >= MAX_RETAINED) {
                throw new ResponseStatusException(HttpStatus.CONFLICT, "Simulation queue is at capacity");
            }
            db.update("INSERT INTO simulation_jobs(incident_id, request_key, created_by) VALUES(?,?,?)",
                incidentId, requestKey, requestedBy);
            return byKey(incidentId, requestKey).orElseThrow();
        }));
    }

    private Optional<Job> byKey(long incidentId, String requestKey) {
        var active = db.query("SELECT " + COLUMNS + " FROM simulation_jobs WHERE incident_id=? AND request_key=?",
            JOB, incidentId, requestKey).stream().findFirst();
        return active.or(() -> db.query("SELECT " + COLUMNS + " FROM simulation_jobs_archive WHERE incident_id=? AND request_key=?",
            JOB, incidentId, requestKey).stream().findFirst());
    }

    public Optional<Job> find(long incidentId, long id) {
        var active = db.query("SELECT " + COLUMNS + " FROM simulation_jobs WHERE incident_id=? AND id=?",
            JOB, incidentId, id).stream().findFirst();
        return active.or(() -> db.query("SELECT " + COLUMNS + " FROM simulation_jobs_archive WHERE incident_id=? AND id=?",
            JOB, incidentId, id).stream().findFirst());
    }

    // Preserve audit data and idempotency when completed jobs age out.
    @Scheduled(fixedDelay = 60000, initialDelay = 60000)
    public void archiveCompleted() {
        tx.executeWithoutResult(status -> {
            db.queryForObject("SELECT id FROM simulation_queue_guard WHERE id=1 FOR UPDATE", Integer.class);
            int copied = db.update(ARCHIVE_INSERT);
            if (copied > 0 && db.update(ARCHIVE_REMOVE) != copied) {
                throw new IllegalStateException("Archive row count mismatch; transaction rolled back");
            }
        });
    }

    @Scheduled(fixedDelay = 1000)
    public void processNext() {
        tx.executeWithoutResult(status -> {
            // Lock and complete one row in the same transaction. On crash the transaction rolls
            // back to queued. Another worker can process the next unlocked row without redoing it.
            var ids = db.query(
                "SELECT id FROM simulation_jobs WHERE status='queued' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED",
                (row, n) -> row.getLong(1));
            if (ids.isEmpty()) return;
            int updated = db.update(
                "UPDATE simulation_jobs SET status='completed', result=?, completed_at=CURRENT_TIMESTAMP(6) WHERE id=? AND status='queued'",
                RESULT, ids.getFirst());
            if (updated != 1) throw new IllegalStateException("Failed to complete locked simulation");
        });
    }
}
