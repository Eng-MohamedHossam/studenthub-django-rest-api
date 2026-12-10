"""
Database models for the accounts app.

RESPONSIBILITY
--------------
This app owns everything about *people*: the custom User model and its role
field, plus the matching database table.

WHY A CUSTOM USER MODEL?
------------------------
Django's built-in User has username, email and password, but this project
also needs to know whether a person is a STUDENT or an INSTRUCTOR. Adding a
field to Django's built-in model is not possible without changing Django
itself, so we define our own User class that inherits from AbstractUser and
adds one extra field.

AUTH_USER_MODEL (defined in config/settings/base.py) tells Django to use our
class everywhere instead of the built-in one.

IMPLEMENTED IN PHASE 2. Planned model:

    User(AbstractUser)
        username : inherited (unique)
        email    : inherited, made unique in our class
        password : inherited (stored as a hash, never as plain text)
        role     : "STUDENT" or "INSTRUCTOR"
"""
