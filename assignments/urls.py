"""Router routes for assignments and submissions.

The ``grade`` action becomes POST /api/submissions/<pk>/grade/ automatically.
"""

from rest_framework.routers import SimpleRouter

from .views import AssignmentViewSet, SubmissionViewSet

router = SimpleRouter()

router.register("assignments", AssignmentViewSet, basename="assignment")
router.register("submissions", SubmissionViewSet, basename="submission")

urlpatterns = router.urls
