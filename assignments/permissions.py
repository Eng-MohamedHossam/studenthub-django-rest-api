"""
Permission classes for the assignments app.

RESPONSIBILITY
--------------
Rules enforced here (all on the server):

  * Only the instructor who owns a course may create, edit or delete its
    assignments.
  * A student may read only assignments from courses they are enrolled in.
  * A student may read and edit only their OWN submission.
  * Only the course's instructor may grade a submission.

The "own course" and "own submission" tests need the actual row, so they are
object-level permissions. The role tests are plain has_permission() checks.

IMPLEMENTED IN PHASE 4.
"""
