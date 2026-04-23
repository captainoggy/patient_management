"""
Django settings — 12-factor style via environment variables for Docker and CI.
"""

import logging
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent.parent

# `python manage.py test` — disable API throttling so large test runs never hit rate limits.
RUNNING_TESTS = len(sys.argv) > 1 and sys.argv[0].endswith("manage.py") and sys.argv[1] == "test"

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "dev-only-change-in-production-not-secret",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "true").lower() in ("1", "true", "yes")

raw_hosts = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,api")
ALLOWED_HOSTS = [h.strip() for h in raw_hosts.split(",") if h.strip()]

# Render injects RENDER_EXTERNAL_HOSTNAME (and RENDER_EXTERNAL_URL) for the real *.onrender.com host, which
# can differ from a guessed name in a blueprint. Append whenever present (do not require RENDER=true; some
# container runs have been seen without that flag set).
_render_host = (os.environ.get("RENDER_EXTERNAL_HOSTNAME") or "").strip()
if not _render_host:
    _ext_url = (os.environ.get("RENDER_EXTERNAL_URL") or "").strip()
    if _ext_url:
        _render_host = (urlparse(_ext_url).netloc or "").strip()
if _render_host and _render_host not in ALLOWED_HOSTS:
    ALLOWED_HOSTS = [*ALLOWED_HOSTS, _render_host]

INSTALLED_APPS = [
    "corsheaders",
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "clinics",
    "clinicians",
    "patients",
    "appointments",
    "accounts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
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

WSGI_APPLICATION = "config.wsgi.application"

_db_engine = os.environ.get("DJANGO_DB_ENGINE", "postgresql")
if _db_engine == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / os.environ.get("SQLITE_PATH", "db.sqlite3"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "patient_mgmt"),
            "USER": os.environ.get("POSTGRES_USER", "patient_mgmt"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "patient_mgmt"),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

_fixed_clinic = os.environ.get("DJANGO_FIXED_CLINIC_ID", "").strip()
FIXED_CLINIC_ID = int(_fixed_clinic) if _fixed_clinic.isdigit() else None

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework.authentication.SessionAuthentication",),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
    "DEFAULT_PARSER_CLASSES": ("rest_framework.parsers.JSONParser",),
    "DEFAULT_PAGINATION_CLASS": "config.pagination.StandardPageNumberPagination",
}
if not RUNNING_TESTS:
    REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = (
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.AnonRateThrottle",
    )
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
        "user": "1000/hour",
        "anon": "100/minute",
    }

# Browser UI is same-origin with the API (Vite proxy in dev, nginx in Docker). Include
# :8000 so Django admin works when the API is reached directly (e.g. published api:8000).
_raw_csrf_trusted = os.environ.get(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,"
    "http://localhost:8080,http://127.0.0.1:8080,"
    "http://localhost:8000,http://127.0.0.1:8000",
)
CSRF_TRUSTED_ORIGINS = [o.strip() for o in _raw_csrf_trusted.split(",") if o.strip()]

# Cross-origin SPA: comma-separated origins in DJANGO_CORS_ALLOWED_ORIGINS (e.g. https://….vercel.app).
_cors_origins = os.environ.get("DJANGO_CORS_ALLOWED_ORIGINS", "")
CORS_ALLOWED_ORIGINS = [o.strip() for o in _cors_origins.split(",") if o.strip()]
CORS_ALLOW_CREDENTIALS = bool(CORS_ALLOWED_ORIGINS)

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"

LOGGING: dict = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "std": {
            "format": "{levelname} {asctime} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "std",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO"),
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}
logging.captureWarnings(True)

# django-jazzmin — install "jazzmin" before django.contrib.admin in INSTALLED_APPS.
JAZZMIN_SETTINGS = {
    "site_title": "Clinic admin",
    "site_header": "Patient management",
    "site_brand": "Care1",
    "welcome_sign": "Sign in to manage clinics, patients, staff, and visits.",
    "copyright": "Internal / demo use",
    "search_model": ["auth.User"],
    "topmenu_links": [
        {"name": "API health", "url": "/api/v1/health/", "new_window": True},
    ],
    "show_sidebar": True,
    "navigation_expanded": False,
    "order_with_respect_to": [
        "clinics",
        "patients",
        "appointments",
        "clinicians",
        "auth",
    ],
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.Group": "fas fa-users",
        "patients.Patient": "fas fa-user-injured",
        "appointments.Appointment": "fas fa-calendar-check",
        "clinicians.Clinician": "fas fa-user-md",
        "clinics.Clinic": "fas fa-hospital",
    },
    "default_icon_parents": "fas fa-folder-open",
    "default_icon_children": "fas fa-dot-circle",
    "related_modal_active": True,
    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {
        "auth.user": "collapsible",
        "auth.group": "vertical_tabs",
    },
    "show_ui_builder": False,
}

JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "footer_small_text": False,
    "body_small_text": False,
    "brand_small_text": False,
    "brand_colour": "#1d4ed8",
    "accent": "accent-primary",
    "navbar": "navbar-dark",
    "navbar_fixed": False,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": True,
    "sidebar": "sidebar-dark-primary",
    "sidebar_nav_child_indent": True,
    "sidebar_nav_flat_style": True,
    "theme": "flatly",
    "dark_mode_theme": "darkly",
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-outline-secondary",
    },
}

# Render / Vercel-style HTTPS behind a reverse proxy (set only for real TLS deployments).
if os.environ.get("DJANGO_HTTPS_DEPLOYMENT", "").lower() in ("1", "true", "yes"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    if os.environ.get("DJANGO_CROSS_SITE_COOKIES", "").lower() in ("1", "true", "yes"):
        # Cross-site credentialed fetches (e.g. Vercel → Render) need SameSite=None.
        SESSION_COOKIE_SAMESITE = "None"
        CSRF_COOKIE_SAMESITE = "None"
    if os.environ.get("DJANGO_SECURE_SSL_REDIRECT", "1").lower() in ("1", "true", "yes"):
        SECURE_SSL_REDIRECT = True
    _hsts = int(os.environ.get("DJANGO_SECURE_HSTS_SECONDS", "31536000"))
    if _hsts > 0:
        SECURE_HSTS_SECONDS = _hsts
        SECURE_HSTS_INCLUDE_SUBDOMAINS = os.environ.get("DJANGO_HSTS_SUBDOMAINS", "1").lower() in (
            "1",
            "true",
            "yes",
        )
        if os.environ.get("DJANGO_HSTS_PRELOAD", "").lower() in ("1", "true", "yes"):
            SECURE_HSTS_PRELOAD = True
