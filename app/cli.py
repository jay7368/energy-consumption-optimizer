"""Custom `flask` commands."""
import csv
from datetime import datetime, timezone
from pathlib import Path

import click

from .extensions import db
from .models import EnergyReading, User

HOURLY_FILE = Path(__file__).resolve().parent.parent / "data" / "processed" / "hourly.csv"


def import_hourly(user, path):
    """Replace this user's historical readings with the rows in the CSV file."""
    with open(path, newline="") as file:
        rows = [{
            "user_id": user.id,
            "recorded_at": datetime.fromisoformat(row["timestamp"]).replace(tzinfo=timezone.utc),
            "energy_kwh": float(row["energy_kwh"]),
            "power_watts": float(row["energy_kwh"]) * 1000,  # average over the hour
            "source": "historical",
        } for row in csv.DictReader(file)]
    db.session.execute(db.delete(EnergyReading).filter_by(user_id=user.id, source="historical"))
    if rows:
        db.session.execute(db.insert(EnergyReading), rows)
    db.session.commit()
    return len(rows)


def register_commands(app):
    @app.cli.command("import-data")
    @click.option("--email", required=True, help="Account that will own the readings.")
    def import_data(email):
        user = db.session.scalar(db.select(User).filter_by(email=email.strip().lower()))
        if user is None:
            raise click.ClickException("No account with that email. Register first.")
        if not HOURLY_FILE.exists():
            raise click.ClickException("Run `python -m ml.preprocess` first.")
        click.echo(f"Imported {import_hourly(user, HOURLY_FILE):,} historical readings.")