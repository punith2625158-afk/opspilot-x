import pytest
from fastapi.testclient import TestClient
from app import app
@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv("OPS_DB",str(tmp_path/"test.db"))
    monkeypatch.setenv("OPS_TOKEN","test-only-token")
    return TestClient(app)
AUTH={"Authorization":"Bearer test-only-token"}
@pytest.mark.parametrize("path",["/api/incidents"])
def test_read_requires_auth(client,path):
    assert client.get(path).status_code==401
def test_write_requires_auth(client):
    assert client.post("/api/telemetry",json={"service":"api","latency":600,"errors":0}).status_code==401
def test_persistence(client):
    response=client.post("/api/telemetry",headers=AUTH,json={"service":"api","latency":600,"errors":0})
    assert response.status_code==200
    assert response.json()["incident"] is True
    assert client.get("/api/incidents",headers=AUTH).json()[0]["service"]=="api"
@pytest.mark.parametrize("payload",[{"service":"api","latency":-1,"errors":0},{"service":"api","latency":1,"errors":2},{"service":"bad service","latency":1,"errors":0}])
def test_invalid_payload(client,payload):
    assert client.post("/api/telemetry",headers=AUTH,json=payload).status_code==422
def test_missing_secret(client,monkeypatch):
    monkeypatch.delenv("OPS_TOKEN")
    assert client.get("/api/incidents",headers=AUTH).status_code==503
