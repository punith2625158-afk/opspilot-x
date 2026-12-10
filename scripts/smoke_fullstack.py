"""Run against an isolated OpsPilot Compose instance with synthetic data."""
import json
import os
import time
import uuid
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8080"
TOKEN = os.environ["OPS_TOKEN"]
def request(path, payload=None):
    headers = {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"}
    with urlopen(Request(BASE + path, data=None if payload is None else json.dumps(payload).encode(), headers=headers), timeout=5) as response:
        return json.load(response)
def main():
    for attempt in range(30):
        try:
            assert request("/api/ready")["status"] == "ready"
            break
        except (OSError, AssertionError):
            if attempt == 29:
                raise
            time.sleep(2)
    service = "smoke-" + uuid.uuid4().hex
    assert request("/api/telemetry", {"service": service, "latency": 900, "errors": .1})["incident"]
    incident = next(row for row in request("/api/incidents") if row["service"] == service)
    path = "/api/incidents/" + str(incident["id"])
    assert request(path + "/recommendations")["mode"] == "advisory"
    assert request(path + "/transition", {"status": "acknowledged"})["status"] == "acknowledged"
    assert request(path + "/transition", {"status": "resolved"})["status"] == "resolved"
    assert len(request(path + "/audit")) == 2
    print("Full-stack acceptance checks passed")
if __name__ == "__main__":
    main()
