"""
Serializers for the accounts app.

RESPONSIBILITY
--------------
A serializer has two jobs:

  1. Convert a Python object (a User) into JSON so the API can send it.
  2. Validate incoming JSON before it is saved, and convert it back into a
     Python object.

This module contains:

    RegisterSerializer -> input for POST /api/auth/register/
    UserSerializer     -> output for the logged-in user's profile
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

# get_user_model() returns the model named by AUTH_USER_MODEL, which is our
# accounts.User. Using it instead of "from accounts.models import User" means
# this file keeps working if the user model is ever swapped.
User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """
    Validates a registration request and creates the new account.

    SECURITY POINTS
    ---------------
    * "password" is write_only, so it is accepted as input but NEVER included
      in a response.
    * The password is hashed by create_user() before it touches the database.
      The database column therefore holds something like
      "pbkdf2_sha256$...", never the real password.
    * Privileged flags (is_staff, is_superuser) are deliberately not listed in
      Meta.fields. A client cannot send them, so nobody can register
      themselves as an administrator.
    * "role" IS writable, because the project needs a way to create
      instructors. In a real university system this would additionally
      require a confirmation step (for example an invitation e-mail).
    """

    # Declared explicitly to control two things Meta cannot express:
    # write_only (never echoed back) and the HTML input type used by the
    # browsable API / Swagger form.
    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        help_text="At least 8 characters. Stored as a hash, never returned.",
    )

    class Meta:
        model = User
        # Only these fields can be written or read through this serializer.
        # Anything else in the request body is ignored by DRF.
        fields = [
            "id",
            "username",
            "email",
            "password",
            "role",
            "first_name",
            "last_name",
        ]
        # "id" is created by the database, so it is output-only.
        read_only_fields = ["id"]

    def validate(self, attrs):
        """
        Run Django's configured password validators.

        AUTH_PASSWORD_VALIDATORS in base.py lists four checks (too short, too
        common, all numeric, too similar to the username/e-mail). They are the
        same rules the admin site uses, so a password accepted here would also
        be accepted there.

        validate_password() raises a DJANGO ValidationError, while DRF expects
        its own ValidationError. Converting it gives a normal 400 response
        instead of a server error, and the "password" key makes Swagger show
        the message on the right field.
        """
        # A temporary, unsaved User object lets the similarity validator
        # compare the password with the username and e-mail the client chose.
        candidate = User(
            username=attrs.get("username", ""),
            email=attrs.get("email", ""),
        )

        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": list(error.messages)})

        return attrs

    def create(self, validated_data):
        """
        Save the new user with a HASHED password.

        WHY create_user() AND NOT User(**validated_data).save()?
        The second form would store the password as plain text, which is a
        serious security bug: anybody reading the database would learn every
        password. create_user() calls set_password(), which runs the hashing
        algorithm and stores only the result.
        """
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            # The model default is STUDENT. It is spelled out here so the
            # behaviour is visible without opening models.py.
            role=validated_data.get("role", User.Role.STUDENT),
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
        )


class UserSerializer(serializers.ModelSerializer):
    """
    Read-only representation of one user account.

    Used for responses such as "who am I?" and for the user object returned by
    the login endpoint. It intentionally exposes no password-related field.

    EVERY FIELD IS READ-ONLY. If this serializer were writable and used for a
    profile update, a student could send {"role": "INSTRUCTOR"} and promote
    themselves. Role changes must be a deliberate server-side action, not a
    side effect of an edit form.
    """

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "role",
            "first_name",
            "last_name",
            "date_joined",
        ]
        read_only_fields = [
            "id",
            "username",
            "email",
            "role",
            "first_name",
            "last_name",
            "date_joined",
        ]


class LoginResponseSerializer(serializers.Serializer):
    """
    Read-only shape of a successful login response.

    This serializer is not used to validate input or save anything. It exists
    so drf-spectacular can document the exact response of
    POST /api/auth/login/ as {"token": "...", "user": {...}} instead of
    guessing an empty object.
    """

    token = serializers.CharField(read_only=True)
    user = UserSerializer(read_only=True)


class LoginSerializer(serializers.Serializer):
    """
    Input for POST /api/auth/login/.

    WHY A PLAIN Serializer AND NOT A ModelSerializer?
    Logging in does not create or update a row. It only validates that two
    strings are present, so a plain Serializer is the honest tool. A
    ModelSerializer would imply that User objects are being written.

    "password" is write_only so that it can never be echoed back in an error
    response or in the Swagger example response.
    """

    username = serializers.CharField(
        help_text="The username chosen at registration.",
    )

    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        help_text="The account password.",
    )
