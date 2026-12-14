"""Create the companion Profile and Token rows for every new user."""

from django.db.models.signals import post_save
from django.dispatch import receiver
from rest_framework.authtoken.models import Token

from .models import Profile, User


@receiver(
    post_save,
    sender=User,
    # Prevent duplicate connections if this module is imported more than once.
    dispatch_uid="accounts.create_profile_on_user_save",
)
def create_profile_and_token_for_new_user(sender, instance, created, raw=False, **kwargs):
    """Create a Profile and Token when a User row is first inserted.

    ``created`` filters out updates and ``raw`` skips fixture loading. Both
    ``get_or_create`` calls make the receiver idempotent.
    """
    if created and not raw:
        Profile.objects.get_or_create(user=instance)
        Token.objects.get_or_create(user=instance)
