"""
URL routes for the assignments app.

RESPONSIBILITY
--------------
Register the viewsets on a router and expose the generated urls:

    router.register("assignments", AssignmentViewSet, basename="assignment")
    router.register("submissions", SubmissionViewSet, basename="submission")

The @action method named "grade" automatically becomes:

    POST /api/submissions/<pk>/grade/

No extra path() is needed: the router creates it. SimpleRouter is used for the
same reason as in courses/urls.py: one router per app should not each publish
its own API root page.
"""

from rest_framework.routers import SimpleRouter

from .views import AssignmentViewSet, SubmissionViewSet

router = SimpleRouter()

router.register("assignments", AssignmentViewSet, basename="assignment")
router.register("submissions", SubmissionViewSet, basename="submission")

urlpatterns = router.urls
