"""Bounded HTTP benchmark for disposable, loopback-only Compose environments."""
import json
import math
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from auth_tokens import mint

BASE = "http://127.0.0.1:8080"
SAMPLES = 60
REQUESTS_PER_SECOND = 10
WORKERS = 4


def request(path, token):
    start = time.perf_counter()
    try:
        with urlopen(Request(BASE + path, headers={
            "Authorization": "Bearer " + token
        }), timeout=5) as response:
            status = response.status
            response.read()
    except HTTPError as error:
        status = error.code
    return status, (time.perf_counter() - start) * 1000


def summarize(rows):
    times = sorted(elapsed for _, elapsed in rows)
    return {
        "requests": len(rows),
        "status_counts": dict(Counter(status for status, _ in rows)),
        "p50_ms": round(times[math.ceil(len(times) * .50) - 1], 2),
        "p95_ms": round(times[math.ceil(len(times) * .95) - 1], 2),
        "p99_ms": round(times[math.ceil(len(times) * .99) - 1], 2),
    }


def main():
    token = mint("viewer")
    assert request("/api/incidents", token)[0] == 200
    futures = []
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for i in range(SAMPLES):
            deadline = start + i / REQUESTS_PER_SECOND
            time.sleep(max(0, deadline - time.monotonic()))
            futures.append(pool.submit(request, "/api/incidents", token))
        results = [future.result() for future in futures]
    report = summarize(results)
    report.update({"target_rps": REQUESTS_PER_SECOND, "workers": WORKERS,
                   "elapsed_seconds": round(time.monotonic() - start, 2),
                   "scope": "loopback disposable CI; read-only requests; not a stress test"})
    print(json.dumps(report, sort_keys=True))
    assert all(status == 200 for status, _ in results), report


if __name__ == "__main__":
    main()
