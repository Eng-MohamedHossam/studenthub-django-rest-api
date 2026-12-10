"""
Views for the assignments app.

RESPONSIBILITY
--------------
Two ModelViewSets (Assignment and Submission) plus one extra action:

    POST /api/submissions/<id>/grade/

The grade action belongs to the SubmissionViewSet as an @action method,
because it operates on one existing submission. It uses its own serializer
(writable grade and feedback) and its own permission check (the instructor
who owns the course), which keeps the student-facing update path free of any
writable grade field.

IMPLEMENTED IN PHASE 4.
"""
