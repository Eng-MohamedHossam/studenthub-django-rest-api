"""
Permission classes for the courses app.

TWO KINDS OF CHECK
------------------
    has_permission(request, view)
        Runs before the view. It cannot see a database row, so it can only
        answer "is this user an instructor / a student?".

    has_object_permission(request, view, obj)
        Runs inside get_object(), so it knows the exact row. This is where
        "is this MY course?" and "is this MY enrollment?" belong.

SAFE_METHODS is DRF's list of read-only methods: GET, HEAD, OPTIONS. Writing
"if request.method in SAFE_METHODS" is clearer (and less error-prone) than
listing the three methods by hand.
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.permissions import IsInstructor, IsStudent


class IsCourseOwnerOrReadOnly(BasePermission):
    """
    Permissions for CourseViewSet.

        READ     any authenticated user      (students browse available courses)
        CREATE   instructors only
        UPDATE   only the instructor who owns the course
        DELETE   only the instructor who owns the course

    Students never reach the object check for writes: their attempt is already
    stopped by the CREATE rule or by the object rule, and the response is 403,
    not 404. A 403 is correct here because every authenticated user may already
    SEE every course, so refusing the write reveals nothing new.
    """

    def has_permission(self, request, view):
        # Fail closed: even if a view forgot IsAuthenticated, anonymous
        # requests are still refused.
        if not request.user or not request.user.is_authenticated:
            return False

        # Reading is open to every logged-in user.
        if request.method in SAFE_METHODS:
            return True

        # Creating a course is an instructor-only action. The generic
        # IsInstructor class already answers that question, so it is reused
        # instead of repeating the role comparison here.
        # For PUT/PATCH/DELETE the answer must wait for the actual object,
        # which is checked in has_object_permission().
        if request.method == "POST":
            return IsInstructor().has_permission(request, view)

        return True

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        # obj is a Course. instructor_id is the stored foreign key, so this
        # comparison costs no extra query.
        return obj.instructor_id == request.user.id


class IsEnrollmentOwnerOrReadOnly(BasePermission):
    """
    Permissions for EnrollmentViewSet.

        READ     allowed; the viewset's get_queryset() already limits the rows
                 to "my own enrollments" (students) or "enrollments in my
                 courses" (instructors)
        CREATE   students only
        DELETE   only the student who owns the enrollment

    An instructor may read the enrollments of their courses but never change
    or delete them.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # An instructor has no enrollments of their own, so creating one is a
        # role error, not a data error. 403 is the honest answer. The generic
        # IsStudent class provides the role test.
        if request.method == "POST":
            return IsStudent().has_permission(request, view)

        return True

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        # obj is an Enrollment: only its student may delete it.
        return obj.student_id == request.user.id
