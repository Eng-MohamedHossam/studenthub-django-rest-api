"""
Django admin registration for the courses app.

RESPONSIBILITY
--------------
Make Course and Enrollment editable at /admin/ so that data can be seeded
and inspected quickly during the demonstration, without writing SQL.
"""

from django.contrib import admin

from .models import Course, Enrollment


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Admin list and form for courses."""

    # Columns shown in the course list.
    list_display = ("title", "instructor", "created_at")

    # Filters in the right-hand sidebar.
    list_filter = ("instructor", "created_at")

    # The double underscore means "search in a field of the related object":
    # instructor__username searches Course -> instructor -> username.
    search_fields = ("title", "description", "instructor__username")

    # Without this, showing 20 courses with their instructor would run 1 query
    # for the courses plus 20 more (one per row) to fetch each instructor.
    # list_select_related tells Django to fetch them together in one query.
    list_select_related = ("instructor",)

    # auto_now_add fields are already non-editable, but listing them here
    # makes that explicit in the form.
    readonly_fields = ("created_at",)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    """Admin list and form for enrollments."""

    list_display = ("student", "course", "enrolled_at")
    list_filter = ("course", "enrolled_at")
    search_fields = ("student__username", "student__email", "course__title")
    list_select_related = ("student", "course")
    readonly_fields = ("enrolled_at",)
