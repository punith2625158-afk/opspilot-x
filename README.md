# OpsPilot X

A sandbox for investigating synthetic service incidents. Submit telemetry, inspect the evidence, approve a simulated recovery and review the audit log. The app never changes real infrastructure. Evidence scores are illustrative, not a measured AI confidence.

## Run the supported demo

Install Python 3.13 and run:

```sh
python -m pip install -r requirements.txt
python -m pytest -q
```

Set a strong local `OPS_TOKEN` (in PowerShell use `$env:OPS_TOKEN`) and start `python -m uvicorn app:app --host 127.0.0.1 --port 8000`. Open http://127.0.0.1:8000, enter the token and submit synthetic telemetry. API docs are at `/docs`. The dashboard keeps the token in a password field rather than persisting it.

Docker alternative: `docker build -t opspilot-sandbox .` then `docker run --rm -e OPS_TOKEN -p 127.0.0.1:8000:8000 opspilot-sandbox`. Pass a token from your shell, not from source control. The default container database is ephemeral; do not enter real telemetry or secrets. GitHub Actions exercises the real HTTP flow in a disposable container.

## Release boundary

Python owns incident state in SQLite. The Java gateway, Angular client and MySQL connectivity check are exploratory and are not required for the supported demo. A clean compile is not proof of an integrated stack. Keep the demo local or in isolated, access-controlled staging. There is no production authentication, tenant isolation, telemetry retention policy or real infrastructure integration. See [architecture and release gates](docs/architecture.md).

## Staging releases

See the [private staging runbook](docs/staging.md) for the GitHub Actions build, approval and Railway setup. Production deployment is not configured.
