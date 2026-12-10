"""
Settings shared by every environment (local development and production).

This file must NOT contain secrets (SECRET_KEY, database password, e-mail
password) and must NOT contain values that only make sense in one
environment (DEBUG, ALLOWED_HOSTS, the database location). Those belong in
dev.py or prod.py, which import everything from here and override them.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
# BASE_DIR must be the absolute path of the folder that contains manage.py.
# An absolute path means the project still works when the server is started
# from a different working directory (this matters on PythonAnywhere).
#
# This file lives at:  <project>/config/settings/base.py
#   Path(__file__).resolve()          -> .../config/settings/base.py
#   .parent                           -> .../config/settings
#   .parent.parent                    -> .../config
#   .parent.parent.parent             -> <project>   (the folder we want)
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
# Every app listed here is loaded by Django at start-up.
# The first six are Django's own "contrib" apps: admin, authentication,
# content types, sessions, messages and static file handling.
#
# The next three are third-party packages from requirements.txt:
#   rest_framework          -> Django REST Framework (serializers, viewsets...)
#   rest_framework.authtoken-> stores the login tokens (activated in Phase 5)
#   drf_spectacular         -> OpenAPI schema + Swagger UI (Phase 6)
#
# The last three are OUR apps. Each one owns one part of the domain:
#   accounts    -> users, roles, registration and login
#   courses     -> courses and the enrollment table
#   assignments -> assignments and submissions
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "drf_spectacular",
    "accounts",
    "courses",
    "assignments",
]


# ---------------------------------------------------------------------------
# Custom user model
# ---------------------------------------------------------------------------
# PHASE 2 INSERTS ONE LINE HERE:
#
#     AUTH_USER_MODEL = "accounts.User"
#
# WHY IS IT NOT HERE YET?
# It was tested in Phase 1, exactly as planned, and Django refused to start:
# every management command imports django.contrib.auth during start-up, and
# the admin's autodiscover imports it immediately, so Django looks the model
# up and aborts with
#
#     ImproperlyConfigured: AUTH_USER_MODEL refers to model 'accounts.User'
#     that has not been installed
#
# That is not a warning we can ignore: "manage.py check", "runserver" and
# even "migrate" all fail, which would leave Phase 1 with an unrunnable
# project. The setting and the model therefore belong together.
#
# DOES THIS BREAK THE ORDERING RULE? No. The rule is that the custom user
# model must exist BEFORE THE FIRST MIGRATION. No migration has been created
# or applied yet (accounts/migrations contains only __init__.py, and there is
# no database file), so Phase 2 can still add the model and the setting and
# migrate afterwards. The built-in auth.User table never gets created, and no
# database reset will ever be necessary.


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
# Middleware is a chain of small components that wraps every request and
# response. The order matters: a request passes through them top to bottom,
# and the response passes back bottom to top.
#
#   SecurityMiddleware        -> adds security-related headers
#   SessionMiddleware         -> enables request.session (used by the admin)
#   CommonMiddleware          -> URL normalisation (e.g. adding slashes)
#   CsrfMiddleware            -> protects browser form posts against CSRF
#   AuthenticationMiddleware  -> attaches request.user to every request
#   MessageMiddleware         -> one-time messages ("Course saved")
#   XFrameOptionsMiddleware   -> blocks clickjacking through iframes
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# ---------------------------------------------------------------------------
# URLs, templates and WSGI/ASGI
# ---------------------------------------------------------------------------
# ROOT_URLCONF names the Python module that holds the main urlpatterns list.
# Phase 4 will add the API routes to config/urls.py.
ROOT_URLCONF = "config.urls"

# Django's admin pages and its error pages use templates. APP_DIRS tells
# Django to look for a "templates" folder inside every installed app.
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# WSGI is the standard interface between a Python web application and a web
# server. PythonAnywhere uses wsgi.py; asgi.py is the newer asynchronous
# equivalent and is not used in this project, but it costs nothing to keep.
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# ---------------------------------------------------------------------------
# Password validation
# ---------------------------------------------------------------------------
# Django runs these four checks whenever a password is created or changed.
# They are the reason a password such as "password123" will be rejected when
# we test registration in Phase 7. The Postman collection documents a valid
# example password (for instance "StudentPass123!").
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# ---------------------------------------------------------------------------
# Language, time zone and static files
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"

# USE_TZ = True stores timestamps in UTC inside the database and converts
# them to TIME_ZONE when they are displayed. Assignment deadlines MUST be
# timezone-aware, otherwise "deadline passed" comparisons are unreliable.
TIME_ZONE = "Africa/Cairo"
USE_I18N = True
USE_TZ = True

# STATIC_URL is the URL prefix used by the browser to request CSS/JS files.
# STATIC_ROOT is the folder "manage.py collectstatic" copies them into; on
# PythonAnywhere that folder is mapped to /static/ in the Web tab.
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Primary keys default to 64-bit integers instead of 32-bit ones.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------
# These are the DEFAULTS for every API view in the project, so we do not have
# to repeat them on each view. Individual views can still override them.
REST_FRAMEWORK = {
    # HOW A CLIENT PROVES WHO IT IS:
    # the client sends the header
    #     Authorization: Token <token-value>
    # and DRF looks the token up in the authtoken_token table.
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    # WHO IS ALLOWED IN BY DEFAULT:
    # "deny unless a view says otherwise". This is deliberate. If we forget
    # a permission on a new view, the safe outcome is a 401/403 error rather
    # than an endpoint open to the whole internet.
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    # drf-spectacular uses this class to generate the OpenAPI schema.
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}


# ---------------------------------------------------------------------------
# drf-spectacular (Swagger documentation)
# ---------------------------------------------------------------------------
# TITLE, DESCRIPTION and VERSION appear at the top of the Swagger page.
# SERVE_INCLUDE_SCHEMA = False stops /api/schema/ from documenting itself,
# which would otherwise produce a confusing extra endpoint in Swagger.
SPECTACULAR_SETTINGS = {
    "TITLE": "StudentHub API",
    "DESCRIPTION": (
        "REST API for managing university courses, enrollments, assignments "
        "and submissions.\n\n"
        "Authentication: call POST /api/auth/login/ to obtain a token, then "
        "click the Authorize button and enter: Token <your-token>"
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}


# ---------------------------------------------------------------------------
# DATABASES and SECRET_KEY are intentionally missing from this file.
# ---------------------------------------------------------------------------
# dev.py points at a local SQLite file and uses a throw-away key.
# prod.py reads the real values from environment variables.
# This is what keeps secrets out of Git.
