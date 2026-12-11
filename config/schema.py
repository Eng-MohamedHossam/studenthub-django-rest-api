"""
Reusable OpenAPI response helpers for the API documentation.

This module only builds drf-spectacular description objects. It does not
process requests and does not change any endpoint's behaviour.

WHY A SHARED MODULE?
--------------------
Every protected endpoint has the same three error responses:

    401  no token / invalid token
    403  authenticated, but the role or ownership rule fails
    404  the row does not exist or is hidden by get_queryset()

Writing the same OpenApiResponse objects in every view would bury the real
view logic. The helpers below keep the annotations short and consistent.
"""

from typing import Any, Dict, Optional

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiResponse


def error(
    description: str,
    example: Optional[Dict[str, Any]] = None,
) -> OpenApiResponse:
    """
    Describe an error response.

    DRF uses two shapes for errors:

        {"detail": "..."}          object-level / permission errors
        {"field": ["..."]}         serializer field errors

    Both are represented as a generic JSON object. The description explains
    which shape the endpoint produces, and the optional example makes it
    concrete in Swagger UI.
    """
    if example is None:
        return OpenApiResponse(
            response=OpenApiTypes.OBJECT,
            description=description,
        )

    return OpenApiResponse(
        response=OpenApiTypes.OBJECT,
        description=description,
        examples=[OpenApiExample("Example error", value=example)],
    )


def unauthorized() -> OpenApiResponse:
    """The standard DRF 401 response for a missing or invalid token."""
    return error(
        "Authentication failed: the Authorization header is missing or the "
        "token is invalid.",
        {"detail": "Authentication credentials were not provided."},
    )


def forbidden(message: str) -> OpenApiResponse:
    """The standard DRF 403 response for a role or ownership failure."""
    return error(
        "The caller is authenticated, but the role or ownership rule forbids "
        "this action.",
        {"detail": message},
    )


def forbidden_owner() -> OpenApiResponse:
    """
    A 403 from a has_object_permission() check.

    The project's object-permission classes do not define a custom message, so
    DRF uses its generic sentence. Role-permission classes do define messages
    (see IsStudent / IsInstructor), which is why forbidden() takes one.
    """
    return forbidden("You do not have permission to perform this action.")


def not_found() -> OpenApiResponse:
    """A 404, including rows hidden on purpose by a filtered queryset."""
    return error(
        "The object does not exist, or the per-user queryset hides it so the "
        "API does not reveal that it exists."
    )
