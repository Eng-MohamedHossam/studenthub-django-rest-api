"""
Reusable role permissions for the accounts app.

RESPONSIBILITY
--------------
A permission class answers one question: "may this user call this view?".

DRF calls has_permission() on EVERY request, before the view body runs, and
turns a False result into:

    401 Unauthorized  if the request had no valid credentials
    403 Forbidden     if the caller is authenticated but the rule fails

These two classes are role tests, so they are reusable everywhere: another
app's view only needs permission_classes = [IsAuthenticated, IsInstructor].
"""

from rest_framework.permissions import BasePermission


class IsStudent(BasePermission):
    """Allow the request only when the authenticated user has the STUDENT role."""

    # DRF uses this text in the 403 response body.
    message = "Only students can perform this action."

    def has_permission(self, request, view):
        # The order matters: "request.user and request.user.is_authenticated"
        # short-circuits for anonymous visitors. An AnonymousUser object has
        # no is_student attribute, so checking it first would raise an
        # AttributeError instead of returning a clean 403.
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.is_student


class IsInstructor(BasePermission):
    """Allow the request only when the authenticated user has the INSTRUCTOR role."""

    message = "Only instructors can perform this action."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.is_instructor
