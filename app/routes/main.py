from flask import Blueprint, current_app, jsonify, render_template
from sqlalchemy import text

from ..extensions import db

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