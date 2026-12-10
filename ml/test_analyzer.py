from fastapi.testclient import TestClient
from ml.classifier import analyze
from ml.service import app

BASELINE = [(101 + i % 9, 0.006 + (i % 5) * 0.001) for i in range(64)]


def test_abstains_with_no_baseline():
    result = analyze((900, 0.2), [])
    assert result["status"] == "insufficient_history"
    assert result["score"] is None and result["assessment"] is None


def test_detects_degradation_and_preserves_normal_sample():
    high = analyze((900, 0.2), BASELINE)
    assert high["assessment"] == "anomalous"
    assert {x["metric"] for x in high["signals"]} == {"latency", "errors"}
    assert high == analyze((900, 0.2), BASELINE)
    normal = analyze((105, 0.008), BASELINE)
    assert normal["assessment"] == "not_flagged"
    assert not normal["signals"]


def test_flat_baseline_and_improvement():
    flat = [(100, 0.01)] * 32
    assert analyze((900, 0.2), flat)["assessment"] == "anomalous"
    assert analyze((30, 0.001), flat)["assessment"] == "not_flagged"


def test_http_validation_and_separate_authentication(monkeypatch):
    client = TestClient(app)
    monkeypatch.delenv("OPS_ANALYZER_TOKEN", raising=False)
    assert client.get("/ready").status_code == 503
    key = "x" * 32
    monkeypatch.setenv("OPS_ANALYZER_TOKEN", key)
    payload = {"current": {"latency": 900, "errors": 0.2}, "history": []}
    assert client.get("/ready").status_code == 200
    assert client.post("/v1/analysis", json=payload).status_code == 401
    header = {"Authorization": "Bearer " + key}
    assert client.post("/v1/analysis", json=payload, headers=header).json()["status"] == "insufficient_history"
    payload["history"] = [{"latency": 100, "errors": 0.01}] * 129
    assert client.post("/v1/analysis", json=payload, headers=header).status_code == 422
    payload["history"] = []
    payload["current"]["errors"] = 1.5
    assert client.post("/v1/analysis", json=payload, headers=header).status_code == 422
