import pandas as pd

from app import create_app
from app.cli import import_hourly
from app.extensions import db
from app.models import EnergyReading, User
from ml.preprocess import clean, to_daily, to_hourly


def test_cleaning_and_hourly_conversion():
    times = pd.date_range("2020-01-01", periods=24 * 60, freq="min")
    series = pd.Series(2.0, index=times)
    series.iloc[5:8] = None
    series = pd.concat([series, series.iloc[:1]])  # one duplicate row
    hourly = to_hourly(clean(series))
    assert len(hourly) == 24 and hourly.iloc[0] == 2.0
    assert to_daily(hourly).iloc[0] == 48.0


def test_import_does_not_duplicate(tmp_path):
    path = tmp_path / "hourly.csv"
    path.write_text("timestamp,energy_kwh\n2020-01-01 00:00:00,1.5\n")
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        user = User(name="T", email="t@example.com", password_hash="x")
        db.session.add(user)
        db.session.commit()
        import_hourly(user, path)
        import_hourly(user, path)
        readings = db.session.scalars(db.select(EnergyReading)).all()
        assert len(readings) == 1 and readings[0].source == "historical"
        db.drop_all()