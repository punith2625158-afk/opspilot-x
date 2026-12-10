"""Replay a synthetic incident through nginx -> Java -> MySQL -> Python."""
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8080"
from auth_tokens import mint

OPERATOR = mint("operator")
VIEWER = mint("viewer")


def call(path, expected=200, payload=None, auth=True, access_token=None):
    headers = {"Authorization": "Bearer " + (access_token or OPERATOR)} if auth else {}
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
    row = next(x for x in call("/api/incidents") if x["service"] == "synthetic-payments" and x["latency"] == 900)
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
call(path, expected=401, access_token=mint("operator", audience="wrong-service"))
call(path, expected=401, access_token=mint("operator", issued=int(time.time()) - 1200))
assert call(path, access_token=VIEWER)["status"] == "scored"
call("/api/telemetry", expected=403, access_token=VIEWER, payload={"service":"viewer","latency":100,"errors":0})
call("/api/incidents/999999999/analysis", expected=404)
result = call(path)
assert result["status"] == "scored" and result["assessment"] == "anomalous", result
assert result["baseline_count"] == 24, result
assert {x["metric"] for x in result["signals"]} == {"latency", "errors"}
assert next(x for x in call("/api/incidents") if x["id"] == row["id"])["status"] == "open"
print("Replay passed: cold-start abstention, scoped historical baseline, anomaly, auth and read-only behavior.")

queue = f"/api/incidents/{row['id']}/simulation-jobs"
request = {"requestKey": "synthetic-worker-check"}
call(queue, expected=403, payload=request, access_token=VIEWER)
call(queue, expected=400, payload={"requestKey": "short"})
first = call(queue, expected=202, payload=request)
again = call(queue, expected=202, payload=request)
assert first["id"] == again["id"] and first["requestedBy"] == "sandbox-operator"
call(queue, expected=409, payload=request, access_token=mint("operator", subject="separate-operator"))
deadline = time.monotonic() + 15
while True:
    job = call(f"{queue}/{first['id']}", access_token=VIEWER)
    if job["status"] == "completed":
        break
    assert time.monotonic() < deadline, job
    time.sleep(0.5)
assert job["result"] == "SIMULATED_NO_EXTERNAL_EFFECT", job
call(f"/api/incidents/{cold['id']}/simulation-jobs/{first['id']}", expected=404)
assert find_incident("synthetic-payments")["status"] == "open"
print("Worker replay passed: signed roles, idempotent enqueue, audit subject, fixed dry-run result, and unchanged incident state.")
