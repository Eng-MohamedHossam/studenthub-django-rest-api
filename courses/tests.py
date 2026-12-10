"""
Automated tests for the courses app.

RESPONSIBILITY
--------------
Prove the rules that the API promises:

  * a student cannot create a course (403);
  * an instructor cannot edit somebody else's course (403/404);
  * a student cannot enroll twice in the same course (400);
  * an instructor cannot create an enrollment (403);
  * anonymous requests are rejected (401).

IMPLEMENTED IN PHASE 7.
"""
