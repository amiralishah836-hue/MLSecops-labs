import platform
from datetime import datetime

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_returns_welcome_and_timestamp():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data["message"], str) and data["message"]
    assert datetime.fromisoformat(data["timestamp"]).tzinfo is not None


def test_health_contract():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "fastapi-app",
        "version": "1.0.0",
    }


def test_info_contract():
    response = client.get("/info")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "MLSecOps Demo API"
    assert data["version"] == "1.0.0"
    assert isinstance(data["description"], str) and data["description"]


def test_about_contract():
    response = client.get("/about")
    assert response.status_code == 200
    data = response.json()
    assert data["author"] == "Syed Amir Ali Shah"
    assert data["group"] == "MIBI 251"
    assert data["created"] == "2026-12-16"
    assert isinstance(data["purpose"], str) and data["purpose"]


def test_greet_returns_personalized_message_and_timestamp():
    response = client.get("/greet/Amir")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Amir"
    assert "Amir" in data["message"]
    assert datetime.fromisoformat(data["timestamp"]).tzinfo is not None


def test_info_includes_python_version():
    data = client.get("/info").json()
    assert data["python_version"] == platform.python_version()
