"""
Serializers for the accounts app.

RESPONSIBILITY
--------------
A serializer has two jobs:

  1. Convert a Python object (a User) into JSON so the API can send it.
  2. Validate incoming JSON before it is saved to the database, and convert
     it back into a Python object.

This app needs serializers for registration (write-only password) and for
returning the logged-in user's profile (no password field at all).

IMPLEMENTED IN PHASE 3.
"""
