"""Permission classes for the assignments app.

These classes protect single objects; each viewset's ``get_queryset()``
limits which rows a caller can reach in the first place.
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.permissions import IsInstructor, IsStudent


class IsAssignmentCourseOwnerOrReadOnly(BasePermission):
    """Read via the filtered queryset; create for instructors; write for the course owner."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        # Course ownership is checked by the serializer on create and by the
        # object permission below on existing rows.
        if request.method == "POST":
            return IsInstructor().has_permission(request, view)

        return True

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        return obj.course.instructor_id == request.user.id


class IsSubmissionOwnerOrCourseInstructor(BasePermission):
    """Read by the author or the course instructor; write by the author only."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.method == "POST":
            return IsStudent().has_permission(request, view)

        return True

    def has_object_permission(self, request, view, obj):
        user = request.user

        if request.method in SAFE_METHODS:
            if user.is_instructor:
                return obj.assignment.course.instructor_id == user.id
            return obj.student_id == user.id

        # The serializer decides whether the submission is still editable.
        return obj.student_id == user.id


class IsCourseInstructorForSubmission(BasePermission):
    """Allow grading only by the instructor who owns the course."""

    message = "Only the instructor who owns the course can grade its submissions."

    def has_permission(self, request, view):
        # The object check below adds the course-ownership requirement.
        return IsInstructor().has_permission(request, view)

    def has_object_permission(self, request, view, obj):
        # Another instructor never reaches this line: get_queryset() hides
        # the row and get_object() returns 404 first.
        return obj.assignment.course.instructor_id == request.user.id
