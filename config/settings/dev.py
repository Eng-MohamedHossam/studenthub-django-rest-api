"""Local development settings, loaded by ``manage.py``."""

import os

from .base import *  # noqa: F401,F403


DEBUG = True

ALLOWED_HOSTS = ["127.0.0.1", "localhost"]


# The fallback key is development-only: prod.py never imports this module and
# requires a real key from the environment.
if "DJANGO_SECRET_KEY" in os.environ:
    SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
else:
    SECRET_KEY = "django-insecure-dev-only-key-never-use-in-production"


# db.sqlite3 is gitignored and can be recreated with "manage.py migrate".
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}


EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
