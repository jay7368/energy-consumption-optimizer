import os

from dotenv import load_dotenv

load_dotenv()


def database_url():
    """Render gives postgresql://, but SQLAlchemy needs the psycopg 3 driver name."""
    url = os.getenv("DATABASE_URL") or "sqlite:///dev.db"  # SQLite only until Phase 2
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return url.replace(prefix, "postgresql+psycopg://", 1)
    return url


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = database_url()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}  # drop dead connections
    DEBUG = False
    MAX_CONTENT_LENGTH = 64 * 1024  # reject oversized requests
    RATELIMIT_STORAGE_URI = "memory://"  # fine for one Gunicorn worker


class DevelopmentConfig(Config):
    SECRET_KEY = os.getenv("SECRET_KEY") or "dev-only-key"
    DEBUG = True


class TestingConfig(DevelopmentConfig):
    TESTING = True
    RATELIMIT_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


configs = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}