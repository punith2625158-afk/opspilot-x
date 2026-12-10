from fastapi.testclient import TestClient
from diagnostics import app
client = TestClient(app)
def test_latency_recommendation():
    response = client.post("/recommend", json={"latency":900,"errors":0})
    assert response.status_code == 200
    assert response.json()["actions"][0] == "inspect_latency"
def test_invalid_metrics():
    assert client.post("/recommend",json={"latency":-1,"errors":0}).status_code == 422
