import pytest

from app import create_app
from app.extensions import db
from app.models import User

FORM = {"name": "Test", "email": "test@example.com", "password": "secret123"}


@pytest.fixture
def app():
    app = create_app("testing")
    app.config["WTF_CSRF_ENABLED"] = False
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.drop_all()


def test_password_is_hashed(app):
    app.test_client().post("/register", data=FORM)
    with app.app_context():
        user = db.session.scalar(db.select(User))
        assert user.password_hash != FORM["password"]
        assert user.check_password(FORM["password"])


def test_login_and_logout(app):
    client = app.test_client()
    client.post("/register", data=FORM)
    client.post("/login", data=FORM)
    assert client.get("/dashboard").status_code == 200
    client.post("/logout")
    assert client.get("/dashboard").status_code == 302


def test_wrong_password_is_rejected(app):
    client = app.test_client()
    client.post("/register", data=FORM)
    response = client.post("/login", data={**FORM, "password": "wrongpass"})
    assert b"Wrong email or password" in response.data