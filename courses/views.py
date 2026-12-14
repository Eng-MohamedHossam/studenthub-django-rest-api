"""Views for the courses app.

Course and Enrollment are ordinary CRUD resources, so ModelViewSets supply
the standard actions. courses/urls.py registers both on a router.
"""

from drf_spectacular.utils import (
    OpenApiExample,
    extend_schema,
    extend_schema_view,
)
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from config.schema import (
    error,
    forbidden,
    forbidden_owner,
    not_found,
    unauthorized,
)

from .models import Course, Enrollment
from .permissions import IsCourseOwnerOrReadOnly, IsEnrollmentOwnerOrReadOnly
from .serializers import CourseSerializer, EnrollmentSerializer


@extend_schema(tags=["courses"])
@extend_schema_view(
    list=extend_schema(
        summary="List all courses",
        description=(
            "**Access:** any authenticated user (student or instructor).\n\n"
            "Every course is visible to every logged-in user; there is no "
            "per-user filtering on the course catalogue. A valid token is "
            "still required."
        ),
        responses={
            200: CourseSerializer(many=True),
            401: unauthorized(),
        },
    ),
    retrieve=extend_schema(
        summary="Retrieve one course",
        description=(
            "**Access:** any authenticated user. Returns 404 when no course "
            "with this id exists."
        ),
        responses={
            200: CourseSerializer,
            401: unauthorized(),
            404: not_found(),
        },
    ),
    create=extend_schema(
        summary="Create a course (instructor only)",
        description=(
            "**Access:** INSTRUCTOR role only.\n\n"
            "`instructor` is read-only and is taken from the token. Sending "
            "`instructor` in the body is rejected with 400 instead of being "
            "silently ignored. A student receives 403."
        ),
        responses={
            201: CourseSerializer,
            400: error(
                "The body is invalid, for example a missing title or a "
                "supplied instructor field.",
                {
                    "instructor": [
                        "Do not send 'instructor'. It is taken from your "
                        "authentication token."
                    ]
                },
            ),
            401: unauthorized(),
            403: forbidden("Only instructors can perform this action."),
        },
        examples=[
            OpenApiExample(
                "Instructor creates a course",
                value={
                    "title": "Web Development",
                    "description": "An introduction to Django and DRF.",
                },
                request_only=True,
            )
        ],
    ),
    update=extend_schema(
        summary="Replace a course (owner only)",
        description=(
            "**Access:** only the instructor stored on this course.\n\n"
            "Courses are readable by every authenticated user, so a non-owner "
            "receives 403 rather than 404: the row is already visible."
        ),
        responses={
            200: CourseSerializer,
            400: error("The body is invalid."),
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
    partial_update=extend_schema(
        summary="Partially update a course (owner only)",
        description=(
            "**Access:** only the instructor stored on this course. Send only "
            "the fields that should change."
        ),
        responses={
            200: CourseSerializer,
            400: error("The body is invalid."),
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
    destroy=extend_schema(
        summary="Delete a course (owner only)",
        description=(
            "**Access:** only the instructor stored on this course.\n\n"
            "Deleting a course also deletes its enrollments and assignments, "
            "and the assignments' submissions (database CASCADE)."
        ),
        responses={
            204: None,
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
)
class CourseViewSet(viewsets.ModelViewSet):
    """Course catalogue.

    Any authenticated user may read; only instructors may create; only the
    owning instructor may update or delete. Every course is visible, so there
    is no queryset filtering.
    """

    # Join the instructor row to avoid one query per course.
    queryset = Course.objects.select_related("instructor")

    serializer_class = CourseSerializer

    # IsAuthenticated decides 401 vs 403; the second class checks role and
    # ownership.
    permission_classes = [IsAuthenticated, IsCourseOwnerOrReadOnly]


@extend_schema(tags=["enrollments"])
@extend_schema_view(
    list=extend_schema(
        summary="List visible enrollments",
        description=(
            "**Access:** any authenticated user, but the rows depend on the "
            "role.\n\n"
            "- A **student** sees only their own enrollments.\n"
            "- An **instructor** sees enrollments for courses they teach.\n\n"
            "The filtering is done by `get_queryset()`; no query parameter can "
            "widen it."
        ),
        responses={
            200: EnrollmentSerializer(many=True),
            401: unauthorized(),
        },
    ),
    retrieve=extend_schema(
        summary="Retrieve one enrollment",
        description=(
            "**Access:** the student who owns the enrollment, or the "
            "instructor of its course. Other rows are filtered out and return "
            "404."
        ),
        responses={
            200: EnrollmentSerializer,
            401: unauthorized(),
            404: not_found(),
        },
    ),
    create=extend_schema(
        summary="Enroll in a course (student only)",
        description=(
            "**Access:** STUDENT role only.\n\n"
            "Send only `course`. `student` is read-only and is taken from the "
            "token; sending it returns 400. A duplicate enrollment also "
            "returns 400. An instructor receives 403."
        ),
        responses={
            201: EnrollmentSerializer,
            400: error(
                "The course is missing, the student was supplied, or the "
                "student is already enrolled.",
                {"course": ["You are already enrolled in this course."]},
            ),
            401: unauthorized(),
            403: forbidden("Only students can perform this action."),
        },
        examples=[
            OpenApiExample(
                "Student enrolls in course 1",
                value={"course": 1},
                request_only=True,
            )
        ],
    ),
    destroy=extend_schema(
        summary="Leave a course (enrollment owner only)",
        description=(
            "**Access:** only the student who owns the enrollment.\n\n"
            "An instructor may see enrollments in their courses but cannot "
            "delete them (403). An unrelated student's row is filtered out "
            "(404). `PUT` and `PATCH` are not supported for this resource and "
            "return 405."
        ),
        responses={
            204: None,
            401: unauthorized(),
            403: forbidden_owner(),
            404: not_found(),
        },
    ),
)
class EnrollmentViewSet(viewsets.ModelViewSet):
    """Student enrollments.

    Students see and delete their own rows; instructors see, but cannot
    change, enrollments in their courses. PUT and PATCH are disabled because
    moving an enrollment is equivalent to leaving and re-enrolling.
    """

    queryset = Enrollment.objects.select_related("student", "course")
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated, IsEnrollmentOwnerOrReadOnly]

    # Anything outside this list (PUT, PATCH) returns 405.
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        """Restrict rows to the caller's enrollments or taught courses.

        Hidden rows are simply absent, so DRF returns 404 without revealing
        that they exist.
        """
        user = self.request.user

        # Schema generation may inspect the view without an authenticated
        # request; AnonymousUser has no is_instructor attribute.
        if not user or not user.is_authenticated:
            return Enrollment.objects.none()

        queryset = Enrollment.objects.select_related("student", "course")

        if user.is_instructor:
            return queryset.filter(course__instructor=user)

        return queryset.filter(student=user)
