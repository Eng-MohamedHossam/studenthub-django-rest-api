"""
ASGI configuration for the StudentHub project.

ASGI is the asynchronous successor of WSGI. This project is a normal
synchronous REST API, so PythonAnywhere serves it through wsgi.py and this
file is not used. It is kept because "django-admin startproject" generates it
and because it documents that the project *could* be served asynchronously.

For more information:
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

application = get_asgi_application()
