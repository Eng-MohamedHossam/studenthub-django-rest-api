"""
Serializers for the assignments app.

RESPONSIBILITY
--------------
Turn Assignment and Submission objects into JSON, and validate incoming data.

This file holds the rules that are about the SHAPE of a request:

    * grade and feedback are read-only, so no request can set them;
    * a submission cannot be sent after the deadline;
    * a student cannot submit twice for the same assignment;
    * a student's identity comes from the token, never from the body;
    * an assignment must belong to the instructor who creates it.

WHO IS ALLOWED TO CALL AN ENDPOINT is a different question and is answered by
the permission classes in Phase 4. Both layers are needed: permissions decide
"may this user act here?", serializers decide "is this data valid?".
"""

from django.utils import timezone
from rest_framework import serializers

from courses.models import Course, Enrollment

from .models import Assignment, Submission


class AssignmentSerializer(serializers.ModelSerializer):
    """
    Input/output serializer for assignments.

    The instructor chooses an existing course by its primary key. The
    instructor cannot be chosen at all: it is a property of the course, so
    assigning a course you own is the only way to publish an assignment.
    """

    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all())

    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Assignment
        fields = [
            "id",
            "title",
            "description",
            "course",
            "course_title",
            "deadline",
            "created_at",
        ]
        read_only_fields = ["created_at"]

    def validate(self, attrs):
        """
        Two rules:

          1. Only an instructor may create an assignment.
          2. The chosen course must belong to that instructor.

        Rule 2 is what stops instructor A from publishing homework inside
        instructor B's course. The check lives here as well as in the Phase 4
        object permission, so a missing permission cannot silently open a hole.
        """
        request = self.context["request"]
        user = request.user

        if self.instance is None:
            # ---- CREATE ----
            if not user.is_instructor:
                raise serializers.ValidationError(
                    {"detail": "Only instructors can create assignments."}
                )

            course = attrs["course"]
            if course.instructor_id != user.id:
                raise serializers.ValidationError(
                    {
                        "course": (
                            "You can only create assignments for courses "
                            "you teach."
                        )
                    }
                )
        else:
            # ---- UPDATE ----
            # Moving an existing assignment to another course would move every
            # submission inside it, and would let an instructor "adopt"
            # somebody else's work. It is simply not allowed.
            new_course = attrs.get("course")
            if new_course is not None and new_course.pk != self.instance.course_id:
                raise serializers.ValidationError(
                    {"course": "An assignment cannot be moved to another course."}
                )

        return attrs


class SubmissionSerializer(serializers.ModelSerializer):
    """
    Input/output serializer for submissions.

    Only "assignment" and "content" can be written. Everything else is
    produced by the server or by the grading endpoint.
    """

    assignment = serializers.PrimaryKeyRelatedField(
        queryset=Assignment.objects.all()
    )

    # Read-only, exactly like Enrollment.student: the author of a submission is
    # the person holding the token.
    student = serializers.PrimaryKeyRelatedField(read_only=True)

    student_username = serializers.CharField(
        source="student.username",
        read_only=True,
    )

    assignment_title = serializers.CharField(
        source="assignment.title",
        read_only=True,
    )

    # read_only=True is the first guard against self-grading: DRF removes
    # these fields from validated_data, so a value in the request body can
    # never reach the model through this serializer.
    grade = serializers.IntegerField(read_only=True)
    feedback = serializers.CharField(read_only=True)

    class Meta:
        model = Submission
        fields = [
            "id",
            "assignment",
            "assignment_title",
            "student",
            "student_username",
            "content",
            "submitted_at",
            "grade",
            "feedback",
        ]
        read_only_fields = ["submitted_at"]

    def validate(self, attrs):
        """
        The full set of submission rules, checked in an order that produces
        the most useful message:

          1. the body must not name a student;
          2. the body must not contain grade or feedback;
          3. the caller must be a student;
          4. an assignment cannot be moved after creation;
          5. the student must be enrolled in the assignment's course;
          6. one submission per student per assignment;
          7. the deadline must not have passed;
          8. a graded submission is frozen.

        NOTE ON EMPTY CONTENT: DRF's CharField trims surrounding whitespace by
        default, so "   " becomes "" and is rejected with "This field may not
        be blank." before this method runs. No custom check is needed.
        """
        request = self.context["request"]
        student = request.user

        # ---- Rule 1: identity comes from the token ----
        if "student" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "student": (
                        "Do not send 'student'. The submission always belongs "
                        "to the authenticated user."
                    )
                }
            )

        # ---- Rule 2: students cannot grade themselves ----
        # read_only already drops these fields, but silently dropping them
        # would make a hand-written PATCH look successful. We fail loudly.
        if "grade" in self.initial_data or "feedback" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "detail": (
                        "Students cannot set or change grade or feedback. "
                        "Only the course instructor can grade a submission."
                    )
                }
            )

        # ---- Rule 3: only students submit ----
        if not student.is_student:
            raise serializers.ValidationError(
                {"detail": "Only students can submit assignments."}
            )

        if self.instance is None:
            # ================= CREATE =================
            assignment = attrs["assignment"]

            # ---- Rule 5: enrollment ----
            enrolled = Enrollment.objects.filter(
                student=student,
                course=assignment.course,
            ).exists()
            if not enrolled:
                raise serializers.ValidationError(
                    {
                        "assignment": (
                            "You are not enrolled in the course this "
                            "assignment belongs to."
                        )
                    }
                )

            # ---- Rule 6: one submission only ----
            already_submitted = Submission.objects.filter(
                assignment=assignment,
                student=student,
            ).exists()
            if already_submitted:
                raise serializers.ValidationError(
                    {"assignment": "You have already submitted this assignment."}
                )
        else:
            # ================= UPDATE =================
            assignment = self.instance.assignment

            # ---- Rule 4: no moving ----
            new_assignment = attrs.get("assignment")
            if (
                new_assignment is not None
                and new_assignment.pk != self.instance.assignment_id
            ):
                raise serializers.ValidationError(
                    {"assignment": "A submission cannot be moved to another assignment."}
                )

            # ---- Rule 8: grading freezes the answer ----
            if self.instance.grade is not None:
                raise serializers.ValidationError(
                    {
                        "detail": (
                            "This submission has already been graded and can "
                            "no longer be edited."
                        )
                    }
                )

        # ---- Rule 7: deadline ----
        # This applies to creating AND editing. Otherwise a student could send
        # an empty answer before the deadline and rewrite it weeks later.
        if timezone.now() > assignment.deadline:
            raise serializers.ValidationError(
                {"detail": "The deadline for this assignment has passed."}
            )

        return attrs

    def create(self, validated_data):
        """Attach the submission to the logged-in student and save it."""
        student = self.context["request"].user
        return Submission.objects.create(student=student, **validated_data)


class GradeSubmissionSerializer(serializers.Serializer):
    """
    Input for POST /api/submissions/<id>/grade/.

    WHY A PLAIN Serializer AND NOT A ModelSerializer?
    Because this is not a "create a row" operation. It validates two values
    and the view copies them onto an existing submission. A ModelSerializer
    would invite extra writable fields (student, assignment, content) that
    must NOT be changed while grading.

    min_value / max_value give an instant 400 for 150 or -5. The CHECK
    constraint in the database is the second layer, for anything that never
    passes through this serializer at all.
    """

    grade = serializers.IntegerField(
        min_value=0,
        max_value=100,
        help_text="Final grade from 0 to 100.",
    )

    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Optional written feedback.",
    )
