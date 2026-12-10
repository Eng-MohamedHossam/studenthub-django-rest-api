"""
Automated tests for the assignments app.

RESPONSIBILITY
--------------
Prove the rules that the API promises:

  * a student cannot submit to a course they are not enrolled in (403);
  * a student cannot submit twice (400);
  * a student cannot submit after the deadline (400);
  * a student cannot change grade or feedback, even with a hand-written
    PATCH request (400, or the field is ignored);
  * an instructor cannot grade a submission from another instructor's
    course (403/404);
  * an assignment is invisible to students who are not enrolled (404).

IMPLEMENTED IN PHASE 7.
"""
