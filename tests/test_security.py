import pytest

from app import create_app
from app.extensions import db
from config import TestingConfig


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.mark.parametrize("path", ["/dashboard", "/appliances/", "/live", "/forecast/", "/insights/"])
def test_private_pages_need_login(app, path):
    response = app.test_client().get(path)
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_form_without_csrf_token_is_rejected(app):
    response = app.test_client().post("/register", data={"email": "a@b.cd"})
    assert response.status_code == 400


def test_security_headers(app):
    headers = app.test_client().get("/").headers
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_oversized_request_is_rejected(app):
    app.config["WTF_CSRF_ENABLED"] = False
    response = app.test_client().post("/login", data={"email": "x" * 70_000})
    assert response.status_code == 413


def test_repeated_login_attempts_are_limited(monkeypatch):
    monkeypatch.setattr(TestingConfig, "RATELIMIT_ENABLED", True)
    app = create_app("testing")
    app.config["WTF_CSRF_ENABLED"] = False
    with app.app_context():
        db.create_all()
    client = app.test_client()
    codes = [client.post("/login", data={"email": "a@b.cd", "password": "no"}).status_code
             for _ in range(11)]
    assert codes[-1] == 429


def test_production_refuses_to_start_without_secret_key(monkeypatch):
    from config import ProductionConfig

    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", None)
    with pytest.raises(RuntimeError):
        create_app("production")