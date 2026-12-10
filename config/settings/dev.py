"""
LOCAL DEVELOPMENT settings.

Used automatically by manage.py, so "python manage.py runserver" on your
laptop always runs with these values.

This file is only for your machine. The server on PythonAnywhere uses
config/settings/prod.py instead.
"""

import os

# "from .base import *" copies every setting defined in base.py into this
# module. The star-import is a Django convention for split settings: base.py
# stays the single source of truth, and this file changes only what differs.
# (The noqa comment just tells code linters that the star-import is intended.)
from .base import *  # noqa: F401,F403


# ---------------------------------------------------------------------------
# Development-mode switches
# ---------------------------------------------------------------------------
# DEBUG = True gives detailed error pages in the browser and serves static
# files automatically. It must never be True on a public server.
DEBUG = True

# ALLOWED_HOSTS lists the hostnames Django will answer for. Leaving it empty
# while DEBUG = True is technically allowed, but being explicit avoids the
# "DisallowedHost" confusion when you start using other tools later.
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]


# ---------------------------------------------------------------------------
# Secret key
# ---------------------------------------------------------------------------
# Django needs a secret key to sign sessions and CSRF tokens. If you export
# DJANGO_SECRET_KEY in your shell, that value wins. Otherwise we fall back to
# an obviously fake development string.
#
# Why is a hard-coded fallback acceptable here but not elsewhere? Because
# prod.py never imports this file and refuses to start without a real key
# coming from the environment. This string can never protect real data.
if "DJANGO_SECRET_KEY" in os.environ:
    SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
else:
    SECRET_KEY = "django-insecure-dev-only-key-never-use-in-production"


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
# SQLite stores the whole database in one file: <project>/db.sqlite3.
# Nothing to install, nothing to configure, and it is easy to delete and
# recreate while learning. The file is ignored by Git (see .gitignore).
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}


# ---------------------------------------------------------------------------
# E-mail
# ---------------------------------------------------------------------------
# Instead of sending real e-mails, print them to the terminal. Useful while
# learning: you can read exactly what Django would have sent.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
