import pytest

from app import create_app
from app.extensions import db
from app.models import Appliance
from app.services.energy import daily_kwh, parse_number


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


def test_energy_calculation():
    assert daily_kwh(1000, 2) == 2
    assert parse_number("nan", 0, 24) is None
    assert parse_number("25", 0, 24) is None


def test_add_and_show_cost(app):
    client = signed_in(app, "a@example.com")
    client.post("/appliances/add", data={"name": "Heater", "power_watts": "1000", "hours_per_day": "2"})
    page = client.get("/appliances/").data.decode()
    assert "60.00" in page and "₹480.00" in page


def test_users_cannot_delete_each_others_appliances(app):
    owner = signed_in(app, "a@example.com")
    owner.post("/appliances/add", data={"name": "Fan", "power_watts": "75", "hours_per_day": "8"})
    other = signed_in(app, "b@example.com")
    assert other.post("/appliances/1/delete").status_code == 404
    with app.app_context():
        assert db.session.get(Appliance, 1) is not None