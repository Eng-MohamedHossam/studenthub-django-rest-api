"""Serializers for the accounts app."""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

# Resolve the user model lazily so a swapped AUTH_USER_MODEL still works.
User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """Validate registration input and create the account.

    ``password`` is write-only and hashed by ``create_user()``. Privileged
    flags are not exposed, so a client cannot register as staff or superuser.
    ``role`` stays writable because the project needs to create instructors;
    a real deployment would add an invitation step.
    """

    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        help_text="At least 8 characters. Stored as a hash, never returned.",
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "password",
            "role",
            "first_name",
            "last_name",
        ]
        read_only_fields = ["id"]

    def validate(self, attrs):
        """Run the project's password validators and report errors per field."""
        # An unsaved User lets the similarity validator compare the password
        # with the chosen username and e-mail.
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
        # create_user() hashes the password; a plain save() would store it in
        # clear text.
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            role=validated_data.get("role", User.Role.STUDENT),
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
        )


class UserSerializer(serializers.ModelSerializer):
    """Read-only representation of a user account.

    Every field is read-only: a writable ``role`` would let a user promote
    themselves to instructor.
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
    """Response shape for a successful login, used for schema generation."""

    token = serializers.CharField(read_only=True)
    user = UserSerializer(read_only=True)


class LoginSerializer(serializers.Serializer):
    """Input for POST /api/auth/login/.

    A plain Serializer, not a ModelSerializer: login validates credentials and
    writes nothing. ``password`` is write-only so it is never echoed back.
    """

    username = serializers.CharField(
        help_text="The username chosen at registration.",
    )

    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        help_text="The account password.",
    )
