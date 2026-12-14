"""ViewSets for assignments and submissions, plus the grading action.

``permission_classes`` controls who may call an action; ``get_queryset()``
controls which rows exist for the caller, so hidden rows return 404.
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
    """Assignments visible to the caller.

    Students see assignments for courses they are enrolled in; instructors
    see their own courses' assignments; only the course owner may write.
    """

    serializer_class = AssignmentSerializer
    permission_classes = [IsAuthenticated, IsAssignmentCourseOwnerOrReadOnly]

    def get_queryset(self):
        """Filter assignments by enrollment or course ownership."""
        user = self.request.user

        # Schema generation may inspect the view without an authenticated
        # request.
        if not user or not user.is_authenticated:
            return Assignment.objects.none()

        # Join course and instructor to avoid one query per assignment.
        queryset = Assignment.objects.select_related(
            "course", "course__instructor"
        )

        if user.is_instructor:
            return queryset.filter(course__instructor=user)

        # Enrollment is the authority; no query parameter is trusted.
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
    """Submissions and the custom grading action.

    Students see and edit only their own submissions; instructors see
    submissions in their courses and grade through the separate action.
    DELETE is not offered.
    """

    serializer_class = SubmissionSerializer
    permission_classes = [IsAuthenticated, IsSubmissionOwnerOrCourseInstructor]

    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        """Filter submissions by student ownership or course ownership."""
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
        """Grade one submission and return the updated object.

        A separate action keeps writable grade/feedback out of the
        student-facing serializer.
        """
        # get_object() applies the filtered queryset before the object
        # permission, so a foreign instructor gets 404 rather than 403.
        submission = self.get_object()

        serializer = GradeSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Only grade and feedback change; content, student and assignment are
        # preserved.
        submission.grade = serializer.validated_data["grade"]

        if "feedback" in serializer.validated_data:
            submission.feedback = serializer.validated_data["feedback"]

        submission.save(update_fields=["grade", "feedback"])

        return Response(
            SubmissionSerializer(submission).data,
            status=status.HTTP_200_OK,
        )
