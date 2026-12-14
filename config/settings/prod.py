"""Production settings for PythonAnywhere.

Loaded by ``config.wsgi.py``. Secrets and machine-specific values come from
environment variables; a missing value stops start-up instead of falling back
to an insecure default.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403


# A plain 500 page keeps tracebacks, settings and SQL away from visitors.
DEBUG = False


# SECRET_KEY signs sessions, CSRF tokens and password-reset links. A leaked
# key lets an attacker forge data the server trusts.
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY is missing. Set it in the environment before "
        "starting the production server."
    )


# Django rejects requests whose Host header is not listed here, which prevents
# Host header poisoning. The variable holds a comma-separated list.
ALLOWED_HOSTS = []
hosts_from_environment = os.environ.get("DJANGO_ALLOWED_HOSTS", "")

for host in hosts_from_environment.split(","):
    cleaned_host = host.strip()
    if cleaned_host:
        ALLOWED_HOSTS.append(cleaned_host)

if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "DJANGO_ALLOWED_HOSTS is missing. Set it to your public hostname."
    )


# DJANGO_DB_PATH is required and must be absolute and outside the repository:
# a database inside the repository is lost on a fresh clone, a redeploy or
# "git clean", and a relative path resolves against the server's working
# directory.
DATABASES = {}

# PostgreSQL is an optional PythonAnywhere add-on. Setting DB_ENGINE=postgresql
# switches the project over without code changes.
if os.environ.get("DB_ENGINE") == "postgresql":
    database_settings = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME"),
        "USER": os.environ.get("DB_USER"),
        "PASSWORD": os.environ.get("DB_PASSWORD"),
        "HOST": os.environ.get("DB_HOST"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        # Reuse connections for 60 seconds instead of reconnecting per request.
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
else:
    sqlite_path = os.environ.get("DJANGO_DB_PATH")

    if not sqlite_path:
        raise ImproperlyConfigured(
            "DJANGO_DB_PATH is missing. Set it to an absolute path outside "
            "the repository, for example "
            "/home/USERNAME/studenthub-data/db.sqlite3."
        )

    if not os.path.isabs(sqlite_path):
        raise ImproperlyConfigured(
            "DJANGO_DB_PATH must be an absolute path. "
            f"Got: {sqlite_path!r}"
        )

    # resolve() normalises ".." segments and symlinks before the containment
    # check, so a path cannot escape it.
    resolved_sqlite_path = Path(sqlite_path).resolve()
    resolved_base_dir = Path(BASE_DIR).resolve()

    if (
        resolved_sqlite_path == resolved_base_dir
        or resolved_sqlite_path.is_relative_to(resolved_base_dir)
    ):
        raise ImproperlyConfigured(
            "DJANGO_DB_PATH must point outside the project repository. "
            f"Got: {resolved_sqlite_path}"
        )

    DATABASES["default"] = {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": sqlite_path,
    }


# Static files are collected into the inherited STATIC_ROOT and mapped to
# /static/ in the PythonAnywhere Web tab.


# PythonAnywhere terminates HTTPS and forwards the original protocol in
# X-Forwarded-Proto, so request.is_secure() reports the truth.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Cookies are only sent over HTTPS.
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Do not let browsers guess file types or embed the site in an iframe.
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# SECURE_SSL_REDIRECT is intentionally unset: PythonAnywhere's "Force HTTPS"
# switch handles it, and enabling both can cause a redirect loop behind the
# proxy.
