"""
Automated tests for the accounts app.

RESPONSIBILITY
--------------
Prove the Profile signal behaves correctly:

  * creating a user creates exactly one profile;
  * saving that user again does not create a duplicate;
  * a user that existed before the signal can still have a profile.

Run them with:

    python manage.py test
"""

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Profile

User = get_user_model()


class ProfileSignalTests(TestCase):
    """Tests for the post_save receiver in accounts/signals.py."""

    def test_new_user_creates_exactly_one_profile(self):
        """A new User must receive one Profile automatically."""
        user = User.objects.create_user(
            username="sara",
            email="sara@example.com",
            password="test-pass-123",
        )

        self.assertEqual(Profile.objects.filter(user=user).count(), 1)
        self.assertIsInstance(user.profile, Profile)

    def test_saving_existing_user_does_not_create_duplicate(self):
        """Updating a User must not create a second Profile."""
        user = User.objects.create_user(
            username="omar",
            email="omar@example.com",
            password="test-pass-123",
        )

        user.first_name = "Omar"
        user.save()

        self.assertEqual(Profile.objects.filter(user=user).count(), 1)

    def test_existing_user_can_have_a_profile(self):
        """A user created before the signal can still be linked to a Profile."""
        user = User.objects.create_user(
            username="olduser",
            email="olduser@example.com",
            password="test-pass-123",
        )

        # Simulate a user that existed before the automatic signal: remove the
        # profile the signal just created.
        Profile.objects.filter(user=user).delete()
        self.assertFalse(Profile.objects.filter(user=user).exists())

        profile = Profile.objects.create(user=user, bio="Existing account")

        self.assertEqual(user.profile, profile)
