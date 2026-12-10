"""
Permission classes for the courses app.

RESPONSIBILITY
--------------
Rules enforced here (all on the server):

  * Any authenticated user may READ courses.
  * Only an INSTRUCTOR may CREATE a course.
  * Only the instructor who owns a course may UPDATE or DELETE it.
  * Only a STUDENT may create an enrollment, and only for themselves.

The "owner" checks are object-level permissions: they need the actual Course
row, so they run in has_object_permission() rather than has_permission().

IMPLEMENTED IN PHASE 4.
"""
