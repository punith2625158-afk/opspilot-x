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

def test_readiness(client):
    assert client.get("/api/ready").status_code==200
def test_recommendations(client):
    incident=client.post("/api/telemetry",headers=AUTH,json={"service":"api","latency":900,"errors":0}).json()
    path=f"/api/incidents/{incident['id']}/recommendations"
    assert client.get(path).status_code==401
    result=client.get(path,headers=AUTH)
    assert result.status_code==200
    assert result.json()["mode"]=="advisory"
    assert result.json()["actions"][0]["name"]=="inspect_latency"
def test_missing_incident(client):
    assert client.get("/api/incidents/999/recommendations",headers=AUTH).status_code==404
