"""Check the real sandbox HTTP entry point using synthetic telemetry."""
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = os.environ.get("OPS_SMOKE_URL", "http://127.0.0.1:8000")
TOKEN = os.environ["OPS_TOKEN"]


def call(path, payload=None, *, auth=True, expected=200):
    headers = {"Authorization": f"Bearer {TOKEN}"} if auth else {}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    req = Request(BASE + path, data=None if payload is None else json.dumps(payload).encode(), headers=headers)
    try:
        response = urlopen(req, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        if response.status != expected:
            raise AssertionError(f"{path}: expected {expected}, received {response.status}")
        data = response.read()
        return data if path == "/" else json.loads(data)


assert b"OpsPilot X" in call("/", auth=False)
health = call("/api/health", auth=False)
assert health["mode"] == "sandbox" and health["configured"]
assert call("/api/ready", auth=False) == {"status": "ready", "mode": "sandbox"}
call("/api/incidents", auth=False, expected=401)
incident = call("/api/telemetry", {"service": "ci-synthetic", "latency": 800, "errors": 0.1})
i = incident["id"]
assert call(f"/api/incidents/{i}/diagnosis")["evidence"]["latency_ms"] == 800
route = f"/api/incidents/{i}/simulate"
call(route, {"key": "ci-denied-attempt"}, expected=403)
approval = {"key": "ci-approved-attempt", "approved": True}
assert call(route, approval)["real_changes"] is False
call(route, approval, expected=409)
assert call("/api/audit")[0]["incident"] == i
print("HTTP smoke passed: dashboard, auth, telemetry, diagnosis, approval and audit.")
