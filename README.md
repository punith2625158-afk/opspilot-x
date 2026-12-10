# OpsPilot X

OpsPilot X is a reliability lab for synthetic telemetry and incident investigation. The development stack and the verified demo are separate so a demo release cannot overwrite ongoing integrations.

| Track | What to run | Status |
| --- | --- | --- |
| **Verified sandbox demo** | [sandbox/](sandbox/) | Python, SQLite and browser dashboard. Investigate an incident and approve simulated recovery. No real infrastructure changes. |
| **Full-stack development** | [compose.yaml](compose.yaml) | Angular, Java gateway and MySQL. This path is under active development and is not the sandbox deployment. |

For the full-stack development setup, copy `.env.example` to `.env`, generate local-only credentials, and use `docker compose up --build`. The dashboard binds to `127.0.0.1:8080`. Do not expose either track publicly or use real telemetry.

[Sandbox staging release runbook](sandbox/docs/staging.md)

[Full-stack ML, JWT roles, worker and test runbook](docs/full-stack-ml.md).
