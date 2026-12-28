import logging
import os

from flask import Flask, render_template

from config import configs

from .extensions import csrf, db, login_manager, migrate, socketio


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

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("error.html", code=500, message="Something went wrong on the server."), 500

    return app