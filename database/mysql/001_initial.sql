CREATE TABLE IF NOT EXISTS telemetry (
 id BIGINT AUTO_INCREMENT PRIMARY KEY,
 service VARCHAR(80) NOT NULL,
 latency DOUBLE NOT NULL CHECK(latency >= 0 AND latency <= 100000),
 errors DOUBLE NOT NULL CHECK(errors >= 0 AND errors <= 1),
 incident BOOLEAN NOT NULL,
 created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
 INDEX idx_telemetry_incident (incident,id),
 INDEX idx_service_time (service,created_at),
 INDEX idx_service_baseline (service,incident,id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS incident_state (
 incident_id BIGINT PRIMARY KEY,
 status ENUM('acknowledged','resolved') NOT NULL,
 FOREIGN KEY (incident_id) REFERENCES telemetry(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS incident_audit (
 id BIGINT AUTO_INCREMENT PRIMARY KEY,
 incident_id BIGINT NOT NULL,
 previous ENUM('open','acknowledged','resolved') NOT NULL,
 current ENUM('acknowledged','resolved') NOT NULL,
 created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
 FOREIGN KEY (incident_id) REFERENCES telemetry(id),
 INDEX idx_audit_incident (incident_id,id)
) ENGINE=InnoDB;
