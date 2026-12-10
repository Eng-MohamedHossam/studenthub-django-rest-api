"""
PRODUCTION settings (PythonAnywhere).

This file is loaded by config/wsgi.py, which is the entry point the
PythonAnywhere web server calls. It is never used by manage.py on your
laptop.

The rule for this file: anything secret or machine-specific comes from an
ENVIRONMENT VARIABLE, never from the source code. If a value is missing we
stop immediately with a clear error, instead of starting with an insecure
default that nobody notices.
"""

import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403


# ---------------------------------------------------------------------------
# Debugging must be off
# ---------------------------------------------------------------------------
# With DEBUG = False, Django shows a plain 500 page instead of a traceback
# that would reveal source code, settings and SQL to visitors.
DEBUG = False


# ---------------------------------------------------------------------------
# Secret key (required)
# ---------------------------------------------------------------------------
# SECRET_KEY signs sessions, CSRF tokens and password-reset links. If it
# leaks, an attacker can forge data your server trusts. It therefore lives
# only in the server's environment (PythonAnywhere Web tab).
#
# To create one:
#   python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY is missing. Set it in the environment before "
        "starting the production server."
    )


# ---------------------------------------------------------------------------
# Allowed hostnames (required)
# ---------------------------------------------------------------------------
# Django rejects any request whose Host header is not in this list, which
# prevents "Host header poisoning" attacks. The environment variable holds a
# comma-separated list, for example:
#   DJANGO_ALLOWED_HOSTS=yourname.pythonanywhere.com,www.yourname.pythonanywhere.com
ALLOWED_HOSTS = []
hosts_from_environment = os.environ.get("DJANGO_ALLOWED_HOSTS", "")

for host in hosts_from_environment.split(","):
    # .strip() removes the spaces around each hostname, and we skip empty
    # entries so that a trailing comma cannot create a blank host.
    cleaned_host = host.strip()
    if cleaned_host:
        ALLOWED_HOSTS.append(cleaned_host)

if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "DJANGO_ALLOWED_HOSTS is missing. Set it to your public hostname."
    )


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
# Default: SQLite. PythonAnywhere's disk is persistent, so the file survives
# code reloads and web-app restarts. Use an ABSOLUTE path (DJANGO_DB_PATH),
# because a relative path would resolve against the server's working
# directory and could create a second, empty database.
SQLITE_PATH = os.environ.get("DJANGO_DB_PATH", str(BASE_DIR / "db.sqlite3"))

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": SQLITE_PATH,
    }
}

# PostgreSQL is optional. PythonAnywhere offers it as a paid add-on, so a
# free account keeps using SQLite above. Setting DB_ENGINE=postgresql (plus
# the other DB_* variables) switches the project over without touching code.
if os.environ.get("DB_ENGINE") == "postgresql":
    database_settings = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME"),
        "USER": os.environ.get("DB_USER"),
        "PASSWORD": os.environ.get("DB_PASSWORD"),
        "HOST": os.environ.get("DB_HOST"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        # Keep database connections alive for 60 seconds so that not every
        # request pays the cost of opening a new connection.
        "CONN_MAX_AGE": 60,
    }

    # A half-configured database is worse than no database: fail loudly.
    for setting_name, setting_value in database_settings.items():
        if setting_name in ("ENGINE", "PORT"):
            continue
        if not setting_value:
            raise ImproperlyConfigured(
                "DB_ENGINE=postgresql requires DB_NAME, DB_USER, DB_PASSWORD "
                f"and DB_HOST. Missing: {setting_name}."
            )

    DATABASES["default"] = database_settings


# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------
# "manage.py collectstatic" copies the admin's CSS/JS into STATIC_ROOT
# (defined in base.py as <project>/staticfiles). On PythonAnywhere you then
# map the URL /static/ to that folder in the Web tab.
# (No action needed here: the inherited STATIC_ROOT is already correct.)


# ---------------------------------------------------------------------------
# Security hardening
# ---------------------------------------------------------------------------
# PythonAnywhere terminates HTTPS for us and forwards the original protocol
# in the X-Forwarded-Proto header. This line teaches Django to trust it, so
# request.is_secure() reports the truth.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Cookies are only sent over HTTPS, so a stolen cookie cannot be replayed on
# a plain HTTP connection.
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Stop browsers from guessing file types, and refuse to be embedded in an
# iframe on another site.
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# We intentionally do NOT set SECURE_SSL_REDIRECT here. PythonAnywhere has a
# "Force HTTPS" switch in the Web tab; enabling the redirect in both places
# can cause a redirect loop behind the proxy. Use the hosting switch.
