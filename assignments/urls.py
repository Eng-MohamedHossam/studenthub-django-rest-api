"""
URL routes for the assignments app.

RESPONSIBILITY
--------------
Register the viewsets on a router and expose the generated urls:

    router.register("assignments", AssignmentViewSet, basename="assignment")
    router.register("submissions", SubmissionViewSet, basename="submission")

The @action method named "grade" automatically becomes:

    POST /api/submissions/<pk>/grade/

No extra path() is needed: the router creates it.

IMPLEMENTED IN PHASE 4.
"""
