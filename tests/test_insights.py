from types import SimpleNamespace

import pandas as pd
import pytest

from app import create_app
from app.extensions import db
from app.services.recommendations import appliance_tip
from ml.anomaly import find_anomalies


def test_anomaly_detection_finds_a_spike():
    index = pd.date_range("2020-01-01", periods=24 * 30, freq="h")
    series = pd.Series([1 + (i % 5) * 0.02 for i in range(len(index))], index=index)
    series.iloc[300] = 8.0
    found = find_anomalies(series)
    assert index[300] in found.index and (found.excess > 0).all()


def test_fan_saving_estimate():
    fan = SimpleNamespace(name="Ceiling fan", power_watts=75, hours_per_day=10)
    assert appliance_tip(fan)[1] == pytest.approx(12.0)


def test_insights_page_saves_recommendations():
    app = create_app("testing")
    app.config["WTF_CSRF_ENABLED"] = False
    with app.app_context():
        db.create_all()
    client = app.test_client()
    form = {"name": "T", "email": "t@example.com", "password": "secret123"}
    client.post("/register", data=form)
    client.post("/login", data=form)
    client.post("/appliances/add", data={"name": "AC", "power_watts": "1500", "hours_per_day": "4"})
    page = client.post("/insights/", follow_redirects=True).data.decode()
    assert "10.8 kWh" in page
    with app.app_context():
        db.drop_all()