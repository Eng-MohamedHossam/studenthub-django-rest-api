"""
Database models for the accounts app.

RESPONSIBILITY
--------------
This app owns everything about *people*: the custom User model and its role
field, plus the matching database table.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    The user account model for StudentHub.

    WHY WE INHERIT FROM AbstractUser
    --------------------------------
    AbstractUser is Django's "almost finished" user model. It already gives us
    everything a login system needs:

        username    unique login name
        email       e-mail address
        password    stored as a HASH, never as plain text
        first_name, last_name
        is_active   soft "account disabled" switch
        is_staff    can this user open /admin/ ?
        is_superuser, date_joined, last_login ...

    What it does NOT have is a role, so we add one field and keep all the
    rest. That is the whole point of a CUSTOM user model: extend, do not
    rewrite.

    AbstractUser is a good fit here because the project logs in with a
    username and password, exactly like AbstractUser expects. (A project that
    logged in with e-mail only would start from AbstractBaseUser instead and
    would have to define every field and the manager itself - much more code
    for no benefit here.)

    WHY THIS CLASS MUST EXIST BEFORE THE FIRST MIGRATION
    ----------------------------------------------------
    Django stores a foreign key to "the user table" in the token table, the
    admin log and anything else that references a user. The name of that
    table is decided by the AUTH_USER_MODEL setting the first time migrations
    are applied. Changing it afterwards would mean rewriting every foreign
    key and deleting the database.
    """

    class Role(models.TextChoices):
        """
        The two kinds of account in StudentHub.

        models.TextChoices is a small Django helper that turns this class into
        a list of (value, label) pairs. Django stores the VALUE ("STUDENT")
        in the database and shows the LABEL ("Student") in forms and in the
        admin. Writing it as a class gives us names we can use in code:

            User.Role.STUDENT      ->  "STUDENT"
            User.Role.INSTRUCTOR   ->  "INSTRUCTOR"
        """

        STUDENT = "STUDENT", "Student"
        INSTRUCTOR = "INSTRUCTOR", "Instructor"

    # We REPLACE the email field inherited from AbstractUser for one reason:
    # the inherited version allows duplicates. In this project one e-mail
    # address must belong to one account, so unique=True adds both a database
    # index and a validation rule that rejects a second account with the same
    # address.
    email = models.EmailField(
        unique=True,
        help_text="Used to identify the account. Must be unique.",
    )

    # The extra field that makes this model "custom".
    # max_length=20 is enough for the longest value, "INSTRUCTOR" (10).
    # choices ties the column to the Role class above, and the default means
    # a user is a student unless somebody says otherwise.
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text="STUDENT can enroll and submit; INSTRUCTOR can teach and grade.",
    )

    # REQUIRED_FIELDS lists the fields "createsuperuser" must ask for in
    # addition to username and password. Without this, the command would
    # create a superuser with an empty e-mail, which our unique rule could
    # then reject for a second account.
    REQUIRED_FIELDS = ["email"]

    class Meta:
        # These two lines only change the labels shown in the admin.
        verbose_name = "user"
        verbose_name_plural = "users"

        # A sensible default order for every query that does not ask for a
        # different one: alphabetical by username.
        ordering = ["username"]

    def __str__(self):
        """
        Django calls __str__ whenever it needs to print a model instance -
        in the admin, in a dropdown, in the shell. Returning the username is
        much more useful than the default "<User: User object (3)>".
        """
        return self.username

    @property
    def is_student(self):
        """
        Read-only helper: True when this account has the STUDENT role.

        A @property is a method that is used like an attribute, so code can
        write user.is_student instead of user.is_student().

        Permission classes will use this in Phase 4 instead of repeating
        "self.request.user.role == User.Role.STUDENT" in many places.
        """
        return self.role == self.Role.STUDENT

    @property
    def is_instructor(self):
        """Read-only helper: True when this account has the INSTRUCTOR role."""
        return self.role == self.Role.INSTRUCTOR


class Profile(models.Model):
    """
    Extra information that belongs to exactly one User.

    WHY A SEPARATE MODEL?
    ---------------------
    The User model answers "who can log in?". A profile answers "what else do
    we want to store about this person?". Keeping the two tables separate means
    the authentication table stays small and the profile can grow later without
    touching login code.

    WHY A OneToOneField?
    --------------------
    OneToOneField is a ForeignKey with a unique constraint. It therefore
    guarantees at the DATABASE level that one user cannot have two profiles.
    related_name="profile" lets other code write user.profile instead of a
    longer query.

    WHY on_delete=CASCADE?
    ----------------------
    A profile has no meaning without its user. Deleting the user deletes the
    profile automatically, so no orphan rows are left behind.

    The model deliberately has only one data field, "bio". The signal in
    accounts/signals.py creates an empty profile automatically, so "bio" must
    be allowed to be blank.
    """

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
        # These two lines only change the labels shown in the admin.
        verbose_name = "profile"
        verbose_name_plural = "profiles"

    def __str__(self):
        """Show the owner's username in the admin and in the shell."""
        return f"{self.user.username}'s profile"
