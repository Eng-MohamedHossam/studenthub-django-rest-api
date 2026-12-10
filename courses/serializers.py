"""
Serializers for the courses app.

RESPONSIBILITY
--------------
Turn Course and Enrollment objects into JSON, and validate incoming JSON.

The most important rule here: the "student" field of an enrollment is taken
from the logged-in user, not from the request body. A student can only enroll
themselves, and an instructor cannot enroll at all.

IMPLEMENTED IN PHASE 3.
"""
