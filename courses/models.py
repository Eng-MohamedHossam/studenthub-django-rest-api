"""Database models for the courses app."""

from django.conf import settings
from django.db import models


class Course(models.Model):
    """A course taught by exactly one instructor."""

    title = models.CharField(
        max_length=200,
        help_text="Short name shown in lists, for example 'Web Development'.",
    )

    # Optional free-form description; blank=True keeps it out of required
    # form validation.
    description = models.TextField(
        blank=True,
        help_text="Longer description of the course content.",
    )

    # PROTECT prevents deleting an instructor who still owns courses.
    # limit_choices_to filters form/admin dropdowns only; the serializer
    # enforces the role rule.
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="courses_taught",
        limit_choices_to={"role": "INSTRUCTOR"},
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # A stable order keeps list responses predictable.
        ordering = ["title"]

    def __str__(self):
        return self.title


class Enrollment(models.Model):
    """A student's registration in one course."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
        limit_choices_to={"role": "STUDENT"},
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )

    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-enrolled_at"]

        constraints = [
            # Block duplicate enrollments even if two requests race past the
            # serializer check.
            models.UniqueConstraint(
                fields=["student", "course"],
                name="unique_enrollment_per_student_course",
            ),
        ]

    def __str__(self):
        return f"{self.student.username} in {self.course.title}"
