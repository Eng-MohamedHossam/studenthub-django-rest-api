"""
Views for the courses app.

WHY MODEL VIEWSETS HERE?
------------------------
Course and Enrollment are ordinary CRUD resources. A ModelViewSet already
implements list, retrieve, create, update, partial_update and destroy, so we
only write the parts that are specific to this project:

    serializer_class    - what JSON looks like
    permission_classes  - who may do what
    get_queryset()      - which rows this caller is allowed to see

ROUTING
-------
courses/urls.py registers these viewsets on a router, which generates all the
URL patterns from one line per resource.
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
    """
    /api/courses/ and /api/courses/<id>/

    PERMISSIONS
        GET          any authenticated user  (students browse available courses)
        POST         instructors only
        PUT/PATCH    only the course's instructor
        DELETE       only the course's instructor

    WHY NO get_queryset() FILTER?
        Because every logged-in user is allowed to see every course. There is
        nothing private to hide at the list level. "Private" data in this
        project lives in enrollments and submissions, not in the course
        catalogue itself.
    """

    # select_related("instructor") joins the user table in the same query.
    # Without it, serializing 20 courses would run 20 extra queries to fetch
    # each instructor's username (the classic "N+1 queries" problem).
    queryset = Course.objects.select_related("instructor")

    serializer_class = CourseSerializer

    # Both classes run: IsAuthenticated decides 401 vs 403, and the second
    # class decides role/ownership.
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
    """
    /api/enrollments/ and /api/enrollments/<id>/

    A student sees and deletes only their own enrollments. An instructor sees
    (but cannot change) the enrollments of the courses they teach.

    WHY PUT/PATCH ARE DISABLED
        Moving an enrollment to another course is the same as deleting it and
        enrolling again. Offering an update would add a rule with no purpose,
        so http_method_names simply does not include put/patch.
    """

    queryset = Enrollment.objects.select_related("student", "course")
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated, IsEnrollmentOwnerOrReadOnly]

    # Only these HTTP methods exist for this resource; anything else (PUT,
    # PATCH) gets an automatic 405 Method Not Allowed.
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        """
        THE LIST-LEVEL SECURITY RULE.

        This method is called for list, retrieve, update and destroy. Every
        row the caller is not entitled to see is simply absent from the
        queryset, so DRF answers 404 Not Found instead of "403 and by the way
        this enrollment exists". That is deliberate: 404 leaks nothing.

        Note that self.request.user is always the token owner. The client
        cannot ask for somebody else's list by adding a query parameter,
        because nothing here reads request.query_params.
        """
        user = self.request.user

        # Guard for tooling (for example schema generation) that may inspect
        # the view without an authenticated request. AnonymousUser has no
        # is_instructor attribute, so return an empty queryset instead.
        if not user or not user.is_authenticated:
            return Enrollment.objects.none()

        queryset = Enrollment.objects.select_related("student", "course")

        if user.is_instructor:
            # An instructor may inspect who joined their own courses.
            return queryset.filter(course__instructor=user)

        # A student sees only their own rows.
        return queryset.filter(student=user)
