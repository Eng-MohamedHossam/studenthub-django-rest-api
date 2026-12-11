"""
Views for the accounts app.

WHY FUNCTION-BASED VIEWS HERE?
------------------------------
Registration and login are each ONE linear flow:

    read the body -> validate it -> do one thing -> return one response

There is no "list", "retrieve", "update" or "delete" to share, so a ViewSet
would add machinery without removing repetition. A function showing the whole
request/response flow in ten lines is easier to read, easier to explain in a
viva, and impossible to misconfigure.

The CRUD resources (courses, enrollments, assignments, submissions) use
ModelViewSets instead, because there the five standard actions ARE repeated
five times, and DRF already implements them.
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


# @api_view does three things:
#   1. it only accepts the listed HTTP methods (anything else -> 405),
#   2. it parses the body according to Content-Type (JSON works out of the box),
#   3. it returns a DRF Response that is rendered as JSON.
# @permission_classes([AllowAny]) overrides the project default
# (IsAuthenticated), because a visitor cannot have a token before logging in.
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
    """
    POST /api/auth/register/

    REQUEST BODY
        {"username": "...", "email": "...", "password": "...",
         "role": "STUDENT" | "INSTRUCTOR"}

    RESPONSE
        201 Created + the new user without any password field
        400 Bad Request + {"field": ["message"]} when validation fails

    FLOW
        serializer.is_valid() runs every validator from Phase 3: unique
        username/e-mail, the role choices, and Django's password rules. With
        raise_exception=True, an invalid body is turned into a 400 response
        immediately, so the rest of the function only ever sees clean data.
    """
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    # save() calls RegisterSerializer.create(), which calls create_user() and
    # therefore stores a hashed password.
    user = serializer.save()

    # The response uses UserSerializer, not RegisterSerializer, so only the
    # public profile is sent back. (RegisterSerializer would omit the password
    # too, but UserSerializer makes the "no password in responses" rule
    # explicit.)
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
    """
    POST /api/auth/login/

    REQUEST BODY
        {"username": "...", "password": "..."}

    RESPONSE
        200 OK + {"token": "...", "user": {...}}
        400 Bad Request when credentials are missing or wrong

    WHY 400 AND NOT 401 FOR WRONG CREDENTIALS?
        401 means "this endpoint requires authentication and you did not
        provide it". A login endpoint is SUPPOSED to be callable without
        authentication; the body simply contained wrong values, which is a
        validation error. DRF's own obtain_auth_token view also answers 400.
        Every PROTECTED endpoint will answer 401 when the token is absent.
    """
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    # authenticate() checks the password against the stored HASH (it never
    # compares plain text) and also refuses inactive accounts. It returns
    # None when anything is wrong, which is why we check for None below
    # instead of guessing which part failed.
    user = authenticate(
        request=request,
        username=serializer.validated_data["username"],
        password=serializer.validated_data["password"],
    )

    if user is None:
        # The same message for "unknown user" and "wrong password" is
        # deliberate: a different message would let an attacker discover
        # which usernames exist.
        return Response(
            {"detail": "Invalid username or password."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # get_or_create keeps the token stable: logging in twice returns the same
    # token instead of filling the table with new ones. The second value
    # ("created") is not needed here, so it is discarded with "_".
    token, _ = Token.objects.get_or_create(user=user)

    return Response(
        {
            "token": token.key,
            "user": UserSerializer(user).data,
        },
        status=status.HTTP_200_OK,
    )
