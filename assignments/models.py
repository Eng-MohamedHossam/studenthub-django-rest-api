"""
Database models for the assignments app.

RESPONSIBILITY
--------------
This app owns two tables:

    Assignment  -> a task that belongs to one course and has a deadline
    Submission  -> one student's answer to one assignment, plus its grade
"""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

# A direct import between our own apps is fine here: assignments logically
# depends on courses (an assignment cannot exist without a course), and there
# is no circular import because courses.py never imports assignments.
# This is also why the generated migrations will record a dependency on the
# courses migration - see the explanation in the Phase 2 notes.
from courses.models import Course


class Assignment(models.Model):
    """
    A piece of work published inside one course.

    It belongs to exactly one course, so the foreign key lives here. Deleting
    a course deletes its assignments (CASCADE), which is what "delete the
    course" should mean.
    """

    title = models.CharField(max_length=200)

    description = models.TextField(
        blank=True,
        help_text="What the student must do.",
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        # course.assignments gives every assignment of a course. Phase 4 uses
        # this name to filter what a student is allowed to see.
        related_name="assignments",
    )

    # DateTimeField (not DateField) because a deadline usually includes a
    # time of day, for example "2026-12-20 23:59". With USE_TZ = True the
    # value is timezone-aware, so comparisons with "now" are correct.
    deadline = models.DateTimeField(
        help_text="After this moment, submissions are rejected.",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Soonest deadline first: the most urgent work appears at the top.
        ordering = ["deadline"]

    def __str__(self):
        return f"{self.title} ({self.course.title})"


class Submission(models.Model):
    """
    One student's answer to one assignment.

    WHY THIS TABLE EXISTS
    ---------------------
    "Which student submitted which assignment?" is many-to-many, but each
    answer carries its own data (text, time, grade, feedback). Those extra
    columns are why the relationship needs its own table instead of a plain
    ManyToManyField.
    """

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

    # The answer itself. Required: a submission with no content is useless.
    # (An upload file could be added later, but the specification asks for
    # text content, so we keep the model simple.)
    content = models.TextField()

    submitted_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Set automatically when the row is created.",
    )

    # GRADE IS OPTIONAL: null=True means "no grade yet" and is different from
    # 0, which is a real grade. blank=True lets forms leave it empty.
    #
    # The two validators produce friendly error messages in the API layer,
    # but validators only run when Django validates a form/serializer. They
    # do NOT protect the database, so the CheckConstraint below is still
    # required - that is the difference between validation and a constraint.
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
            # RULE 1: one submission per student per assignment.
            #
            # The same reasoning as for Enrollment: this unique index is the
            # final authority. Phase 3 adds a serializer check so the user
            # gets a friendly 400 message, but this index is what makes the
            # rule impossible to break, including from the admin site or two
            # simultaneous requests.
            models.UniqueConstraint(
                fields=["assignment", "student"],
                name="unique_submission_per_student_assignment",
            ),

            # RULE 2: a grade must be between 0 and 100.
            #
            # CheckConstraint becomes a CHECK (...) clause inside the CREATE
            # TABLE statement, so SQLite and PostgreSQL refuse bad rows even
            # if a bug or a shell command sets grade = 150.
            #
            # WHY THE EXTRA "grade IS NULL" PART?
            # In SQL, a CHECK fails only when the condition is FALSE. For a
            # NULL grade the comparison would be "unknown", which passes.
            # Writing the null case explicitly documents that "no grade yet"
            # is a legal state, instead of relying on that subtlety.
            #
            # condition= is the modern keyword; the older check= argument is
            # deprecated in Django 5.1+ and removed in Django 6.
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
