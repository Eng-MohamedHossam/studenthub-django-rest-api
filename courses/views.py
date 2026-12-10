"""
Views for the courses app.

RESPONSIBILITY
--------------
This file uses ModelViewSets, because Course and Enrollment are ordinary CRUD
resources: the five actions list / retrieve / create / update / destroy are
already implemented by Django REST Framework.

A ViewSet is registered with a router (see courses/urls.py), and the router
generates all the URL patterns for us.

Each viewset still customises two things:
  * permission_classes / get_permissions() -> who may call which action;
  * get_queryset() -> which rows this particular user is allowed to see.

IMPLEMENTED IN PHASE 4.
"""
