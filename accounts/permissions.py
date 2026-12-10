"""
Permission classes for the accounts app.

RESPONSIBILITY
--------------
Permissions answer the question "is this user allowed to do this?".

Two different checks are needed, and both happen on the SERVER:

  1. Role check (has_permission) - "is this user an INSTRUCTOR?".
     Used by views such as course creation.

  2. Object check (has_object_permission) - "does this specific course belong
     to this instructor?". Used when editing or deleting one row.

Hiding a button in Postman or Swagger is never enough: anybody can send the
same HTTP request with curl. The classes in this file are what actually stop
them.

IMPLEMENTED IN PHASE 4 (used by every app's views in Phase 5).
"""
