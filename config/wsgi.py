"""
WSGI configuration for the StudentHub project.

WSGI (Web Server Gateway Interface) is the standard contract between a web
server and a Python application. PythonAnywhere's web server imports this
file and calls the "application" object for every HTTP request.

You do not run this file directly. On PythonAnywhere the WSGI configuration
file in the Web tab contains a line like:

    from config.wsgi import application

Because this module is only used by the public server, its default settings
module is the PRODUCTION one.
"""

import os

from django.core.wsgi import get_wsgi_application

# setdefault: keep DJANGO_SETTINGS_MODULE if the server environment already
# defines it, otherwise fall back to production settings.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

# get_wsgi_application() builds the callable that the web server will use.
application = get_wsgi_application()
