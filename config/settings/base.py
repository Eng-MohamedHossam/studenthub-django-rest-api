"""Settings shared by every environment.

Secrets and environment-specific values (``DEBUG``, ``ALLOWED_HOSTS``, the
database location) belong in ``dev.py`` or ``prod.py``, never here.
"""

from pathlib import Path

# Absolute path to the directory containing manage.py.
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# Third-party apps provide the API, its login tokens and the OpenAPI schema.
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


# Must be set before the first migration: Django records the user table name
# in migration history, and every user foreign key depends on it.
AUTH_USER_MODEL = "accounts.User"


# Order matters: requests pass top to bottom, responses bottom to top.
# AuthenticationMiddleware attaches the request.user used by the API.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "config.urls"

# The admin and error pages use Django templates; APP_DIRS enables the
# templates directory inside each installed app.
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

# PythonAnywhere serves the project through WSGI; ASGI is kept for future
# asynchronous deployment.
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# Applied whenever a password is created or changed.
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


LANGUAGE_CODE = "en-us"

# USE_TZ stores timestamps in UTC and converts them on display. Deadline
# comparisons require timezone-aware datetimes.
TIME_ZONE = "Africa/Cairo"
USE_I18N = True
USE_TZ = True

# STATIC_ROOT is the collectstatic target, mapped to /static/ on PythonAnywhere.
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Defaults for every API view; individual views may override them.
REST_FRAMEWORK = {
    # Clients send: Authorization: Token <token-value>
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    # Deny by default: a view without an explicit permission stays private.
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}


SPECTACULAR_SETTINGS = {
    "TITLE": "StudentHub API",
    "DESCRIPTION": (
        "REST API for university courses, enrollments, assignments, "
        "submissions and grading.\n\n"
        "## Authentication\n"
        "Only `POST /api/auth/register/` and `POST /api/auth/login/` are "
        "public API endpoints. Every other API endpoint requires a DRF "
        "token:\n\n"
        "1. Call `POST /api/auth/login/` with a username and password.\n"
        "2. Copy the `token` value from the response.\n"
        "3. Click **Authorize** and enter `Token <token>` - the word "
        "`Token`, one space, then the key.\n\n"
        "## Permissions and status codes\n"
        "- **400** invalid data or a business rule (wrong login, duplicate "
        "enrollment/submission, late work, grade outside 0-100).\n"
        "- **401** no token, or an invalid token.\n"
        "- **403** a valid token, but the role or ownership rule forbids the "
        "action on a row the caller can already see.\n"
        "- **404** the row does not exist, or `get_queryset()` hides it on "
        "purpose so the API does not confirm that it exists.\n\n"
        "The documentation routes themselves are public: `/api/schema/` "
        "(OpenAPI JSON/YAML) and `/api/docs/` (Swagger UI)."
    ),
    "VERSION": "1.0.0",
    # Exclude /api/schema/ from documenting itself.
    "SERVE_INCLUDE_SCHEMA": False,
    # deepLinking keeps the operation in the address bar; displayOperationId
    # shows the stable operationId for each endpoint.
    "SWAGGER_UI_SETTINGS": {
        "deepLinking": True,
        "displayOperationId": True,
    },
    "TAGS": [
        {
            "name": "auth",
            "description": (
                "Public registration and login. These are the only API "
                "endpoints that do not need a token."
            ),
        },
        {
            "name": "courses",
            "description": (
                "The course catalogue. Any authenticated user may read; only "
                "the owning instructor may create, edit or delete."
            ),
        },
        {
            "name": "enrollments",
            "description": (
                "Students join courses. Students see their own enrollments; "
                "instructors see enrollments in the courses they teach."
            ),
        },
        {
            "name": "assignments",
            "description": (
                "Assignments inside courses. Students see assignments for "
                "courses they joined; instructors manage their own courses."
            ),
        },
        {
            "name": "submissions",
            "description": (
                "Student answers and the separate instructor grading action."
            ),
        },
    ],
}


# DATABASES and SECRET_KEY are intentionally absent: dev.py points at a local
# SQLite file with a throw-away key, and prod.py reads both from the
# environment.
