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

from drf_spectacular.utils import (
    OpenApiExample,
    extend_schema,
    extend_schema_view,
)
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from config.schema import (
    error,
    forbidden,
    forbidden_owner,
    not_found,
    unauthorized,
)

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


@extend_schema(tags=["assignments"])
@extend_schema_view(
    list=extend_schema(
        summary="List visible assignments",
        description=(
            "**Access:** any authenticated user, but the rows depend on the "
            "role.\n\n"
            "- A **student** sees assignments for courses they are enrolled "
            "in.\n"
            "- An **instructor** sees assignments for courses they teach.\n\n"
            "The filtering is done by `get_queryset()`; no query parameter can "
            "widen it."
        ),
        responses={
            200: AssignmentSerializer(many=True),
            401: unauthorized(),
        },
    ),
    retrieve=extend_schema(
        summary="Retrieve one assignment",
        description=(
            "**Access:** a student enrolled in the assignment's course, or "
            "the instructor who owns that course. Other rows are filtered out "
            "and return 404."
        ),
        responses={
            200: AssignmentSerializer,
            401: unauthorized(),
            404: not_found(),
        },
    ),
    create=extend_schema(
        summary="Create an assignment (course instructor only)",
        description=(
            "**Access:** INSTRUCTOR role only, and the chosen `course` must "
            "belong to that instructor.\n\n"
            "A student receives 403. An instructor who names another "
            "instructor's course receives 400 from the serializer."
        ),
        responses={
            201: AssignmentSerializer,
            400: error(
                "The body is invalid, or the chosen course is not taught by "
                "the caller.",
                {
                    "course": [
                        "You can only create assignments for courses you "
                        "teach."
                    ]
                },
            ),
            401: unauthorized(),
            403: forbidden("Only instructors can perform this action."),
        },
        examples=[
            OpenApiExample(
                "Instructor creates an assignment",
                value={
                    "title": "Build a REST API",
                    "description": "Submit a short API design document.",
                    "course": 1,
                    "deadline": "2026-12-20T23:59:00Z",
                },
                request_only=True,
            )
        ],
    ),
    update=extend_schema(
        summary="Replace an assignment (course owner only)",
        description=(
            "**Access:** only the instructor who owns the assignment's "
            "course.\n\n"
            "An assignment cannot be moved to another course; sending a "
            "different `course` returns 400."
        ),
        responses={
            200: AssignmentSerializer,
            400: error(
                "The body is invalid, or the assignment is being moved to "
                "another course.",
                {
                    "course": [
                        "An assignment cannot be moved to another course."
                    ]
                },
            ),
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
    partial_update=extend_schema(
        summary="Partially update an assignment (course owner only)",
        description=(
            "**Access:** only the instructor who owns the assignment's "
            "course. Send only the fields that should change; the assignment "
            "cannot be moved to another course."
        ),
        responses={
            200: AssignmentSerializer,
            400: error(
                "The body is invalid, or the assignment is being moved to "
                "another course."
            ),
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
    destroy=extend_schema(
        summary="Delete an assignment (course owner only)",
        description=(
            "**Access:** only the instructor who owns the assignment's "
            "course. Deleting an assignment also deletes its submissions "
            "(database CASCADE)."
        ),
        responses={
            204: None,
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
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


@extend_schema(tags=["submissions"])
@extend_schema_view(
    list=extend_schema(
        summary="List visible submissions",
        description=(
            "**Access:** any authenticated user, but the rows depend on the "
            "role.\n\n"
            "- A **student** sees only their own submissions.\n"
            "- An **instructor** sees submissions for courses they teach.\n\n"
            "The filtering is done by `get_queryset()`; no query parameter can "
            "widen it. `DELETE` is not offered for submissions and returns "
            "405."
        ),
        responses={
            200: SubmissionSerializer(many=True),
            401: unauthorized(),
        },
    ),
    retrieve=extend_schema(
        summary="Retrieve one submission",
        description=(
            "**Access:** the student who wrote the submission, or the "
            "instructor who owns its course. Other rows are filtered out and "
            "return 404."
        ),
        responses={
            200: SubmissionSerializer,
            401: unauthorized(),
            404: not_found(),
        },
    ),
    create=extend_schema(
        summary="Submit an assignment (student only)",
        description=(
            "**Access:** STUDENT role only.\n\n"
            "Send only `assignment` and `content`. `student` is read-only and "
            "is taken from the token. `grade` and `feedback` cannot be sent "
            "here.\n\n"
            "The submission is rejected with 400 when the student is not "
            "enrolled, has already submitted this assignment, or the deadline "
            "has passed. An instructor receives 403."
        ),
        responses={
            201: SubmissionSerializer,
            400: error(
                "The assignment is invalid, the student is not enrolled, the "
                "student already submitted, the deadline has passed, or the "
                "body contains a read-only identity/grade field.",
                {
                    "assignment": [
                        "You have already submitted this assignment."
                    ]
                },
            ),
            401: unauthorized(),
            403: forbidden("Only students can perform this action."),
        },
        examples=[
            OpenApiExample(
                "Student submits assignment 1",
                value={
                    "assignment": 1,
                    "content": "This is my submission for the assignment.",
                },
                request_only=True,
            )
        ],
    ),
    update=extend_schema(
        summary="Replace a submission (student owner only)",
        description=(
            "**Access:** only the student who wrote the submission.\n\n"
            "An instructor can read the submission but cannot edit it (403). "
            "A graded submission is frozen, and the deadline still applies "
            "(400). The submission cannot be moved to another assignment."
        ),
        responses={
            200: SubmissionSerializer,
            400: error(
                "The body is invalid, the submission is already graded, the "
                "deadline has passed, or the assignment is being changed.",
                {
                    "detail": (
                        "This submission has already been graded and can no "
                        "longer be edited."
                    )
                },
            ),
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
    partial_update=extend_schema(
        summary="Partially update a submission (student owner only)",
        description=(
            "**Access:** only the student who wrote the submission. Send only "
            "the fields that should change; the same deadline and graded-"
            "submission rules apply."
        ),
        responses={
            200: SubmissionSerializer,
            400: error(
                "The body is invalid, the submission is already graded, the "
                "deadline has passed, or the assignment is being changed."
            ),
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
)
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

    @extend_schema(
        tags=["submissions"],
        operation_id="submissions_grade",
        summary="Grade a submission (course instructor only)",
        description=(
            "**Custom action:** `POST /api/submissions/{id}/grade/`.\n\n"
            "**Access:** only the instructor who owns the submission's "
            "course.\n\n"
            "- A student receives 403 (authenticated, wrong role).\n"
            "- Another instructor receives 404 because the submission is "
            "hidden by `get_queryset()`.\n\n"
            "Send `grade` (integer 0-100, required) and optional `feedback`. "
            "Grading changes only these two fields; the student's `content` "
            "is untouched. After grading, the student can no longer edit the "
            "submission."
        ),
        request=GradeSubmissionSerializer,
        responses={
            200: SubmissionSerializer,
            400: error(
                "The grade is missing or outside 0-100.",
                {"grade": ["Ensure this value is less than or equal to 100."]},
            ),
            401: unauthorized(),
            403: forbidden(
                "Only the instructor who owns the course can grade its "
                "submissions."
            ),
            404: not_found(),
        },
        examples=[
            OpenApiExample(
                "Instructor grades the submission",
                value={
                    "grade": 90,
                    "feedback": "Good structure. Keep the error handling.",
                },
                request_only=True,
            ),
            OpenApiExample(
                "Updated submission",
                value={
                    "id": 1,
                    "assignment": 1,
                    "assignment_title": "Build a REST API",
                    "student": 2,
                    "student_username": "sara",
                    "content": "This is my submission for the assignment.",
                    "submitted_at": "2026-12-11T10:00:00Z",
                    "grade": 90,
                    "feedback": "Good structure. Keep the error handling.",
                },
                response_only=True,
            ),
        ],
    )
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
