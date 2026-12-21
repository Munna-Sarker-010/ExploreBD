import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.auth_service import jwt_auth
from app.data.bangladesh import (
    detect_district,
    suggest_destination_options,
    suggest_destination_district,
)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_headers():
    token = jwt_auth.create_access_token(
        {"sub": "test-user-1", "email": "test@example.com", "name": "Test User"}
    )
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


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


def test_destinations_suggest(client, auth_headers):
    r = client.get(
        "/api/destinations/suggest",
        params={"origin": "Dhaka", "preferences": "hill", "budget": 0},
        headers=auth_headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert "destinations" in data
    assert len(data["destinations"]) >= 3


def test_geocode(client, auth_headers):
    r = client.get("/api/geocode", params={"q": "Dhaka"}, headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "lat" in data and "lng" in data


def test_weather(client, auth_headers):
    r = client.get("/api/weather", params={"location": "Dhaka"}, headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "available" in data or "text" in data


def test_nearby(client, auth_headers):
    r = client.get("/api/nearby", params={"lat": 23.76, "lon": 90.39}, headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "places" in data


def test_detect_district():
    d = detect_district("Dhaka")
    assert d is not None
    assert d["name"] == "Dhaka"


def test_suggest_destination_options_hill():
    opts = suggest_destination_options("Dhaka", "hill", 0, 0)
    assert len(opts) == 3
    names = [o["name"] for o in opts]
    assert names == ["Khagrachhari", "Rangamati", "Bandarban"]


def test_suggest_destination_district_hill():
    d = suggest_destination_district("Dhaka", "hill", 0)
    assert d["name"] == "Khagrachhari"
