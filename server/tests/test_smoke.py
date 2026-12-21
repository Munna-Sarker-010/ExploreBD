import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"


def test_districts(client):
    r = client.get("/api/bangladesh/districts")
    assert r.status_code == 200
    data = r.json()
    assert "districts" in data
    assert len(data["districts"]) == 64


def test_autocomplete(client):
    r = client.get("/api/places/autocomplete", params={"query": "Dhaka", "kind": "origin"})
    assert r.status_code == 200
    data = r.json()
    assert "suggestions" in data
    assert len(data["suggestions"]) > 0