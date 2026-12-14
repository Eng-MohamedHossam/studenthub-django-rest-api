"""Permission classes for the courses app.

``has_permission()`` runs before the view and cannot see a row;
``has_object_permission()`` runs inside ``get_object()`` and checks ownership.
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.permissions import IsInstructor, IsStudent


class IsCourseOwnerOrReadOnly(BasePermission):
    """Read for any authenticated user, create for instructors, write for the owner."""

    def has_permission(self, request, view):
        # Fail closed even if a view forgets IsAuthenticated.
        if not request.user or not request.user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        # POST is instructor-only; PUT/PATCH/DELETE are decided per object.
        if request.method == "POST":
            return IsInstructor().has_permission(request, view)

        return True

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        # instructor_id is already loaded, so this costs no extra query.
        return obj.instructor_id == request.user.id


class IsEnrollmentOwnerOrReadOnly(BasePermission):
    """Create for students, delete for the enrolling student, read as filtered."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.method == "POST":
            return IsStudent().has_permission(request, view)

        return True

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        # Only the student who owns the enrollment may delete it.
        return obj.student_id == request.user.id
