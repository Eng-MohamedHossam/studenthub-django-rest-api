"""
Views for the assignments app.

RESPONSIBILITY
--------------
Two ModelViewSets (Assignment and Submission) plus one extra action:

    POST /api/submissions/<id>/grade/

The grade action belongs to the SubmissionViewSet as an @action method,
because it operates on one existing submission. It uses its own serializer
(writable grade and feedback) and its own permission check (the instructor
who owns the course), which keeps the student-facing update path free of any
writable grade field.

THE TWO LAYERS OF ACCESS CONTROL
--------------------------------
    permission_classes  -> "may this user call this action at all?"
    get_queryset()      -> "which rows exist for this user?"

The second one is what turns "you may not see this" into a clean 404 instead
of a 403 that confirms the row exists.
"""

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Assignment, Submission
from .permissions import (
    IsAssignmentCourseOwnerOrReadOnly,
    IsCourseInstructorForSubmission,
    IsSubmissionOwnerOrCourseInstructor,
)
from .serializers import (
    AssignmentSerializer,
    GradeSubmissionSerializer,
    SubmissionSerializer,
)


class AssignmentViewSet(viewsets.ModelViewSet):
    """
    /api/assignments/ and /api/assignments/<id>/

    PERMISSIONS
        GET          students: assignments of the courses they are enrolled in
                     instructors: assignments of the courses they teach
        POST         instructors only, and only inside their own course
        PUT/PATCH    only the instructor who owns the course
        DELETE       only the instructor who owns the course
    """

    serializer_class = AssignmentSerializer
    permission_classes = [IsAuthenticated, IsAssignmentCourseOwnerOrReadOnly]

    def get_queryset(self):
        """
        LIST-LEVEL FILTERING.

        A student must only see assignments for courses they joined. An
        instructor only sees assignments belonging to their own courses.

        Because the excluded rows never enter the queryset, asking for
        /api/assignments/<id>/ of somebody else's assignment returns 404, not
        403. The caller cannot even learn that the id exists.
        """
        user = self.request.user

        # During schema generation or any tooling that inspects the view
        # without a logged-in user, return an empty queryset instead of
        # touching attributes that AnonymousUser does not have.
        if not user or not user.is_authenticated:
            return Assignment.objects.none()

        # select_related joins course and instructor into the same query, so
        # serializing a list does not run one query per assignment.
        queryset = Assignment.objects.select_related(
            "course", "course__instructor"
        )

        if user.is_instructor:
            return queryset.filter(course__instructor=user)

        # A student sees only assignments of courses they enrolled in. The
        # enrollment table is the authority here; we never trust a query
        # parameter such as ?course=3.
        return queryset.filter(course__enrollments__student=user)


class SubmissionViewSet(viewsets.ModelViewSet):
    """
    /api/submissions/ and /api/submissions/<id>/

    PERMISSIONS
        GET          a student reads only their own submissions;
                     an instructor reads submissions from their own courses
        POST         students only (and they must be enrolled)
        PUT/PATCH    only the student who wrote the submission
        DELETE       not offered at all (405), like the specification
        POST .../grade/  only the instructor who owns the course
    """

    serializer_class = SubmissionSerializer
    permission_classes = [IsAuthenticated, IsSubmissionOwnerOrCourseInstructor]

    # The specification grants students "view/update own submissions", not
    # delete. Leaving "delete" out means DRF answers 405 Method Not Allowed,
    # which is a clear, honest answer instead of a half-supported operation.
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        """
        One query, two audiences.

        A student may only ever see submissions whose student_id is their own.
        An instructor may see every submission belonging to a course they
        teach. Nothing here reads a query parameter, so a client cannot widen
        its own view by crafting the URL.
        """
        user = self.request.user

        if not user or not user.is_authenticated:
            return Submission.objects.none()

        queryset = Submission.objects.select_related(
            "student", "assignment", "assignment__course"
        )

        if user.is_instructor:
            return queryset.filter(assignment__course__instructor=user)

        return queryset.filter(student=user)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated, IsCourseInstructorForSubmission],
    )
    def grade(self, request, pk=None):
        """
        POST /api/submissions/<id>/grade/

        REQUEST BODY
            {"grade": 95, "feedback": "Excellent work."}   (feedback optional)

        WHY A SEPARATE ACTION INSTEAD OF MAKING "grade" WRITABLE ON PATCH?
        Because there are two completely different users of this resource:

            the student  -> may edit "content", must never touch "grade"
            the instructor -> may set "grade", must never edit "content"

        One serializer cannot express both rules without becoming a pile of
        conditionals. Two endpoints, each with its own serializer and its own
        permission class, is the simpler and safer design.

        STATUS CODES
            401  no token
            403  authenticated student (has_permission fails)
            404  another instructor: the row is hidden by get_queryset()
            400  grade outside 0-100 or missing
            200  graded, and the updated submission is returned
        """
        # get_object() applies get_queryset() FIRST and then
        # has_object_permission(). That ordering is what makes a foreign
        # instructor's submission a 404 rather than a "forbidden" hint.
        submission = self.get_object()

        serializer = GradeSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Only these two columns are touched; content, student and assignment
        # keep their existing values. The student serializer can never reach
        # this code path because of the permission class above.
        submission.grade = serializer.validated_data["grade"]

        # feedback is optional, so an omitted value keeps whatever was there.
        if "feedback" in serializer.validated_data:
            submission.feedback = serializer.validated_data["feedback"]

        submission.save(update_fields=["grade", "feedback"])

        # The response uses the normal read serializer, so the shape of a
        # graded submission is identical to a normal retrieve.
        return Response(
            SubmissionSerializer(submission).data,
            status=status.HTTP_200_OK,
        )
