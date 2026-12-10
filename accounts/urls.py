"""
URL routes for the accounts app.

RESPONSIBILITY
--------------
Map the two function-based views to public paths:

    POST /api/auth/register/
    POST /api/auth/login/

config/urls.py includes this file under the prefix "api/auth/", so the paths
written here are relative to that prefix.

WHY NO ROUTER HERE?
A router generates CRUD routes for a ViewSet. These two endpoints are single
functions, so plain path() entries are the honest description of the API.
"""

from django.urls import path

from .views import login_view, register_view

urlpatterns = [
    path("register/", register_view, name="register"),
    path("login/", login_view, name="login"),
]
