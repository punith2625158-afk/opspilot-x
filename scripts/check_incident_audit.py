"""Verify JWT authorization and incident state changes in a disposable Compose stack."""
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from auth_tokens import mint

BASE = "http://127.0.0.1:8080"


def request(path, *, token=None, payload=None, expected=200):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    if payload is not None:
        headers["Content-Type"] = "application/json"
    data = None if payload is None else json.dumps(payload).encode()
    try:
        response = urlopen(Request(BASE + path, data=data, headers=headers), timeout=8)
    except HTTPError as exc:
        response = exc
    with response:
        actual = response.status
        assert actual == expected, f"{path}: expected HTTP {expected}, got {actual}"
        return json.load(response) if actual == 200 else None


def main():
    deadline = time.monotonic() + 90
    while True:
        try:
            assert request("/api/ready")["status"] == "ready"
            break
        except (OSError, AssertionError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(2)

    operator, viewer = mint("operator"), mint("viewer")
    service = "acceptance-" + uuid.uuid4().hex
    telemetry = {"service": service, "latency": 900, "errors": 0.1}

    request("/api/incidents", expected=401)
    request("/api/metrics", expected=401)
    request("/api/metrics", token=viewer, expected=403)
    request("/api/telemetry", token=viewer, payload=telemetry, expected=403)
    assert not any(row["service"] == service for row in request("/api/incidents", token=viewer))

    assert request("/api/telemetry", token=operator, payload=telemetry)["incident"] is True
    incident = next(row for row in request("/api/incidents", token=viewer) if row["service"] == service)
    assert incident["status"] == "open"
    path = f"/api/incidents/{incident['id']}"
    assert request(path + "/recommendations", token=viewer)["mode"] == "advisory"

    def transition(status, token=operator, expected=200):
        return request(path + "/transition", token=token, payload={"status": status}, expected=expected)

    transition("acknowledged", token=viewer, expected=403)
    transition("resolved", expected=409)
    assert request(path + "/audit", token=viewer) == []

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(transition, ("acknowledged", "acknowledged")))
    assert all(i["status"] == "acknowledged" for i in results), results
    assert sorted(i["changed"] for i in results) == [False, True], results
    assert transition("resolved") == {"status": "resolved", "changed": True}
    assert transition("resolved") == {"status": "resolved", "changed": False}

    audit = [(row["previous"], row["current"], row["actor"]) for row in request(path + "/audit", token=viewer)]
    assert audit == [("open", "acknowledged", "sandbox-operator"), ("acknowledged", "resolved", "sandbox-operator")], audit
    proof = request(path + "/audit-integrity", token=viewer)
    assert proof["valid"] and proof["signed"] == 2 and proof["unsigned"] == 0, proof
    request(path + "/audit-integrity", expected=401)
    visible = next(row for row in request("/api/incidents", token=viewer) if row["id"] == incident["id"])
    assert visible["status"] == "resolved"
    metrics = request("/api/metrics", token=operator)
    assert metrics["requests"] > 0 and metrics["client_errors"] >= 3
    assert metrics["latency_le_ms"]["+Inf"] == metrics["requests"]
    assert metrics["scope"] == "single process since startup"
    print("Lifecycle acceptance passed: viewer denied, concurrent acknowledgement applied once, and exactly two audit entries.")


if __name__ == "__main__":
    main()
