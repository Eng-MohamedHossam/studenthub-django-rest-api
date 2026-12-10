"""
Main URL configuration for the StudentHub project.

HOW DJANGO URL ROUTING WORKS
----------------------------
Django receives a request for a path such as "/api/courses/3/" and walks the
"urlpatterns" list from top to bottom. The first pattern whose path matches
is used, and its view function is called. If nothing matches, Django returns
404.

Two kinds of entries are used in this project:

    path("admin/", admin.site.urls)
        Includes a whole set of URLs that another module already defines.
        admin.site.urls contains every page of the Django admin.

    path("api/", include("courses.urls"))
        Includes the URLs of one of our own apps. The include() function
        hands "/api/..." over to courses/urls.py, which decides the rest.
        (Added in Phase 4.)

This file only exists to connect the pieces. The real endpoint definitions
live inside each app, which keeps the project modular.
"""

from django.contrib import admin
from django.urls import path

urlpatterns = [
    # The Django admin. It is available at /admin/ from the first day, which
    # is also how we will create the first superuser in Phase 2.
    path("admin/", admin.site.urls),
]

# Phase 4 will add the API routes here, for example:
#
#     path("api/auth/", include("accounts.urls")),
#     path("api/", include("courses.urls")),
#     path("api/", include("assignments.urls")),
#
# Phase 6 will add the documentation routes:
#
#     path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
#     path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
