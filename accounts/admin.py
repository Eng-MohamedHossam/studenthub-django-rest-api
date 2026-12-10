"""
Django admin registration for the accounts app.

RESPONSIBILITY
--------------
The admin is Django's ready-made web interface for browsing and editing the
database. Registering a model here makes it visible at /admin/ without
writing any HTML.

The custom User model is registered with Django's built-in UserAdmin so that
passwords are hashed correctly instead of being saved as plain text.

IMPLEMENTED IN PHASE 2.
"""
