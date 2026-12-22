"""Module: settings production.
"""
import os
from .settings import *

DEBUG = False

ALLOWED_HOSTS = [
    x.strip() for x in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if x.strip()
]
if not ALLOWED_HOSTS:
    raise RuntimeError("DJANGO_ALLOWED_HOSTS must be configured in production.")

def _read_secret(name, file_env):
    file_path = os.environ.get(file_env)
    if file_path and os.path.exists(file_path):
        with open(file_path, encoding='utf-8') as fh:
            return fh.read().strip()
    return os.environ.get(name)

SECRET_KEY = _read_secret("DJANGO_SECRET_KEY", "DJANGO_SECRET_KEY_FILE")
if not SECRET_KEY or SECRET_KEY == "dev-only-change-me" or len(SECRET_KEY) < 32:
    raise RuntimeError("A strong DJANGO_SECRET_KEY (or DJANGO_SECRET_KEY_FILE) must be supplied in production.")

# Production database must be PostgreSQL.
if os.environ.get("DB_ENGINE", "postgres").lower() != "postgres":
    raise RuntimeError("Production GIFMIS must use PostgreSQL.")
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": _read_secret("DB_PASSWORD", "DB_PASSWORD_FILE") or os.environ["DB_PASSWORD"],
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        "OPTIONS": {"sslmode": os.environ.get("DB_SSLMODE", "require")},
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME":"django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME":"django.contrib.auth.password_validation.MinimumLengthValidator","OPTIONS":{"min_length":12}},
    {"NAME":"django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME":"django.contrib.auth.password_validation.NumericPasswordValidator"},
]

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"

SESSION_COOKIE_AGE = int(os.environ.get("SESSION_COOKIE_AGE", "1800"))
SESSION_SAVE_EVERY_REQUEST = True

CSRF_TRUSTED_ORIGINS = [
    x.strip() for x in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if x.strip()
]

# Avoid leaking detailed exception pages.
ADMINS = []
MANAGERS = []

# Centralized application logging. In production, handlers should forward to SIEM.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "jsonish": {
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s"
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "jsonish",
        },
    },
    "root": {"handlers":["console"],"level":os.environ.get("LOG_LEVEL","INFO")},
    "loggers": {
        "django.security": {"handlers":["console"],"level":"WARNING","propagate":False},
        "gifmis": {"handlers":["console"],"level":"INFO","propagate":False},
    },
}
