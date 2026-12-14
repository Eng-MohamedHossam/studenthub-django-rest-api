"""Role-based permissions for the accounts app."""

from rest_framework.permissions import BasePermission


class IsStudent(BasePermission):
    """Allow only authenticated users with the STUDENT role."""

    # DRF uses this text in the 403 response body.
    message = "Only students can perform this action."

    def has_permission(self, request, view):
        # Authenticate first: AnonymousUser has no is_student attribute.
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.is_student


class IsInstructor(BasePermission):
    """Allow only authenticated users with the INSTRUCTOR role."""

    message = "Only instructors can perform this action."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.is_instructor
