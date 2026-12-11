from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        # Importing the signals module connects the @receiver function in
        # accounts/signals.py. The import must happen inside ready(): importing
        # models before Django's app registry is ready raises
        # AppRegistryNotReady.
        #
        # The noqa comment tells linters that the import is intentional even
        # though the module name is not used directly.
        from . import signals  # noqa: F401
