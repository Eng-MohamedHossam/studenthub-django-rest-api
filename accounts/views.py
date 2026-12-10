"""
Views for the accounts app.

RESPONSIBILITY
--------------
A view receives an HTTP request and returns an HTTP response. For this app
the views are deliberately FUNCTION-BASED (FBVs), because each one is a
single, linear flow that a beginner can read from top to bottom:

    register_view : validate the form data -> create the user -> 201
    login_view    : check username/password -> create a token -> 200
    logout_view   : delete the caller's token -> 204
    me_view       : return the caller's own profile -> 200

Contrast this with courses/views.py, where a ModelViewSet handles five
repetitive CRUD actions.

IMPLEMENTED IN PHASE 4 (login/logout token logic is completed in Phase 5).
"""
