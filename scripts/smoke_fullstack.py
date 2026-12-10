"""Run against an isolated OpsPilot Compose instance with synthetic data."""
import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "http://127.0.0.1:8080"
def token(role):
    secret = os.environ["OPS_JWT_SECRET"].encode()
    if len(secret) < 32:
        raise ValueError("Signing key must be at least 32 bytes")
    def encode(value):
        return base64.urlsafe_b64encode(value).rstrip(b"=").decode()
    now = int(time.time())
    header = encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    claims = encode(json.dumps({"sub": "smoke-test", "iss": os.getenv("OPS_JWT_ISSUER", "https://opspilot.local"), "aud": os.getenv("OPS_JWT_AUDIENCE", "opspilot-gateway"), "iat": now, "exp": now + 300, "roles": [role]}).encode())
    body = header + "." + claims
    return body + "." + encode(hmac.new(secret, body.encode(), hashlib.sha256).digest())
def request(path, payload=None, role="operator"):
    headers = {"Authorization": "Bearer " + token(role), "Content-Type": "application/json"}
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
    payload = {"service": service, "latency": 900, "errors": .1}
    request("/api/incidents", role="viewer")
    try:
        request("/api/telemetry", payload, role="viewer")
    except HTTPError as error:
        assert error.code == 403
    else:
        raise AssertionError("Viewer was allowed to ingest telemetry")
    assert request("/api/telemetry", payload)["incident"]
    incident = next(row for row in request("/api/incidents") if row["service"] == service)
    path = "/api/incidents/" + str(incident["id"])
    assert request(path + "/recommendations")["mode"] == "advisory"
    assert request(path + "/transition", {"status": "acknowledged"})["status"] == "acknowledged"
    assert request(path + "/transition", {"status": "resolved"})["status"] == "resolved"
    assert len(request(path + "/audit")) == 2
    print("Full-stack acceptance checks passed")
if __name__ == "__main__":
    main()
