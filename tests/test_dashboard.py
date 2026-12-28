import pandas as pd

from app import create_app
from app.cli import import_hourly
from app.extensions import db
from app.models import User
from app.services.analytics import build_dashboard


def test_totals_and_bills():
    series = pd.Series(1.0, index=pd.date_range("2020-01-01", "2020-02-29 23:00", freq="h"))
    result = build_dashboard(series, 10)
    assert result["charts"]["daily"]["values"][-1] == 24
    assert result["bills"][0]["bill"] == 29 * 24 * 10
    assert round(result["bills"][0]["change"]) == 0 and 0 <= result["score"] <= 100


def test_dashboard_with_and_without_history(tmp_path):
    app = create_app("testing")
    app.config["WTF_CSRF_ENABLED"] = False
    with app.app_context():
        db.create_all()
    client = app.test_client()
    form = {"name": "T", "email": "t@example.com", "password": "secret123"}
    client.post("/register", data=form)
    client.post("/login", data=form)
    assert b"Import historical data" in client.get("/dashboard").data
    path = tmp_path / "hourly.csv"
    path.write_text("timestamp,energy_kwh\n" + "".join(f"2020-01-01 {h:02d}:00:00,1\n" for h in range(24)))
    with app.app_context():
        import_hourly(db.session.scalar(db.select(User)), path)
    assert b"Bill comparison" in client.get("/dashboard").data
    with app.app_context():
        db.drop_all()