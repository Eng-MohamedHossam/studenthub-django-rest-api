"""Django admin configuration for courses and enrollments."""

from django.contrib import admin

from .models import Course, Enrollment


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Admin list and form for courses."""

    list_display = ("title", "instructor", "created_at")
    list_filter = ("instructor", "created_at")
    search_fields = ("title", "description", "instructor__username")

    # Fetch instructors in the same query instead of one query per course.
    list_select_related = ("instructor",)

    readonly_fields = ("created_at",)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    """Admin list and form for enrollments."""

    list_display = ("student", "course", "enrolled_at")
    list_filter = ("course", "enrolled_at")
    search_fields = ("student__username", "student__email", "course__title")
    list_select_related = ("student", "course")
    readonly_fields = ("enrolled_at",)
