from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        # Connects the receivers in signals.py. The import must happen here,
        # after the app registry is ready.
        from . import signals  # noqa: F401
