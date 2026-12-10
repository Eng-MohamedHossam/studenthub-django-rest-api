"""
Django admin registration for the assignments app.

RESPONSIBILITY
--------------
Make Assignment and Submission editable at /admin/. This is handy while
demonstrating: you can show a grade appearing on a submission immediately
after the grading endpoint is called.
"""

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

    # Filtering by "assignment" is genuinely useful during the demo: it shows
    # all answers to one task. "submitted_at" lets you narrow by date.
    list_filter = ("assignment", "submitted_at")

    search_fields = (
        "student__username",
        "student__email",
        "assignment__title",
    )

    list_select_related = ("student", "assignment")

    # submitted_at is set by the database, so it must never be edited by hand.
    readonly_fields = ("submitted_at",)
