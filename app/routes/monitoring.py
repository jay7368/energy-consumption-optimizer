"""Live monitoring: device keys, the readings API and Socket.IO rooms."""
import hashlib
import secrets

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required
from flask_socketio import join_room

from ..extensions import csrf, db, limiter, socketio
from ..models import EnergyReading, SensorDevice
from ..services.energy import parse_number
from ..services.timeutil import naive_utc

monitoring_bp = Blueprint("monitoring", __name__)
LIVE_SOURCES = ("simulated", "iot")


def hash_key(key):
    # Keys are long and random, so a fast hash is safe and can be searched.
    return hashlib.sha256(key.encode()).hexdigest()


@monitoring_bp.route("/live", methods=["GET", "POST"])
@login_required
def live():
    new_key = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:80] or "Sensor"
        new_key = secrets.token_urlsafe(32)  # shown once, only its hash is stored
        db.session.add(SensorDevice(user_id=current_user.id, name=name, api_key_hash=hash_key(new_key)))
        db.session.commit()
    readings = db.session.scalars(
        db.select(EnergyReading)
        .where(EnergyReading.user_id == current_user.id, EnergyReading.source.in_(LIVE_SOURCES))
        .order_by(EnergyReading.recorded_at.desc()).limit(30)).all()
    history = [to_message(r) for r in reversed(readings)]
    return render_template("live.html", new_key=new_key, history=history,
                           devices=current_user.devices)


def to_message(reading):
    return {"time": naive_utc(reading.recorded_at).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "power_watts": reading.power_watts, "source": reading.source}


@monitoring_bp.post("/api/readings")
@limiter.limit("120 per minute")
@csrf.exempt  # devices have no browser session; they prove identity with a key
def add_reading():
    key = request.headers.get("X-API-Key", "")
    device = db.session.scalar(db.select(SensorDevice).filter_by(api_key_hash=hash_key(key))) if key else None
    if device is None:
        return jsonify(error="Invalid API key"), 401
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}
    power = parse_number(data.get("power_watts"), 0, 50000)
    seconds = parse_number(data.get("interval_seconds"), 1, 3600)
    source = data.get("source")
    if power is None or seconds is None or source not in LIVE_SOURCES:
        return jsonify(error="Send power_watts, interval_seconds (1-3600) and source (simulated or iot)"), 400
    reading = EnergyReading(user_id=device.user_id, device_id=device.id, power_watts=power,
                            energy_kwh=power * seconds / 3_600_000, source=source)
    db.session.add(reading)
    db.session.commit()
    socketio.emit("reading", to_message(reading), to=f"user-{device.user_id}")
    return jsonify(id=reading.id), 201


@socketio.on("connect")
def connect(auth=None):
    if not current_user.is_authenticated:
        return False  # refuse anonymous connections
    join_room(f"user-{current_user.id}")  # users only receive their own readings