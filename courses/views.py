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

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Course, Enrollment
from .permissions import IsCourseOwnerOrReadOnly, IsEnrollmentOwnerOrReadOnly
from .serializers import CourseSerializer, EnrollmentSerializer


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
