"""
Automated tests for the accounts app.

RESPONSIBILITY
--------------
Prove the account signals and auth endpoints behave correctly:

  * creating a user creates exactly one profile and one token;
  * saving that user again does not create duplicates;
  * a user that existed before the signal can still have a profile;
  * registration creates the rows without returning the token;
  * login returns the existing token and never issues a second one.

Run them with:

    python manage.py test
"""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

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


class TokenSignalTests(TestCase):
    """Tests for the token part of the receiver in accounts/signals.py."""

    def test_new_user_creates_exactly_one_token(self):
        """A new User must receive one DRF token automatically."""
        user = User.objects.create_user(
            username="sara",
            email="sara@example.com",
            password="test-pass-123",
        )

        self.assertEqual(Token.objects.filter(user=user).count(), 1)
        self.assertEqual(Token.objects.get(user=user).user, user)

    def test_saving_existing_user_does_not_create_duplicate_token(self):
        """Updating a User must not issue a second token."""
        user = User.objects.create_user(
            username="omar",
            email="omar@example.com",
            password="test-pass-123",
        )
        original_key = Token.objects.get(user=user).key

        user.first_name = "Omar"
        user.save()

        self.assertEqual(Token.objects.filter(user=user).count(), 1)
        self.assertEqual(Token.objects.get(user=user).key, original_key)

    def test_new_user_still_gets_exactly_one_profile(self):
        """Adding the token must not interfere with Profile creation."""
        user = User.objects.create_user(
            username="layla",
            email="layla@example.com",
            password="test-pass-123",
        )

        self.assertEqual(Profile.objects.filter(user=user).count(), 1)
        self.assertEqual(Token.objects.filter(user=user).count(), 1)


class AuthEndpointTokenTests(TestCase):
    """Registration and login keep working with the automatic token."""

    def setUp(self):
        # APIClient sends JSON the same way a real DRF client does.
        self.client = APIClient()

    def test_register_creates_token_but_does_not_return_it(self):
        """Registration creates the rows without exposing the token."""
        response = self.client.post(
            reverse("register"),
            {
                "username": "sara",
                "email": "sara@example.com",
                "password": "MangoTree!2026",
                "first_name": "Sara",
                "last_name": "Student",
                "role": "STUDENT",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(username="sara")
        self.assertEqual(Profile.objects.filter(user=user).count(), 1)
        self.assertEqual(Token.objects.filter(user=user).count(), 1)

        # The token stays private: only the login response may return it.
        self.assertNotIn("token", response.data)
        self.assertNotIn("password", response.data)

    def test_login_returns_existing_token_without_creating_duplicate(self):
        """Login reuses the token the signal already created."""
        user = User.objects.create_user(
            username="omar",
            email="omar@example.com",
            password="MangoTree!2026",
        )
        existing_token = Token.objects.get(user=user)
        self.assertEqual(Token.objects.count(), 1)

        response = self.client.post(
            reverse("login"),
            {"username": "omar", "password": "MangoTree!2026"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["token"], existing_token.key)
        self.assertEqual(Token.objects.filter(user=user).count(), 1)
        self.assertEqual(Token.objects.count(), 1)

    def test_logging_in_twice_returns_the_same_token(self):
        """A second login must not fill the token table with new rows."""
        User.objects.create_user(
            username="sara",
            email="sara@example.com",
            password="MangoTree!2026",
        )
        existing_token = Token.objects.get(user__username="sara")

        first = self.client.post(
            reverse("login"),
            {"username": "sara", "password": "MangoTree!2026"},
            format="json",
        )
        second = self.client.post(
            reverse("login"),
            {"username": "sara", "password": "MangoTree!2026"},
            format="json",
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data["token"], existing_token.key)
        self.assertEqual(second.data["token"], existing_token.key)
        self.assertEqual(Token.objects.count(), 1)
