"""Database models for the accounts app."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """StudentHub user account: Django's AbstractUser plus a role."""

    class Role(models.TextChoices):
        """Account roles; the database stores the value, forms show the label."""

        STUDENT = "STUDENT", "Student"
        INSTRUCTOR = "INSTRUCTOR", "Instructor"

    # Overrides AbstractUser.email, which permits duplicates.
    email = models.EmailField(
        unique=True,
        help_text="Used to identify the account. Must be unique.",
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text="STUDENT can enroll and submit; INSTRUCTOR can teach and grade.",
    )

    # Fields createsuperuser prompts for in addition to username and password.
    REQUIRED_FIELDS = ["email"]

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        ordering = ["username"]

    def __str__(self):
        return self.username

    @property
    def is_student(self):
        """True when the account has the STUDENT role."""
        return self.role == self.Role.STUDENT

    @property
    def is_instructor(self):
        """True when the account has the INSTRUCTOR role."""
        return self.role == self.Role.INSTRUCTOR


class Profile(models.Model):
    """Extra per-user data, kept separate from authentication fields."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
        help_text="The account this profile belongs to.",
    )

    bio = models.TextField(
        blank=True,
        help_text="Optional short self-description.",
    )

    class Meta:
        verbose_name = "profile"
        verbose_name_plural = "profiles"

    def __str__(self):
        return f"{self.user.username}'s profile"
