"""Read-only checks for the public, synthetic Render demo."""
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://opspilot-x-sandbox.onrender.com"


def get(path):
    request = Request(BASE + path, headers={"User-Agent": "OpsPilot-public-smoke/1.0"})
    try:
        response = urlopen(request, timeout=30)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, response.headers, response.read(65536)


def main():
    for attempt in range(4):
        try:
            status, _, body = get("/api/health")
            if status == 200:
                health = json.loads(body)
                assert health.get("status") == "ok"
                assert health.get("mode") == "sandbox"
                assert health.get("configured") is True
                break
            if status not in (502, 503, 504):
                raise AssertionError(f"Unexpected health status {status}")
        except (URLError, TimeoutError):
            if attempt == 3:
                raise
        if attempt == 3:
            raise RuntimeError("Public service unavailable after cold-start retry")
        time.sleep(10)
    print("Health: HTTP 200; sandbox configured")
    status, headers, body = get("/api/ready")
    assert status == 200 and json.loads(body).get("status") == "ready"
    assert headers.get("Cache-Control") == "no-store"
    print("Readiness: HTTP 200; database available")
    status, headers, _ = get("/")
    assert status == 200
    assert "frame-ancestors 'none'" in headers.get("Content-Security-Policy", "")
    assert headers.get("X-Content-Type-Options") == "nosniff"
    print("Dashboard: HTTP 200; expected security headers")
    for path in ("/api/incidents", "/api/audit"):
        status, _, _ = get(path)
        assert status == 401, (path, status)
        print(path + ": unauthenticated HTTP 401")
    print("Public read-only smoke passed. Authenticated writes not tested.")


if __name__ == "__main__":
    main()
