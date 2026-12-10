"""
Database models for the courses app.

RESPONSIBILITY
--------------
This app owns two tables:

    Course      -> a subject taught by one instructor
    Enrollment  -> the "join table" recording which students are registered
                   in which course
"""

from django.conf import settings
from django.db import models


class Course(models.Model):
    """
    One university course, taught by exactly one instructor.

    The relationship to User is "many courses to one instructor", so it is a
    ForeignKey stored on the Course side (the column is instructor_id).
    """

    title = models.CharField(
        max_length=200,
        help_text="Short name shown in lists, for example 'Web Development'.",
    )

    # TextField has no length limit, which suits a free-form description.
    # blank=True means the API/admin may leave it empty (the database stores
    # an empty string, not NULL). Without blank=True the field would be
    # required in forms and validators.
    description = models.TextField(
        blank=True,
        help_text="Longer description of the course content.",
    )

    # WHY settings.AUTH_USER_MODEL AND NOT "import User"?
    # The accounts app imports nothing from courses, and courses must not
    # import from accounts directly - that would create a circular import.
    # settings.AUTH_USER_MODEL is the string "accounts.User". Django resolves
    # it late, after all apps are loaded, which is exactly why custom user
    # models work at all.
    #
    # on_delete=PROTECT: if somebody tries to delete the instructor while
    # courses still point at them, Django raises ProtectedError instead of
    # silently deleting the courses (and every submission inside them).
    #
    # related_name="courses_taught": lets us write instructor.courses_taught
    # to get a list of that instructor's courses. Without it Django would
    # generate the confusing name course_set.
    #
    # limit_choices_to only affects dropdowns in forms/admin. It is a
    # convenience, NOT a security rule: the API must still verify the role in
    # the serializer (Phase 3), and the database cannot enforce it here.
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="courses_taught",
        limit_choices_to={"role": "INSTRUCTOR"},
    )

    # auto_now_add fills the value once, when the row is first created, and
    # makes the field non-editable afterwards. The timezone-aware timestamp is
    # stored in UTC and converted for display (USE_TZ = True).
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Newest courses are not necessarily the most useful default, but a
        # stable order keeps API list responses predictable.
        ordering = ["title"]

    def __str__(self):
        return self.title


class Enrollment(models.Model):
    """
    The link between one student and one course.

    WHY THIS TABLE EXISTS
    ---------------------
    "A student takes many courses" and "a course has many students" is a
    many-to-many relationship. A plain ManyToManyField cannot store WHEN the
    student enrolled, so the relationship becomes its own table: two foreign
    keys plus the timestamp. This also keeps the schema normalised - no
    student name or course title is copied into this table, only the ids.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
        limit_choices_to={"role": "STUDENT"},
    )

    # CASCADE here has a clear meaning: deleting a course removes its
    # enrollments. A dangling enrollment pointing at a deleted course would
    # be meaningless.
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )

    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Newest enrollment first.
        ordering = ["-enrolled_at"]

        constraints = [
            # THE DUPLICATE-ENROLLMENT RULE, ENFORCED BY THE DATABASE.
            #
            # A UniqueConstraint on (student, course) creates a unique index
            # in SQLite/PostgreSQL. Even if two requests arrive at the same
            # moment and both pass the serializer check, only one INSERT can
            # succeed; the second raises IntegrityError. Application code can
            # be bypassed (admin site, shell, a bug); a database index cannot.
            models.UniqueConstraint(
                fields=["student", "course"],
                name="unique_enrollment_per_student_course",
            ),
        ]

    def __str__(self):
        # "sara in Web Development" - readable in admin lists and logs.
        return f"{self.student.username} in {self.course.title}"
