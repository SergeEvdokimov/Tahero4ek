import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

__all__ = [
    "BASE_DIR",
    "get_from_env",
    "require_env",
    "DEV_INSECURE_SECRET_KEY",
    "SECRET_KEY",
    "ALLOWED_HOSTS",
    "DEBUG",
    "INSTALLED_APPS",
    "MIDDLEWARE",
    "ROOT_URLCONF",
    "TEMPLATES",
    "WSGI_APPLICATION",
    "POSTGRE_NAME",
    "POSTGRE_USER",
    "POSTGRE_PASSWORD",
    "POSTGRE_HOST",
    "POSTGRE_PORT",
    "DATABASES",
    "AUTH_PASSWORD_VALIDATORS",
    "LANGUAGE_CODE",
    "TIME_ZONE",
    "USE_I18N",
    "USE_TZ",
    "STATIC_URL",
    "STATICFILES_DIRS",
    "STATIC_ROOT",
    "DEFAULT_AUTO_FIELD",
    "MEDIA_ROOT",
    "MEDIA_URL",
    "ALLOWED_FILE_EXTENSIONS",
    "LOGGING",
    "LOGIN_URL",
    "LOGIN_REDIRECT_URL",
    "OTP_TOTP_ISSUER",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "AUTHENTICATION_BACKENDS",
    "AXES_FAILURE_LIMIT",
    "AXES_COOLOFF_TIME",
    "AXES_LOCKOUT_PARAMETERS",
    "AXES_RESET_ON_SUCCESS",
    "CACHES",
    "CONTENT_SECURITY_POLICY",
]

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv()

DEV_INSECURE_SECRET_KEY = "dev-only-insecure-key-do-not-use-in-production"
MIN_SECRET_KEY_LENGTH = 50
INSECURE_SECRET_KEYS = frozenset({"csgo", DEV_INSECURE_SECRET_KEY})


def get_from_env(variable, default):
    env_data = os.environ.get(variable, default).lower()
    return env_data in ("true", "yes", "1", "y", "t")


def require_env(variable):
    value = os.environ.get(variable, "").strip()
    if not value:
        raise ImproperlyConfigured(
            f"Environment variable {variable} is required when DJANGO_DEBUG=False.",
        )
    return value


def parse_allowed_hosts(raw):
    return [host.strip() for host in raw.split(",") if host.strip()]


def validate_production_secret_key(secret_key):
    if secret_key in INSECURE_SECRET_KEYS:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY is not allowed for production.",
        )
    if len(secret_key) < MIN_SECRET_KEY_LENGTH:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY must be at least "
            f"{MIN_SECRET_KEY_LENGTH} characters when DJANGO_DEBUG=False.",
        )


def validate_production_allowed_hosts(raw):
    hosts = parse_allowed_hosts(raw)
    if not hosts:
        raise ImproperlyConfigured(
            "DJANGO_ALLOWED_HOSTS must not be empty when DJANGO_DEBUG=False.",
        )
    if "*" in hosts:
        raise ImproperlyConfigured(
            "DJANGO_ALLOWED_HOSTS must not contain '*' when DJANGO_DEBUG=False.",
        )
    return hosts


DEBUG = get_from_env("DJANGO_DEBUG", "true")

if DEBUG:
    SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", DEV_INSECURE_SECRET_KEY)
    ALLOWED_HOSTS = parse_allowed_hosts(
        os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost"),
    )
    POSTGRE_NAME = os.environ.get("POSTGRE_NAME", "postgre")
    POSTGRE_USER = os.environ.get("POSTGRE_USER", "postgre")
    POSTGRE_PASSWORD = os.environ.get("POSTGRE_PASSWORD", "password")
    POSTGRE_HOST = os.environ.get("POSTGRE_HOST", "127.0.0.1")
    POSTGRE_PORT = os.environ.get("POSTGRE_PORT", "5432")
else:
    _secret_key = require_env("DJANGO_SECRET_KEY")
    validate_production_secret_key(_secret_key)
    SECRET_KEY = _secret_key
    ALLOWED_HOSTS = validate_production_allowed_hosts(
        require_env("DJANGO_ALLOWED_HOSTS"),
    )
    POSTGRE_NAME = require_env("POSTGRE_NAME")
    POSTGRE_USER = require_env("POSTGRE_USER")
    POSTGRE_PASSWORD = require_env("POSTGRE_PASSWORD")
    POSTGRE_HOST = require_env("POSTGRE_HOST")
    POSTGRE_PORT = require_env("POSTGRE_PORT")


INSTALLED_APPS = [
    "core.apps.CoreConfig",
    "chess.apps.ChessConfig",
    "download.apps.DownloadConfig",
    "experience.apps.ExperienceConfig",
    "homepage.apps.HomepageConfig",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "two_factor",
    "axes",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

LOGIN_URL = "two_factor:login"
LOGIN_REDIRECT_URL = "admin:index"
OTP_TOTP_ISSUER = "tahero4ek.ru"

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# django-axes: блокировка после 5 неудачных попыток на 30 минут (по IP + username).
# Telegram-алерт о подборе — отдельно, с 3-й попытки (см. core.signals).
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 0.5
AXES_LOCKOUT_PARAMETERS = ["ip_address", "username"]
AXES_RESET_ON_SUCCESS = True
AXES_ENABLE_ACCESS_FAILURE_LOG = True

if DEBUG:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "notes-local",
        },
    }
else:
    # Общий кеш для всех gunicorn-воркеров (axes, счётчик brute-force в core.signals).
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.db.DatabaseCache",
            "LOCATION": "django_cache",
        },
    }

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "core.middleware.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "notes.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "notes.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": POSTGRE_NAME,
        "USER": POSTGRE_USER,
        "PASSWORD": POSTGRE_PASSWORD,
        "HOST": POSTGRE_HOST,
        "PORT": POSTGRE_PORT,
        "TEST": {
            "NAME": f"test_{POSTGRE_NAME}",
            "MIRROR": None,
            "SERIALIZE": False,
            "CHARSET": "UTF8",
            "TEMPLATE": "template0",
        },
    },
}


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation.MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


LANGUAGE_CODE = "ru"

TIME_ZONE = "Europe/Moscow"

USE_I18N = True

USE_TZ = True

STATIC_URL = "static/"

STATICFILES_DIRS = [
    BASE_DIR / "static_dev",
]

STATIC_ROOT = BASE_DIR / "static"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/media/"


ALLOWED_FILE_EXTENSIONS = ["pdf", "doc", "docx", "jpg", "jpeg", "png"]

LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "file": {
            "level": "ERROR",
            "class": "logging.FileHandler",
            "filename": LOGS_DIR / "django_error.log",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["file"],
            "level": "ERROR",
            "propagate": True,
        },
    },
}


if DEBUG:
    MIDDLEWARE += ("debug_toolbar.middleware.DebugToolbarMiddleware",)
    INSTALLED_APPS += ("debug_toolbar",)
    INTERNAL_IPS = ["127.0.0.1", "localhost"]
else:
    # ===== ОСНОВНЫЕ НАСТРОЙКИ HTTPS =====
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

    # ===== ЗАЩИТА ОТ АТАК =====
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_REFERRER_POLICY = "same-origin"

    # ===== CSRF И СЕССИИ =====
    CSRF_COOKIE_HTTPONLY = False  # Должно быть False для AJAX!
    SESSION_COOKIE_HTTPONLY = True
    CSRF_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SAMESITE = "Lax"

    SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

    CSRF_TRUSTED_ORIGINS = [
        "https://tahero4ek.ru",
        "https://www.tahero4ek.ru",
    ]

    # Inline scripts/styles в шаблонах chess/experience — второй рубеж после XSS-фиксов.
    CONTENT_SECURITY_POLICY = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "frame-ancestors 'self'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "object-src 'none'"
    )

    # ===== ДОПОЛНИТЕЛЬНО =====
    USE_X_FORWARDED_HOST = True
    USE_X_FORWARDED_PORT = True

    SITE_URL = "https://tahero4ek.ru"
