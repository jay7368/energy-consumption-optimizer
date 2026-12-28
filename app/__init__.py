import logging
import os

from flask import Flask, render_template
from werkzeug.middleware.proxy_fix import ProxyFix

from config import configs

from .extensions import csrf, db, limiter, login_manager, migrate, socketio


def create_app(config_name=None):
    """Application factory: builds and returns a configured Flask app."""
    config_name = config_name or os.getenv("APP_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(configs[config_name])

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY must be set in production.")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    db.init_app(app)
    migrate.init_app(app, db)
    socketio.init_app(app, async_mode="threading")
    csrf.init_app(app)
    limiter.init_app(app)
    if config_name == "production":
        # Render sits in front of the app; read the real visitor address and https.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from . import models  # registers the tables with SQLAlchemy and Flask-Migrate

    from .routes.forecast import forecast_bp
    from .routes.insights import insights_bp
    from .routes.main import main_bp
    from .routes.monitoring import monitoring_bp
    from .routes.appliances import appliances_bp
    from .routes.auth import auth_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(insights_bp)
    app.register_blueprint(forecast_bp)
    app.register_blueprint(monitoring_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(appliances_bp)

    from .cli import register_commands
    register_commands(app)

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if config_name == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    @app.errorhandler(413)
    def too_large(error):
        return render_template("error.html", code=413, message="That request is too large."), 413

    @app.errorhandler(429)
    def too_many(error):
        return render_template("error.html", code=429, message="Too many attempts. Wait a minute."), 429

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("error.html", code=500, message="Something went wrong on the server."), 500

    return app