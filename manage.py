#!/usr/bin/env python
"""
Django's command-line utility for administrative tasks.

This file is the entry point for commands such as:

    python manage.py runserver
    python manage.py check
    python manage.py makemigrations
    python manage.py migrate

It is only used on your machine and on a server shell. The public web server
does NOT use manage.py; it uses config/wsgi.py instead.
"""

import os
import sys


def main():
    """Run administrative tasks."""
    # DJANGO_SETTINGS_MODULE tells Django which settings file to load.
    # "setdefault" means: use this value only if the environment did not
    # already provide one. So the default here is the DEVELOPMENT settings,
    # while config/wsgi.py defaults to the PRODUCTION settings.
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        # This message appears when you forgot to activate the virtual
        # environment, so Django is not installed for the current Python.
        raise ImportError(
            "Couldn't import Django. Are you sure it is installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc

    # sys.argv holds the words typed after "python manage.py", for example
    # ["manage.py", "runserver"]. execute_from_command_line() runs the
    # matching Django command.
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
