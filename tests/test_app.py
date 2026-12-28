import pytest

from app import create_app

@pytest.fixture
def client():
    return create_app("testing").test_client()

def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Energy Consumption Optimizer" in response.data

def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}

def test_database_health(client):
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"

def test_unknown_page_returns_404(client):
    assert client.get("/missing").status_code == 404
    