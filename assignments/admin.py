"""Django admin configuration for assignments and submissions."""

from django.contrib import admin

from .models import Assignment, Submission


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    """Admin list and form for assignments."""

    list_display = ("title", "course", "deadline", "created_at")
    list_filter = ("course", "deadline")
    search_fields = ("title", "description", "course__title")
    list_select_related = ("course",)
    readonly_fields = ("created_at",)


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    """Admin list and form for submissions."""

    list_display = ("student", "assignment", "submitted_at", "grade")
    list_filter = ("assignment", "submitted_at")

    search_fields = (
        "student__username",
        "student__email",
        "assignment__title",
    )

    list_select_related = ("student", "assignment")

    # Set by the database; never editable by hand.
    readonly_fields = ("submitted_at",)
