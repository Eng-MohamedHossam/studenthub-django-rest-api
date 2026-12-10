"""
URL routes for the courses app.

RESPONSIBILITY
--------------
Register the viewsets on a DRF router:

    router.register("courses", CourseViewSet, basename="course")
    router.register("enrollments", EnrollmentViewSet, basename="enrollment")

The router expands one registration into the full set of REST URLs:

    GET    /api/courses/        list
    POST   /api/courses/        create
    GET    /api/courses/3/      retrieve
    PUT    /api/courses/3/      update
    PATCH  /api/courses/3/      partial update
    DELETE /api/courses/3/      destroy

WHY SimpleRouter AND NOT DefaultRouter?
DefaultRouter adds an extra "/api/" page listing the routes of ITS OWN router.
Because this project has one router per app and includes two of them under the
same "/api/" prefix, two competing root pages would exist and only the first
would ever be reachable. SimpleRouter generates exactly the resource routes
and leaves the root to the project, which is less confusing to explain.
"""

from rest_framework.routers import SimpleRouter

from .views import CourseViewSet, EnrollmentViewSet

router = SimpleRouter()

# basename is required because these viewsets define get_queryset() instead of
# a plain queryset attribute; without it the router could not build URL names
# such as "course-detail" or "enrollment-list".
router.register("courses", CourseViewSet, basename="course")
router.register("enrollments", EnrollmentViewSet, basename="enrollment")

urlpatterns = router.urls
