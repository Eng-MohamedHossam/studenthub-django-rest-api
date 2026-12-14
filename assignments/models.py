"""Database models for the assignments app."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from courses.models import Course


class Assignment(models.Model):
    """A task published inside one course."""

    title = models.CharField(max_length=200)

    description = models.TextField(
        blank=True,
        help_text="What the student must do.",
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="assignments",
    )

    # Timezone-aware so deadline comparisons are correct.
    deadline = models.DateTimeField(
        help_text="After this moment, submissions are rejected.",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["deadline"]

    def __str__(self):
        return f"{self.title} ({self.course.title})"


class Submission(models.Model):
    """One student's answer to one assignment, with its grade and feedback."""

    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name="submissions",
    )

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="submissions",
        limit_choices_to={"role": "STUDENT"},
    )

    content = models.TextField()

    submitted_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Set automatically when the row is created.",
    )

    # null means "not graded yet", which differs from a grade of 0.
    # Validators run only through forms/serializers; the CheckConstraint below
    # protects the database.
    grade = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Integer from 0 to 100. Empty until the instructor grades.",
    )

    feedback = models.TextField(
        blank=True,
        help_text="Instructor's written comments.",
    )

    class Meta:
        ordering = ["-submitted_at"]

        constraints = [
            # One submission per student per assignment, even under
            # concurrent requests.
            models.UniqueConstraint(
                fields=["assignment", "student"],
                name="unique_submission_per_student_assignment",
            ),

            # Keep grades within 0-100 at the database level. The null branch
            # makes "not graded yet" an explicit legal state.
            models.CheckConstraint(
                condition=(
                    models.Q(grade__isnull=True)
                    | (models.Q(grade__gte=0) & models.Q(grade__lte=100))
                ),
                name="submission_grade_between_0_and_100",
            ),
        ]

    def __str__(self):
        return f"{self.student.username} - {self.assignment.title}"
