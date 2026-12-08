import os
from pathlib import Path
import sys

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

from core.logging_events import logging_config

__all__ = [
    "BASE_DIR",
    "get_from_env",
    "require_env",
    "DEV_INSECURE_SECRET_KEY",
    "SECRET_KEY",
    "ALLOWED_HOSTS",
    "DEBUG",
    "RUNNING_TESTS",
    "INSTALLED_APPS",
    "TELEGRAM_OWNER_ID",
    "TELEGRAM_EXPECTED_OWNER_ID",
    "TELEGRAM_WEBHOOK_SECRET",
    "TELEGRAM_WEBHOOK_HEADER_SECRET",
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
    "PRIVATE_MEDIA_ROOT",
    "TRUSTED_PROXY_IPS",
    "TRUSTED_PROXY_CIDRS",
    "ALLOWED_FILE_EXTENSIONS",
    "LOGGING",
    "LOGIN_URL",
    "LOGIN_REDIRECT_URL",
    "OTP_TOTP_ISSUER",
    "SESSION_COOKIE_AGE",
    "SESSION_SAVE_EVERY_REQUEST",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "TELEGRAM_QUEUE_ALERTS",
    "GIGACHAT_CREDENTIALS",
    "GIGACHAT_SCOPE",
    "GIGACHAT_MODEL",
    "GIGACHAT_AUTH_URL",
    "GIGACHAT_API_URL",
    "GIGACHAT_VERIFY_SSL",
    "GIGACHAT_CA_BUNDLE",
    "DESCRIPTION_AI_PROVIDER",
    "CELERY_BROKER_URL",
    "CELERY_RESULT_BACKEND",
    "CELERY_TASK_ALWAYS_EAGER",
    "CELERY_TASK_TRACK_STARTED",
    "CELERY_RESULT_EXTENDED",
    "CELERY_RESULT_EXPIRES",
    "DJ_CELERY_PANEL_SETTINGS",
    "AUTHENTICATION_BACKENDS",
    "AXES_CLIENT_IP_CALLABLE",
    "AXES_TRUSTED_PROXY_HOST",
    "AXES_FAILURE_LIMIT",
    "AXES_COOLOFF_TIME",
    "AXES_LOCKOUT_PARAMETERS",
    "AXES_RESET_ON_SUCCESS",
    "CACHES",
    "CONTENT_SECURITY_POLICY",
    "CONTENT_SECURITY_POLICY_ADMIN",
    "REST_FRAMEWORK",
]

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv()

# Never hit live Telegram / GigaChat from `manage.py test` even if .env
# has production secrets (override_settings still works in unit tests).
RUNNING_TESTS = os.environ.get("DJANGO_TESTING", "").lower() in (
    "1",
    "true",
    "yes",
) or any(
    arg == "test" or arg.endswith("/pytest") or arg == "pytest"
    for arg in sys.argv
)

DEV_INSECURE_SECRET_KEY = "dev-only-insecure-key-do-not-use-in-production"
MIN_SECRET_KEY_LENGTH = 50
INSECURE_SECRET_KEYS = frozenset(
    {
        "csgo",
        DEV_INSECURE_SECRET_KEY,
        "replace-with-50-plus-random-characters-xxxxxxxxxxxxxxxxxx",
    },
)


def get_from_env(variable, default):
    env_data = os.environ.get(variable, default).lower()
    return env_data in ("true", "yes", "1", "y", "t")


def require_env(variable):
    value = os.environ.get(variable, "").strip()
    if not value:
        raise ImproperlyConfigured(
            f"Environment variable {variable} is required "
            "when DJANGO_DEBUG=False.",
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
            "DJANGO_ALLOWED_HOSTS must not contain '*' "
            "when DJANGO_DEBUG=False.",
        )

    return hosts


# Fail closed: unset DJANGO_DEBUG → False. Local .env must set True explicitly.
DEBUG = get_from_env("DJANGO_DEBUG", "false")

# Docker Compose sets DJANGO_ENFORCE_NO_DEBUG=true so web/worker refuse DEBUG.
if (
    get_from_env("DJANGO_ENFORCE_NO_DEBUG", "false")
    and DEBUG
    and not RUNNING_TESTS
):
    raise ImproperlyConfigured(
        "DJANGO_DEBUG must be False when DJANGO_ENFORCE_NO_DEBUG is set.",
    )

CONTENT_SECURITY_POLICY = ""
CONTENT_SECURITY_POLICY_ADMIN = ""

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

# Lichess account used when importing games / mapping White/Black.
LICHESS_USERNAME = os.environ.get("LICHESS_USERNAME", "serge2k7").strip()


INSTALLED_APPS = [
    "core.apps.CoreConfig",
    "api.apps.ApiConfig",
    "chess.apps.ChessConfig",
    "download.apps.DownloadConfig",
    "experience.apps.ExperienceConfig",
    "incident.apps.IncidentConfig",
    "telegram_bot.apps.TelegramBotConfig",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "two_factor",
    "axes",
    "rest_framework",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_celery_results",
    "dj_control_room_base",
    "dj_celery_panel",
]

# Public portfolio API for Next.js. Auth endpoints stay on session/2FA.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        # Public portfolio GETs (per IP).
        "anon": "120/min",
        # Authenticated non-scoped views.
        "user": "180/min",
        # Lichess import hits external HTTP — keep tight.
        "staff_import": "10/min",
        # Staff-only rating refresh calls Lichess profile API.
        "staff_rating_sync": "6/min",
        # Docker healthcheck is ~4/min on 127.0.0.1;
        # public probes share the nginx container IP.
        "health": "60/min",
        # SergeBot move hits Stockfish — keep tight per IP.
        "sergebot_move": "30/min",
    },
}

LOGIN_URL = "two_factor:login"
LOGIN_REDIRECT_URL = "admin:index"
OTP_TOTP_ISSUER = "tahero4ek.ru"
# Idle timeout for admin/staff: each request refreshes expiry.
# After 1 hour without activity the session cookie dies.
# Override with DJANGO_SESSION_COOKIE_AGE (seconds).
SESSION_COOKIE_AGE = int(
    os.environ.get("DJANGO_SESSION_COOKIE_AGE", str(60 * 60)) or str(60 * 60),
)
SESSION_SAVE_EVERY_REQUEST = True

# Staff /admin/ops/ disk + backup probes (optional overrides).
OPS_DISK_PATH = os.environ.get("OPS_DISK_PATH", "").strip() or None
OPS_BACKUP_DIR = os.environ.get("OPS_BACKUP_DIR", "").strip() or None

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_QUEUE_ALERTS = get_from_env("TELEGRAM_QUEUE_ALERTS", "false")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
# Hard-coded production Owner telegram id. Bot container (non-DEBUG /
# DJANGO_ENFORCE_NO_DEBUG) aborts startup if TELEGRAM_OWNER_ID ≠ this.
TELEGRAM_EXPECTED_OWNER_ID = 0
# Admin bot: Owner telegram id (bootstrap link to first superuser).
TELEGRAM_OWNER_ID = os.environ.get("TELEGRAM_OWNER_ID", "").strip()
# Path secret for POST /telegram/webhook/<secret>/
TELEGRAM_WEBHOOK_SECRET = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "").strip()
# Mandatory in webhook mode: setWebhook secret_token →
# X-Telegram-Bot-Api-Secret-Token. Bot entrypoint refuses empty when
# non-DEBUG; view returns 403 if missing/wrong. Not used by polling.
TELEGRAM_WEBHOOK_HEADER_SECRET = os.environ.get(
    "TELEGRAM_WEBHOOK_HEADER_SECRET",
    "",
).strip()
# Allow bot DMs while DEBUG=True (local webhook tests).
TELEGRAM_BOT_ALLOW_DEBUG = get_from_env("TELEGRAM_BOT_ALLOW_DEBUG", "false")
PUBLIC_SITE_ORIGIN = (
    os.environ.get(
        "PUBLIC_SITE_ORIGIN",
        "https://tahero4ek.ru",
    ).strip()
    or "https://tahero4ek.ru"
)

GIGACHAT_CREDENTIALS = os.environ.get("GIGACHAT_CREDENTIALS", "").strip()
GIGACHAT_SCOPE = os.environ.get(
    "GIGACHAT_SCOPE",
    "GIGACHAT_API_PERS",
).strip()
GIGACHAT_MODEL = os.environ.get("GIGACHAT_MODEL", "GigaChat-3-Ultra").strip()
GIGACHAT_AUTH_URL = os.environ.get(
    "GIGACHAT_AUTH_URL",
    "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
).strip()
GIGACHAT_API_URL = os.environ.get(
    "GIGACHAT_API_URL",
    "https://api.giga.chat/v1/chat/completions",
).strip()
# Local may disable verify for Sber CA quirks; production always verifies.
GIGACHAT_VERIFY_SSL = (
    True if not DEBUG else get_from_env("GIGACHAT_VERIFY_SSL", "true")
)
GIGACHAT_CA_BUNDLE = os.environ.get("GIGACHAT_CA_BUNDLE", "").strip()
DESCRIPTION_AI_PROVIDER = (
    os.environ.get("DESCRIPTION_AI_PROVIDER", "gigachat").strip().lower()
    or "gigachat"
)

if RUNNING_TESTS:
    TELEGRAM_BOT_TOKEN = ""
    TELEGRAM_CHAT_ID = ""
    GIGACHAT_CREDENTIALS = ""

_default_broker = "memory://" if DEBUG else "redis://redis:6379/0"
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", _default_broker)
CELERY_RESULT_BACKEND = os.environ.get(
    "CELERY_RESULT_BACKEND",
    "django-db",
)
CELERY_TASK_ALWAYS_EAGER = get_from_env(
    "CELERY_TASK_ALWAYS_EAGER",
    "true" if DEBUG else "false",
)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TASK_IGNORE_RESULT = False
CELERY_TASK_TRACK_STARTED = True
CELERY_RESULT_EXTENDED = True
CELERY_RESULT_EXPIRES = 7 * 24 * 60 * 60
CELERY_WORKER_HIJACK_ROOT_LOGGER = False
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
DJ_CELERY_PANEL_SETTINGS = {
    "LOAD_DEFAULT_CSS": True,
    "tasks_backend": ("core.celery_panel.HumanCeleryTasksBackend"),
    "SCOPE_PERMISSIONS": {
        "configuration": {"REQUIRE_SUPERUSER": True},
    },
}

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# django-axes: блок после 5 неудач на 30 мин (по IP + username).
# Telegram-алерт о подборе — отдельно, с 3-й попытки (см. core.signals).
AXES_CLIENT_IP_CALLABLE = "core.auth_utils.get_axes_client_ip"
AXES_TRUSTED_PROXY_HOST = os.environ.get("DJANGO_AXES_PROXY_HOST", "").strip()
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
    # Next.js :3000 rewrites /api → Django; Origin is the Next host.
    CSRF_TRUSTED_ORIGINS = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
else:
    # Shared cache for gunicorn workers (axes, brute-force counter).
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.db.DatabaseCache",
            "LOCATION": "django_cache",
        },
    }

MIDDLEWARE = [
    "core.logging_events.RequestIdMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "core.middleware.ContentSecurityPolicyMiddleware",
    "core.backup_lock.MediaBackupWriteMiddleware",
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
                "core.context_processors.csp",
                "core.admin_intro.intro_video_context",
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

# Experience documents — not web-served. Download view only.
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"
PRIVATE_MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

# Honor X-Forwarded-For only when the immediate peer is a trusted proxy.
# Loopback + typical Docker bridge ranges. Nginx overwrites XFF from the
# public edge; do not pin a custom compose subnet (that forced compose down
# and took prod offline). Override via DJANGO_TRUSTED_PROXY_CIDRS if needed.
TRUSTED_PROXY_IPS = ("127.0.0.1", "::1")
_DEFAULT_TRUSTED_PROXY_CIDRS = (
    "127.0.0.1/32",
    "::1/128",
    "172.16.0.0/12",
)
_trusted_cidrs_env = os.environ.get("DJANGO_TRUSTED_PROXY_CIDRS", "").strip()
if _trusted_cidrs_env:
    TRUSTED_PROXY_CIDRS = tuple(
        part.strip() for part in _trusted_cidrs_env.split(",") if part.strip()
    )
else:
    TRUSTED_PROXY_CIDRS = _DEFAULT_TRUSTED_PROXY_CIDRS


ALLOWED_FILE_EXTENSIONS = ["pdf", "doc", "docx", "jpg", "jpeg", "png"]

BACKUP_WRITE_LOCK = os.environ.get("DJANGO_BACKUP_WRITE_LOCK", "").strip()
if BACKUP_WRITE_LOCK and not Path(BACKUP_WRITE_LOCK).exists():
    Path(BACKUP_WRITE_LOCK).touch(mode=0o600)


LOGGING = logging_config(BASE_DIR)


if DEBUG:
    MIDDLEWARE += ("debug_toolbar.middleware.DebugToolbarMiddleware",)
    INSTALLED_APPS += ("debug_toolbar",)
    INTERNAL_IPS = ["127.0.0.1", "localhost"]
else:
    # ===== ОСНОВНЫЕ НАСТРОЙКИ HTTPS =====
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Docker/prod: keep DJANGO_SECURE_SSL_REDIRECT=False — nginx owns
    # HTTP→HTTPS (ssl.conf.template). Django redirect breaks Next SSR
    # calling http://web:8000. Default True only for non-Docker HTTPS.
    # False also while bootstrapping over plain HTTP before DNS/TLS.
    SECURE_SSL_REDIRECT = get_from_env("DJANGO_SECURE_SSL_REDIRECT", "true")
    SESSION_COOKIE_SECURE = get_from_env(
        "DJANGO_SESSION_COOKIE_SECURE",
        "true",
    )
    CSRF_COOKIE_SECURE = get_from_env("DJANGO_CSRF_COOKIE_SECURE", "true")
    # After TLS, enable_tls.sh sets DJANGO_ENFORCE_SECURE_COOKIES=True so a
    # leftover bootstrap False cannot silently ship to production.
    if get_from_env("DJANGO_ENFORCE_SECURE_COOKIES", "false"):
        if not SESSION_COOKIE_SECURE or not CSRF_COOKIE_SECURE:
            raise ImproperlyConfigured(
                "SESSION_COOKIE_SECURE and CSRF_COOKIE_SECURE must be True "
                "when DJANGO_ENFORCE_SECURE_COOKIES is set. "
                "Remove bootstrap False lines from .env (defaults are True) "
                "or run scripts/enable_tls.sh.",
            )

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
    _extra_csrf = os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "")
    if _extra_csrf.strip():
        CSRF_TRUSTED_ORIGINS += [
            origin.strip()
            for origin in _extra_csrf.split(",")
            if origin.strip()
        ]

    # Nonce filled by ContentSecurityPolicyMiddleware ({nonce}).
    # /admin/ uses CONTENT_SECURITY_POLICY_ADMIN (needs unsafe-inline).
    CONTENT_SECURITY_POLICY = (
        "default-src 'self'; "
        "script-src 'self' 'nonce-{nonce}'; "
        "style-src 'self' 'nonce-{nonce}'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "frame-src https://lichess.org https://www.lichess.org; "
        "frame-ancestors 'self'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "object-src 'none'"
    )
    CONTENT_SECURITY_POLICY_ADMIN = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "img-src 'self' data:; "
        "font-src 'self' https://fonts.gstatic.com; "
        "connect-src 'self'; "
        "frame-src https://lichess.org https://www.lichess.org; "
        "frame-ancestors 'self'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "object-src 'none'"
    )

    # ===== ДОПОЛНИТЕЛЬНО =====
    USE_X_FORWARDED_HOST = True
    USE_X_FORWARDED_PORT = True

    SITE_URL = "https://tahero4ek.ru"
