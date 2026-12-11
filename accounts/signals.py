"""
Signals for the accounts app.

WHAT IS A SIGNAL?
-----------------
A signal is Django's way of saying "something happened". Other code can
listen for that announcement and react, without the code that caused the
event having to know who is listening.

THE ONE SIGNAL IN THIS PROJECT
------------------------------
Every User should have exactly one Profile. Instead of repeating
"create a profile" in registration, the admin, createsuperuser and every
future code path that creates a user, we listen for the post_save signal
on User and create the missing profile once.

This does NOT replace registration logic. RegisterSerializer still validates
the data and creates the User; this receiver only creates the companion row
after the User has been saved.

The receiver is connected by AccountsConfig.ready() in accounts/apps.py.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile, User


@receiver(
    post_save,
    sender=User,
    # dispatch_uid is a unique name for this receiver. Django refuses to
    # connect the same receiver twice under the same id, so importing this
    # module more than once cannot create duplicate signal handlers.
    dispatch_uid="accounts.create_profile_on_user_save",
)
def create_profile_for_new_user(sender, instance, created, raw=False, **kwargs):
    """
    Create a Profile after a new User is inserted.

    THE THREE ARGUMENTS THAT MATTER
    -------------------------------
    sender:
        The model class that sent the signal. Here it is always User.

    instance:
        The actual User object that was just saved. We pass it to the
        Profile so the new row is linked to the right account.

    created:
        True only when this save INSERTED a new row. It is False when an
        existing user was updated. Checking it is what prevents a second
        profile from being created every time a user is saved again.

    raw:
        Django sets raw=True while loading fixtures with "loaddata".
        We skip those saves because fixture data is handled separately.

    get_or_create() is a second safety net: if a profile already exists,
    it is returned instead of creating a duplicate. The OneToOneField also
    enforces uniqueness at the database level.
    """
    if created and not raw:
        Profile.objects.get_or_create(user=instance)
