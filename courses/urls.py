"""Router routes for courses and enrollments.

SimpleRouter is used instead of DefaultRouter so each app does not publish
its own API root under the shared /api/ prefix.
"""

from rest_framework.routers import SimpleRouter

from .views import CourseViewSet, EnrollmentViewSet

router = SimpleRouter()

# basename is required because both viewsets override get_queryset().
router.register("courses", CourseViewSet, basename="course")
router.register("enrollments", EnrollmentViewSet, basename="enrollment")

urlpatterns = router.urls
