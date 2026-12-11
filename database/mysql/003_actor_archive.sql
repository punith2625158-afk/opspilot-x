-- Apply once, after 002. Historical actors remain unknown.
ALTER TABLE incident_audit ADD COLUMN actor VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin NULL;
ALTER TABLE simulation_jobs ADD INDEX idx_simulation_archive (status, completed_at, id);
-- LIKE copies column order and indexes, but not foreign keys.
CREATE TABLE IF NOT EXISTS simulation_jobs_archive LIKE simulation_jobs;
