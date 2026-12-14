"""WSGI entry point used by the PythonAnywhere web server."""

import os

from django.core.wsgi import get_wsgi_application

# Default to production settings; the server may set the variable itself.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

application = get_wsgi_application()
