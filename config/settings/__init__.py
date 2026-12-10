"""
Django settings package for the StudentHub project.

WHY IS THIS A FOLDER AND NOT A SINGLE settings.py FILE?
------------------------------------------------------
A Django project needs different configuration on your laptop than on the
public server:

  * locally we want DEBUG = True so that error pages appear in the browser;
  * in production DEBUG must be False, or a crash page would reveal source
    code and settings to anybody on the internet.

Instead of writing "if DEBUG:" checks inside one huge file, the settings are
split into three small modules:

    base.py -> everything the two environments have in common
    dev.py  -> "from .base import *" then override a few values for your laptop
    prod.py -> "from .base import *" then override a few values for the server

WHICH FILE IS USED?
-------------------
Django decides by reading the DJANGO_SETTINGS_MODULE environment variable.

    manage.py  sets it to "config.settings.dev"    (intended for local work)
    config/wsgi.py sets it to "config.settings.prod" (used by the web server)

Because this folder has no settings of its own, importing "config.settings"
alone would not work. Always import "config.settings.dev" or
"config.settings.prod".
"""
