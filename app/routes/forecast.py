import json
from pathlib import Path

from flask import Blueprint, flash, redirect, render_template, session, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import EnergyReading, Prediction
from ..services.energy import DAYS_PER_MONTH, DEFAULT_TARIFF
from ..services.timeutil import naive_utc

forecast_bp = Blueprint("forecast", __name__, url_prefix="/forecast")
MODEL_DIR = Path(__file__).resolve().parents[2] / "ml" / "saved_models"


@forecast_bp.get("/")
@login_required
def index():
    rows = db.session.scalars(db.select(Prediction).filter_by(user_id=current_user.id)
                              .order_by(Prediction.target_time)).all()
    total = sum(row.predicted_kwh for row in rows)
    metrics_file = MODEL_DIR / "metrics.json"
    metrics = json.loads(metrics_file.read_text()) if metrics_file.exists() else None
    tariff = session.get("tariff", DEFAULT_TARIFF)
    return render_template(
        "forecast.html", total=total, projected=total * DAYS_PER_MONTH * tariff, metrics=metrics,
        labels=[naive_utc(row.target_time).strftime("%d %b %Y %H:00") for row in rows],
        values=[round(row.predicted_kwh, 3) for row in rows])


@forecast_bp.post("/")
@login_required
def generate():
    # Imported here so the rest of the site starts quickly.
    import joblib
    import pandas as pd

    from ml.features import forecast_next_day

    model_file = MODEL_DIR / "energy_model.joblib"
    readings = db.session.scalars(
        db.select(EnergyReading).filter_by(user_id=current_user.id, source="historical")
        .order_by(EnergyReading.recorded_at.desc()).limit(400)).all()
    if not model_file.exists() or len(readings) < 168:
        flash("Train the model and import at least one week of historical data first.", "warning")
        return redirect(url_for("forecast.index"))

    series = pd.Series({naive_utc(r.recorded_at): r.energy_kwh for r in readings}).sort_index()
    saved = joblib.load(model_file)  # only ever load model files that you trained
    db.session.execute(db.delete(Prediction).filter_by(user_id=current_user.id))
    for time, value in forecast_next_day(saved["model"], series).items():
        db.session.add(Prediction(user_id=current_user.id, target_time=time.tz_localize("UTC").to_pydatetime(),
                                  predicted_kwh=float(value), model_name=saved["name"]))
    db.session.commit()
    return redirect(url_for("forecast.index"))