"""Shared drf-spectacular response helpers.

The helpers only build OpenApiResponse objects; they do not affect request
handling. They keep the 401/403/404 annotations consistent across views.
"""

from typing import Any, Dict, Optional

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiResponse


def error(
    description: str,
    example: Optional[Dict[str, Any]] = None,
) -> OpenApiResponse:
    """Describe an error response with an optional example."""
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
    """A 403 from has_object_permission(), which uses DRF's generic message."""
    return forbidden("You do not have permission to perform this action.")


def not_found() -> OpenApiResponse:
    """A 404, including rows hidden by a filtered queryset."""
    return error(
        "The object does not exist, or the per-user queryset hides it so the "
        "API does not reveal that it exists."
    )
