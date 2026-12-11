"""
Signals for the accounts app.

WHAT IS A SIGNAL?
-----------------
A signal is Django's way of saying "something happened". Other code can
listen for that announcement and react, without the code that caused the
event having to know who is listening.

THE TWO ROWS EVERY USER NEEDS
-----------------------------
Every User should have exactly one Profile and exactly one DRF Token.
Instead of repeating "create a profile" and "create a token" in registration,
the admin, createsuperuser and every future code path that creates a user, we
listen for the post_save signal on User and create both companion rows once.

This does NOT replace registration logic. RegisterSerializer still validates
the data and creates the User; this receiver only creates the companion rows
after the User has been saved. Login still calls get_or_create(), so it
returns the token created here instead of issuing a second one.

The receiver is connected by AccountsConfig.ready() in accounts/apps.py.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from rest_framework.authtoken.models import Token

from .models import Profile, User


@receiver(
    post_save,
    sender=User,
    # dispatch_uid is a unique name for this receiver. Django refuses to
    # connect the same receiver twice under the same id, so importing this
    # module more than once cannot create duplicate signal handlers.
    dispatch_uid="accounts.create_profile_on_user_save",
)
def create_profile_and_token_for_new_user(sender, instance, created, raw=False, **kwargs):
    """
    Create a Profile and a DRF Token after a new User is inserted.

    THE THREE ARGUMENTS THAT MATTER
    -------------------------------
    sender:
        The model class that sent the signal. Here it is always User.

    instance:
        The actual User object that was just saved. We pass it to both
        companion rows so they are linked to the right account.

    created:
        True only when this save INSERTED a new row. It is False when an
        existing user was updated. Checking it is what prevents a second
        profile and a second token from being created every time a user is
        saved again.

    raw:
        Django sets raw=True while loading fixtures with "loaddata".
        We skip those saves because fixture data is handled separately.

    get_or_create() is a second safety net: if the row already exists, it is
    returned instead of creating a duplicate. The Profile and Token models
    also enforce one row per user at the database level (OneToOneField).
    """
    if created and not raw:
        Profile.objects.get_or_create(user=instance)
        Token.objects.get_or_create(user=instance)
