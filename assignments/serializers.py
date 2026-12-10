"""
Serializers for the assignments app.

RESPONSIBILITY
--------------
Turn Assignment and Submission objects into JSON and validate incoming data.

The important rules live here because they are about the SHAPE of a request,
not about who is calling:

  * grade and feedback are read-only, so no request can set them;
  * a student cannot submit after the deadline;
  * a student cannot submit twice for the same assignment;
  * a student's identity comes from the token, never from the request body.

IMPLEMENTED IN PHASE 3.
"""
