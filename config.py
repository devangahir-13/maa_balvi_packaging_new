"""Application configuration. All secrets come from environment variables / .env."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(name, default="0"):
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


def _secret_key():
    """Use SECRET_KEY from the environment, otherwise create a random per-machine key."""
    value = os.getenv("SECRET_KEY", "").strip()
    if value:
        return value
    path = BASE_DIR / "instance" / ".secret_key"
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        return path.read_text().strip()
    value = secrets.token_hex(32)
    path.write_text(value)
    return value


class Config:
    SECRET_KEY = _secret_key()
    DEBUG = _bool("FLASK_DEBUG", "0")
    APP_BASE_URL = os.getenv("APP_BASE_URL", "http://127.0.0.1:5000").rstrip("/")

    # Database
    DB_ENGINE = "mysql"
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "maa_balvi_packaging")
    DB_SQLITE_PATH = str(BASE_DIR / "instance" / "dev.sqlite3")  # only used when DB_ENGINE == "sqlite"

    # Sessions / security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", "0")
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8
    CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB request limit

    # Uploads
    IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
    ATTACHMENT_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "docx", "xlsx"}
    PRIVATE_UPLOAD_FOLDER = str(BASE_DIR / "instance" / "private_uploads")

    # Pagination
    ITEMS_PER_PAGE = 9
    ADMIN_ITEMS_PER_PAGE = 12

    # Mail
    MAIL_SERVER = os.getenv("MAIL_SERVER", "").strip()
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = _bool("MAIL_USE_TLS", "1")
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_FROM = os.getenv("MAIL_FROM", "Maa Balvi Packaging <no-reply@example.com>")
    MAIL_ADMIN = os.getenv("MAIL_ADMIN", "").strip()


class TestConfig(Config):
    TESTING = True
    DEBUG = False
    DB_ENGINE = "sqlite"
    MAIL_SERVER = ""
