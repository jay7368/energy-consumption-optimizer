from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Appliance
from ..services.energy import DEFAULT_TARIFF, parse_number, summarize

appliances_bp = Blueprint("appliances", __name__, url_prefix="/appliances")


@appliances_bp.get("/")
@login_required
def index():
    tariff = session.get("tariff", DEFAULT_TARIFF)
    return render_template("appliances.html", tariff=tariff,
                           summary=summarize(current_user.appliances, tariff))


@appliances_bp.post("/add")
@login_required
def add():
    name = request.form.get("name", "").strip()
    power = parse_number(request.form.get("power_watts"), 1, 20000)
    hours = parse_number(request.form.get("hours_per_day"), 0, 24)
    if not name or len(name) > 80 or power is None or hours is None:
        flash("Enter a name, power of 1 to 20000 W and 0 to 24 hours.", "danger")
    else:
        db.session.add(Appliance(user_id=current_user.id, name=name,
                                 power_watts=power, hours_per_day=hours))
        db.session.commit()
        flash("Appliance added.", "success")
    return redirect(url_for("appliances.index"))


@appliances_bp.post("/<int:appliance_id>/delete")
@login_required
def delete(appliance_id):
    # Filtering by user_id stops one user deleting another user's appliance.
    item = db.session.scalar(db.select(Appliance).filter_by(id=appliance_id, user_id=current_user.id))
    if item is None:
        abort(404)
    db.session.delete(item)
    db.session.commit()
    flash("Appliance removed.", "success")
    return redirect(url_for("appliances.index"))


@appliances_bp.post("/tariff")
@login_required
def set_tariff():
    tariff = parse_number(request.form.get("tariff"), 0.1, 100)
    if tariff is None:
        flash("Enter a tariff between 0.1 and 100.", "danger")
    else:
        session["tariff"] = tariff
    return redirect(url_for("appliances.index"))