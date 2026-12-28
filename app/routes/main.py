from flask import Blueprint, current_app, jsonify, render_template, session
from flask_login import current_user, login_required
from sqlalchemy import func, text

from ..extensions import db
from ..models import EnergyReading, Prediction
from ..services.energy import DAYS_PER_MONTH, DEFAULT_TARIFF, summarize
from ..services.timeutil import naive_utc

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("index.html")


@main_bp.get("/health")
def health():
    """Render calls this to check that the service is alive."""
    return jsonify(status="ok")


@main_bp.get("/health/db")
def database_health():
    """Check that the database answers a simple query."""
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        current_app.logger.exception("Database check failed")
        return jsonify(status="error"), 503
    return jsonify(status="ok", database=db.engine.dialect.name)


def total_kwh(*conditions):
    query = db.select(func.sum(EnergyReading.energy_kwh)).where(
        EnergyReading.user_id == current_user.id, *conditions)
    return db.session.scalar(query) or 0


@main_bp.get("/dashboard")
@login_required
def dashboard():
    tariff = session.get("tariff", DEFAULT_TARIFF)
    rows = db.session.execute(
        db.select(EnergyReading.recorded_at, EnergyReading.energy_kwh)
        .where(EnergyReading.user_id == current_user.id, EnergyReading.source == "historical")
        .order_by(EnergyReading.recorded_at.desc()).limit(24 * 400)).all()
    history = None
    if rows:
        import pandas as pd

        from ..services.analytics import build_dashboard

        series = pd.Series({naive_utc(t): kwh for t, kwh in rows}).sort_index()
        history = build_dashboard(series, tariff)
    predicted = db.session.scalar(db.select(func.sum(Prediction.predicted_kwh))
                                  .where(Prediction.user_id == current_user.id))
    return render_template(
        "dashboard.html", history=history, tariff=tariff,
        summary=summarize(current_user.appliances, tariff),
        history_total=total_kwh(EnergyReading.source == "historical"),
        live_total=total_kwh(EnergyReading.source.in_(("simulated", "iot"))),
        predicted_bill=predicted * DAYS_PER_MONTH * tariff if predicted else None)