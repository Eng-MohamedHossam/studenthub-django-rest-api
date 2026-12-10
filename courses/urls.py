"""
URL routes for the courses app.

RESPONSIBILITY
--------------
Register the viewsets on a DRF router:

    router = DefaultRouter()
    router.register("courses", CourseViewSet, basename="course")
    router.register("enrollments", EnrollmentViewSet, basename="enrollment")
    urlpatterns = router.urls

The router expands one registration into the full set of REST URLs:

    GET    /api/courses/        list
    POST   /api/courses/        create
    GET    /api/courses/3/      retrieve
    PUT    /api/courses/3/      update
    PATCH  /api/courses/3/      partial update
    DELETE /api/courses/3/      destroy

IMPLEMENTED IN PHASE 4.
"""
