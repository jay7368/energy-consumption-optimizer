"""Database tables. Every user-owned table carries user_id for data isolation."""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db, login_manager


def utcnow():
    return datetime.now(timezone.utc)


class Base(db.Model):
    __abstract__ = True
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


def owner_key():
    return db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
                     nullable=False, index=True)


class User(UserMixin, Base):
    __tablename__ = "users"
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    appliances = db.relationship("Appliance", backref="user", cascade="all, delete-orphan")
    devices = db.relationship("SensorDevice", backref="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Appliance(Base):
    __tablename__ = "appliances"
    user_id = owner_key()
    name = db.Column(db.String(80), nullable=False)
    power_watts = db.Column(db.Float, nullable=False)
    hours_per_day = db.Column(db.Float, nullable=False, default=0)


class SensorDevice(Base):
    __tablename__ = "sensor_devices"
    user_id = owner_key()
    name = db.Column(db.String(80), nullable=False)
    api_key_hash = db.Column(db.String(256))


class EnergyReading(Base):
    __tablename__ = "energy_readings"
    user_id = owner_key()
    device_id = db.Column(db.Integer, db.ForeignKey("sensor_devices.id", ondelete="SET NULL"))
    recorded_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    power_watts = db.Column(db.Float)
    energy_kwh = db.Column(db.Float, nullable=False)
    source = db.Column(db.String(20), nullable=False)  # historical, simulated or iot
    __table_args__ = (db.Index("ix_readings_user_time", "user_id", "recorded_at"),)


class Prediction(Base):
    __tablename__ = "predictions"
    user_id = owner_key()
    target_time = db.Column(db.DateTime(timezone=True), nullable=False)
    predicted_kwh = db.Column(db.Float, nullable=False)
    model_name = db.Column(db.String(50), nullable=False)


class ElectricityBill(Base):
    __tablename__ = "electricity_bills"
    user_id = owner_key()
    month = db.Column(db.Date, nullable=False)
    units_kwh = db.Column(db.Float, nullable=False)
    tariff_per_kwh = db.Column(db.Numeric(8, 2), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)


class Recommendation(Base):
    __tablename__ = "recommendations"
    user_id = owner_key()
    message = db.Column(db.Text, nullable=False)
    estimated_saving_kwh = db.Column(db.Float)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))