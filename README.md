# OpsPilot X

OpsPilot X is a reliability lab for synthetic telemetry and incident investigation. The development stack and the verified demo are separate so a demo release cannot overwrite ongoing integrations.

| Track | What to run | Status |
| --- | --- | --- |
| **Verified sandbox demo** | [sandbox/](sandbox/) | Python, SQLite and browser dashboard. Investigate an incident and approve simulated recovery. No real infrastructure changes. |
| **Full-stack development** | [compose.yaml](compose.yaml) | Angular, Java gateway and MySQL. This path is under active development and is not the sandbox deployment. |

## Run the full stack in a private browser cloud environment

[GitHub Codespaces setup](docs/codespaces.md) runs the original Compose stack on demand, subject to included usage. This is not permanent hosting; keep the forwarded dashboard private.

## Verified evidence and deployment

- Public **synthetic sandbox**: https://opspilot-x-sandbox.onrender.com (operator token required for incident operations; free-tier SQLite storage is ephemeral).
- Full-stack acceptance evidence: [GitHub Actions](https://github.com/punith2625158-afk/opspilot-x/actions/runs/48581730275). This is an isolated Compose test, not a production deployment.
- Reproducible synthetic evaluation: [benchmark code](ml/test_benchmark.py) and [CI results](https://github.com/punith2625158-afk/opspilot-x/actions/runs/48814745206).

| Method | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| Fixed thresholds | 85.71% | 25.00% | 38.71% |
| Robust MAD | 100% | 95.83% | 97.87% |
| Isolation Forest with robust signal gate | 100% | 95.83% | 97.87% |

The 96 held-out points are synthetic, with 48 anomalies and 48 normal points across four workloads. Isolation Forest matched, but did not outperform, the robust statistical baseline. Measured scorer p95 was 41.77 ms on the referenced GitHub runner; this is not network latency or production throughput. The same workflow later failed at the Docker gateway build because Maven Central returned HTTP 429; the analyzer test step itself passed.

A [bounded API benchmark](scripts/benchmark_fullstack.py) runs only against the disposable loopback Compose environment. In [the verified run](https://github.com/punith2625158-afk/opspilot-x/actions/runs/48815036916), all 60 requests succeeded at a target of 10 requests/s with four workers: p50 5.48 ms, p95 6.57 ms and p99 8.70 ms. It is not a production stress test. The CI-only [backup restore drill](scripts/check_mysql_restore.sh) compares all five synthetic MySQL tables against a separate restored schema; check the latest workflow before treating this drill as passed. Do not publish operator tokens, JWT signing keys, or real telemetry. The public sandbox has no external infrastructure control capability. The private full-stack deployment still requires durable MySQL, managed identity, private service networking and a separate security review.

For the full-stack development setup, copy `.env.example` to `.env`, generate local-only credentials, and use `docker compose up --build`. The dashboard binds to `127.0.0.1:8080`. Do not expose the full-stack development track publicly or use real telemetry in either track.

[Sandbox staging release runbook](sandbox/docs/staging.md)

[Full-stack ML, JWT roles, worker and test runbook](docs/full-stack-ml.md).
