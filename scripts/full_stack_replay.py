"""Replay a synthetic incident through nginx -> Java -> MySQL -> Python."""
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8080"
AUTH = "Bearer " + os.environ["OPS_TOKEN"]


def call(path, expected=200, payload=None, auth=True):
    headers = {"Authorization": AUTH} if auth else {}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    req = Request(BASE + path, headers=headers, data=None if payload is None else json.dumps(payload).encode())
    try:
        response = urlopen(req, timeout=10)
    except HTTPError as exc:
        response = exc
    with response:
        body = response.read()
        assert response.status == expected, (path, response.status, expected, body[:500])
        return body if path == "/" else json.loads(body)


def sample(service, latency, errors):
    return call("/api/telemetry", payload={"service": service, "latency": latency, "errors": errors})


def find_incident(service):
    return next(r for r in call("/api/incidents") if r["service"] == service)


if "--outage" in sys.argv:
    row = find_incident("synthetic-payments")
    call(f"/api/incidents/{row['id']}/analysis", expected=503)
    assert sample("after-outage", 102, 0.008)["incident"] is False
    print("Outage check passed: analysis returns 503, while Java and MySQL still accept telemetry.")
    sys.exit(0)

deadline = time.monotonic() + 90
while True:
    try:
        call("/api/incidents")
        break
    except (AssertionError, URLError, TimeoutError):
        if time.monotonic() >= deadline:
            raise
        time.sleep(2)
assert b"app-root" in call("/", auth=False)
assert sample("cold-service", 820, 0.12)["incident"] is True
cold = find_incident("cold-service")
assert call(f"/api/incidents/{cold['id']}/analysis")["status"] == "insufficient_history"
for i in range(24):
    assert sample("synthetic-payments", 101 + i % 7, 0.005 + (i % 5)*0.001)["incident"] is False
for i in range(4):
    sample("unrelated-service", 450, 0.03)
assert sample("synthetic-payments", 900, 0.2)["incident"] is True
row = find_incident("synthetic-payments")
# Future telemetry must not become part of this incident's baseline.
sample("synthetic-payments", 190, 0.032)
path = f"/api/incidents/{row['id']}/analysis"
call(path, expected=401, auth=False)
call("/api/incidents/999999999/analysis", expected=404)
result = call(path)
assert result["status"] == "scored" and result["assessment"] == "anomalous", result
assert result["baseline_count"] == 24, result
assert {x["metric"] for x in result["signals"]} == {"latency", "errors"}
assert find_incident("synthetic-payments")["status"] == "open"
print("Replay passed: cold-start abstention, scoped historical baseline, anomaly, auth and read-only behavior.")
