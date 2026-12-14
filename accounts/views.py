"""Registration and login endpoints.

Both are function-based views because each is a single linear flow; the CRUD
resources use ModelViewSets instead.
"""

from django.contrib.auth import authenticate
from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from config.schema import error

from .serializers import (
    LoginResponseSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)


# @api_view restricts the HTTP method, parses the body and returns a DRF
# Response. AllowAny overrides the project default because a visitor cannot
# have a token before logging in.
@extend_schema(
    tags=["auth"],
    operation_id="auth_register",
    summary="Register a new account (public)",
    description=(
        "**Access:** public. No token is required.\n\n"
        "Creates a STUDENT or INSTRUCTOR account. `role` defaults to STUDENT. "
        "The password is hashed before it is stored and is never returned.\n\n"
        "Returns 400 when the username or e-mail is already taken, the role is "
        "not STUDENT/INSTRUCTOR, or the password fails Django's validators."
    ),
    request=RegisterSerializer,
    responses={
        201: UserSerializer,
        400: error(
            "Validation failed. The body maps each invalid field to a list of "
            "messages.",
            {"username": ["A user with that username already exists."]},
        ),
    },
    examples=[
        OpenApiExample(
            "Register a student",
            value={
                "username": "sara",
                "email": "sara@example.com",
                "password": "MangoTree!2026",
                "first_name": "Sara",
                "last_name": "Student",
                "role": "STUDENT",
            },
            request_only=True,
        ),
        OpenApiExample(
            "Created account",
            value={
                "id": 2,
                "username": "sara",
                "email": "sara@example.com",
                "role": "STUDENT",
                "first_name": "Sara",
                "last_name": "Student",
                "date_joined": "2026-12-11T10:00:00Z",
            },
            response_only=True,
        ),
    ],
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    """Create an account and return its public profile."""
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()

    # UserSerializer guarantees no password field reaches the response.
    return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=["auth"],
    operation_id="auth_login",
    summary="Log in and obtain a token (public)",
    description=(
        "**Access:** public. No token is required.\n\n"
        "Returns a DRF token and the user profile. Send the token on every "
        "protected request as: `Authorization: Token <token>`.\n\n"
        "In Swagger UI, click **Authorize** and enter `Token <token>` exactly "
        "(the word `Token`, one space, then the key from this response).\n\n"
        "Wrong credentials return **400**, not 401: a login endpoint is meant "
        "to be callable without authentication, so bad credentials are an "
        "input validation error."
    ),
    request=LoginSerializer,
    responses={
        200: LoginResponseSerializer,
        400: error(
            "A required field is missing, or the username/password "
            "combination is wrong.",
            {"detail": "Invalid username or password."},
        ),
    },
    examples=[
        OpenApiExample(
            "Log in",
            value={"username": "sara", "password": "MangoTree!2026"},
            request_only=True,
        ),
        OpenApiExample(
            "Successful login",
            value={
                "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b",
                "user": {
                    "id": 2,
                    "username": "sara",
                    "email": "sara@example.com",
                    "role": "STUDENT",
                    "first_name": "Sara",
                    "last_name": "Student",
                    "date_joined": "2026-12-11T10:00:00Z",
                },
            },
            response_only=True,
        ),
    ],
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    """Authenticate credentials and return the user's DRF token."""
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    # authenticate() compares the password with the stored hash and rejects
    # inactive accounts.
    user = authenticate(
        request=request,
        username=serializer.validated_data["username"],
        password=serializer.validated_data["password"],
    )

    if user is None:
        # One message for both unknown users and wrong passwords avoids
        # revealing which usernames exist.
        return Response(
            {"detail": "Invalid username or password."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # get_or_create keeps the token stable across logins.
    token, _ = Token.objects.get_or_create(user=user)

    return Response(
        {
            "token": token.key,
            "user": UserSerializer(user).data,
        },
        status=status.HTTP_200_OK,
    )
