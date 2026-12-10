# Database rollout

MySQL 8.4 schema is staged in `mysql/001_initial.sql`. Run `docker compose up -d mysql` after setting strong unique passwords in a local `.env` file. Do not commit credentials.

The existing Python API still uses SQLite. MySQL is not yet connected to application requests. Initialization SQL runs only for a new MySQL volume; subsequent schema changes require a migration runner. Do not delete an existing volume to apply changes.

Release gates: MySQL integration tests, transaction concurrency tests, backup and restore validation, migration of existing SQLite records, and successful full-stack CI.
