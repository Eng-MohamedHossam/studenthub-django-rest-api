"""
Permission classes for the assignments app.

Three classes, because three different questions are asked:

    IsAssignmentCourseOwnerOrReadOnly
        "may this user create/edit/delete this assignment?"
        (the owner is the instructor of the assignment's course)

    IsSubmissionOwnerOrCourseInstructor
        "may this user read/change this submission?"
        (its student reads and edits it; the course's instructor only reads it)

    IsCourseInstructorForSubmission
        "may this user grade this submission?"
        (reserved for the instructor who owns the course - used by the
        custom "grade" action)

WHY THE QUERYSETS STILL MATTER
------------------------------
These classes protect single objects. They do not stop a list endpoint from
returning rows the caller should not see. That is the job of each viewset's
get_queryset(). The two mechanisms are complementary:

    list / filter  -> get_queryset()          (prevents leaking many rows)
    one object     -> has_object_permission() (prevents acting on one row)
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.permissions import IsInstructor, IsStudent


class IsAssignmentCourseOwnerOrReadOnly(BasePermission):
    """Assignments may be read by anyone allowed by the queryset, but only the course's instructor may write."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        # Only instructors may create an assignment. The generic IsInstructor
        # class holds that rule once for the whole project. Ownership of the
        # chosen course is verified twice: by AssignmentSerializer.validate()
        # (400 if the course is not theirs) and by the object check below
        # (403/404 when editing an existing row).
        if request.method == "POST":
            return IsInstructor().has_permission(request, view)

        return True

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        # obj is an Assignment; its course must belong to the caller.
        return obj.course.instructor_id == request.user.id


class IsSubmissionOwnerOrCourseInstructor(BasePermission):
    """
    Read: the student who wrote it, or the instructor of its course.
    Write (PUT/PATCH): the student who wrote it, and only that student.

    Instructors never write through this viewset. They grade through the
    "grade" action, which uses its own permission class. Keeping the two paths
    separate is what stops an instructor (or a student) from editing "content"
    while pretending to grade.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Only students create submissions; IsStudent holds that role rule.
        if request.method == "POST":
            return IsStudent().has_permission(request, view)

        return True

    def has_object_permission(self, request, view, obj):
        user = request.user

        if request.method in SAFE_METHODS:
            if user.is_instructor:
                # An instructor may read submissions only for their own courses.
                return obj.assignment.course.instructor_id == user.id
            return obj.student_id == user.id

        # Any write must come from the student who owns the submission. The
        # serializer then decides whether the submission is still editable
        # (not graded, before the deadline).
        return obj.student_id == user.id


class IsCourseInstructorForSubmission(BasePermission):
    """Permission for the custom grading action."""

    # Used when the caller fails has_permission(), for example a student.
    message = "Only the instructor who owns the course can grade its submissions."

    def has_permission(self, request, view):
        # Reuse the generic instructor role test; the object check below adds
        # the course-ownership requirement.
        return IsInstructor().has_permission(request, view)

    def has_object_permission(self, request, view, obj):
        # obj is a Submission. Only the instructor of its assignment's course
        # may grade it. A different instructor receives 404 before reaching
        # this line, because the viewset's queryset hides the row.
        return obj.assignment.course.instructor_id == request.user.id
