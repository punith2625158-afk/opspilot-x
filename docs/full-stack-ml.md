# Full-stack analyzer

The Java gateway is the only application component reading and writing operational MySQL records. Its authenticated analysis endpoint loads up to 128 earlier unflagged samples for the incident's service. The current point and later telemetry never enter training. The Python service receives bounded numeric data, does not access MySQL, and has no public port. A separate internal token protects the analysis route.

The advisory scorer uses a deterministic [Isolation Forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html) and upper-tail median/MAD explanations. With fewer than 20 samples it abstains. The returned score is not a probability. A signal is not a root-cause diagnosis. Incident admission uses Java’s fixed thresholds and its separate adaptive assessment when available. The advisory analysis shown to users does not perform remediation or modify state. Seasonal calibration, ground-truth measurement, and production load testing are out of scope.

Copy `.env.example` to `.env` and set independent local database, operator and internal analyzer credentials, including a random `OPS_ANALYZER_TOKEN` of at least 32 characters and a different `OPS_JWT_SECRET` of at least 32 bytes. Start `docker compose up --build` and open the dashboard at http://127.0.0.1:8080. This is a local synthetic demo. Do not expose it to the public internet or use real telemetry.

The [Full-stack ML replay](../.github/workflows/full-stack-ml.yml) exercises Angular/nginx routing, Java, MySQL and Python on an isolated GitHub runner. It compares a cold start, normal synthetic load, a spike, later data and an analyzer outage. It also verifies JWT role boundaries, concurrent acknowledgement, and the exact persisted audit trail. To run it without a local shell, open **Actions → Full-stack ML replay → Run workflow** on `main`. A successful run writes a verification summary and does not deploy. Existing MySQL volumes can optionally add `CREATE INDEX idx_service_baseline ON telemetry(service, incident, id)` if the index does not already exist; do not delete a volume to add the index.

## JWT access and simulation worker

The Java gateway requires short-lived signed JWTs for all incident routes. Viewers can read incidents, diagnostics, analysis and job results. Operators and admins can ingest telemetry, transition incidents or queue a simulation. The standalone sandbox in `sandbox/` keeps its own local token mode.

For local use only, load the same `OPS_JWT_SECRET` in your terminal as in Compose and create a token with `python scripts/auth_tokens.py operator`. Paste the result into the dashboard's Access token field. Do not commit the key or print tokens in application logs. This local shared-secret issuer is not a production identity service.

The Java worker processes one fixed simulation result at a time with a transactional MySQL queue. It does not run a shell, call external services or change the incident's state. The request key makes retries idempotent for the same requester. If upgrading an **existing** Compose volume, apply [migration 002](../database/mysql/002_simulation_jobs.sql) to that database before starting this release; initial setup applies it automatically. Do not delete existing volumes or real data.

## Audit identity and archival (schema 003)

New incident transitions record the authenticated JWT subject; legacy entries remain NULL because their actor cannot be reconstructed. Apply [migration 003](../database/mysql/003_actor_archive.sql) once after migration 002 on existing databases, after backing up and stopping gateway writers. Fresh Compose databases apply both at initialization. The migration is additive but not rerunnable; inspect existing columns and indexes before applying a partially completed migration. Do not delete existing volumes.

Completed simulation jobs older than 30 days are moved transactionally into an archive (up to 250 per minute). Archived IDs and request keys remain readable and deduplicated. No queued job is archived. The 10,000 active-row safety cap still applies to recent jobs, so high volume can require a larger capacity policy. Archive storage is intentionally retained, not a complete storage-retention solution. The archive is not tamper-evident or a substitute for backups.

## Request admission

The gateway now retains a process-wide 240-request burst / 40 requests per second safety bucket and an additional 100-request burst / 20 requests per second bucket per verified JWT subject. Subject state is bounded to 1,024 identities, expires after 15 minutes idle and cannot be reset by minting a new token with the same subject. Limits are process-local, not distributed quotas; aggregate protection can still reject unrelated requests during overload.

## Operational monitoring

Operators can read `/api/metrics` for process-local request counts, client/server errors, throttling, mean latency and cumulative latency buckets. The endpoint requires operator authorization and does not cache responses. Metrics reset on restart and contain no request payloads or subject identifiers. Use `/api/ready` for schema readiness and `/api/health` for liveness. Production still requires a durable external metrics collector and alert delivery; do not interpret these counters as historical monitoring.

## Authenticated audit integrity (schema 004)

Apply [migration 004](../database/mysql/004_audit_integrity.sql) once after 003 on an existing database, after backup and stopping writers. Set an independent random `OPS_AUDIT_KEY` of at least 32 bytes; preserve it securely across restarts. Fresh Codespaces initialize it automatically. Existing environments must add it without overwriting existing secrets. New transitions are signed with HMAC-SHA256 over the incident ID, ordinal, prior signature, status transition and actor. The gateway checks continuity before writing and exposes an authenticated `/api/incidents/{id}/audit-integrity` endpoint. Unsigned historical records are reported separately, never retroactively attributed or signed. This is not an immutable external ledger: timestamps are not signed, full rollback or removal of signed history combined with state edits can escape detection, and key compromise permits forgery. Key rotation and independent anchoring are not implemented.
