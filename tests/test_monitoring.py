import pytest

from app import create_app
from app.extensions import db, socketio
from app.models import EnergyReading, SensorDevice, User
from app.routes.monitoring import hash_key

BODY = {"power_watts": 3600, "interval_seconds": 10, "source": "simulated"}


@pytest.fixture
def app():
    app = create_app("testing")
    app.config["WTF_CSRF_ENABLED"] = False
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.drop_all()


def signed_in(app, email):
    client = app.test_client()
    form = {"name": "Test", "email": email, "password": "secret123"}
    client.post("/register", data=form)
    client.post("/login", data=form)
    return client


def test_readings_api_and_private_updates(app):
    owner, other = signed_in(app, "a@example.com"), signed_in(app, "b@example.com")
    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(email="a@example.com"))
        db.session.add(SensorDevice(user_id=user.id, name="M", api_key_hash=hash_key("key")))
        db.session.commit()
    owner_socket = socketio.test_client(app, flask_test_client=owner)
    other_socket = socketio.test_client(app, flask_test_client=other)
    device = app.test_client()

    assert device.post("/api/readings", json=BODY).status_code == 401
    assert device.post("/api/readings", json=[1], headers={"X-API-Key": "key"}).status_code == 400
    assert device.post("/api/readings", json=BODY, headers={"X-API-Key": "key"}).status_code == 201

    assert owner_socket.get_received()[0]["name"] == "reading"
    assert other_socket.get_received() == []
    with app.app_context():
        assert db.session.scalar(db.select(EnergyReading)).energy_kwh == pytest.approx(0.01)
    assert b"simulated" in owner.get("/live").data


def test_anonymous_socket_is_refused(app):
    assert not socketio.test_client(app).is_connected()