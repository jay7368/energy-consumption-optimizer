from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import EnergyReading, Recommendation
from ..services.energy import DEFAULT_TARIFF, summarize
from ..services.recommendations import CO2_KG_PER_KWH, appliance_tip, usage_tips
from ..services.timeutil import naive_utc

insights_bp = Blueprint("insights", __name__, url_prefix="/insights")


def analyse_history():
    """Return (series, anomalies) for the newest 90 days, or (None, None)."""
    import pandas as pd

    from ml.anomaly import find_anomalies

    readings = db.session.scalars(
        db.select(EnergyReading).filter_by(user_id=current_user.id, source="historical")
        .order_by(EnergyReading.recorded_at.desc()).limit(24 * 90)).all()
    if len(readings) < 168:
        return None, None
    series = pd.Series({naive_utc(r.recorded_at): r.energy_kwh for r in readings}).sort_index()
    return series, find_anomalies(series)


@insights_bp.get("/")
@login_required
def index():
    _, anomalies = analyse_history()
    rows = []
    if anomalies is not None:
        rows = [(time.strftime("%d %b %Y %H:00"), row.energy_kwh, row.typical)
                for time, row in anomalies.sort_values("excess", ascending=False).head(10).iterrows()]
    tips = db.session.scalars(db.select(Recommendation).filter_by(user_id=current_user.id)).all()
    saving = sum(tip.estimated_saving_kwh or 0 for tip in tips)
    monthly = summarize(current_user.appliances, DEFAULT_TARIFF)["monthly_kwh"]
    return render_template("insights.html", anomalies=rows, tips=tips, saving=saving,
                           co2=monthly * CO2_KG_PER_KWH, co2_saved=saving * CO2_KG_PER_KWH,
                           factor=CO2_KG_PER_KWH, has_history=anomalies is not None)


@insights_bp.post("/")
@login_required
def generate():
    series, anomalies = analyse_history()
    tips = [tip for item in current_user.appliances if (tip := appliance_tip(item))]
    if series is not None:
        tips += usage_tips(series, len(anomalies))
    db.session.execute(db.delete(Recommendation).filter_by(user_id=current_user.id))
    for message, saved in tips:
        db.session.add(Recommendation(user_id=current_user.id, message=message,
                                      estimated_saving_kwh=None if saved is None else float(saved)))
    db.session.commit()
    return redirect(url_for("insights.index"))