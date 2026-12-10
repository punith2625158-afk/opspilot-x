CREATE TABLE IF NOT EXISTS simulation_queue_guard (
 id TINYINT NOT NULL PRIMARY KEY,
 CONSTRAINT chk_simulation_queue_single_guard CHECK (id = 1)
) ENGINE=InnoDB;

INSERT INTO simulation_queue_guard (id) VALUES (1) ON DUPLICATE KEY UPDATE id = 1;

CREATE TABLE IF NOT EXISTS simulation_jobs (
 id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
 incident_id BIGINT NOT NULL,
 request_key VARCHAR(80) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 created_by VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin NOT NULL,
 status ENUM('queued','completed') NOT NULL DEFAULT 'queued',
 result VARCHAR(64) DEFAULT NULL,
 created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
 completed_at TIMESTAMP(6) NULL DEFAULT NULL,
 CONSTRAINT fk_simulation_job_incident FOREIGN KEY (incident_id) REFERENCES telemetry(id),
 CONSTRAINT chk_simulation_job_status CHECK (
     (status = 'queued' AND result IS NULL AND completed_at IS NULL)
     OR (status = 'completed' AND result IS NOT NULL AND completed_at IS NOT NULL)
 ),
 UNIQUE KEY uq_simulation_request (incident_id, request_key),
 KEY idx_simulation_pending (status, id)
) ENGINE=InnoDB;
