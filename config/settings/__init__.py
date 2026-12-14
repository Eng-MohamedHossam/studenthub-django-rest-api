"""Settings package split by environment.

``manage.py`` loads ``config.settings.dev``; ``config/wsgi.py`` loads
``config.settings.prod``. Import one of those modules directly, not
``config.settings`` itself.
"""
