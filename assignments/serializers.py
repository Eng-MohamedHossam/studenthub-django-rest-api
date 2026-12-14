"""Serializers for the assignments app, including submission and grading rules."""

from django.utils import timezone
from rest_framework import serializers

from courses.models import Course, Enrollment

from .models import Assignment, Submission


class AssignmentSerializer(serializers.ModelSerializer):
    """Input/output serializer for assignments.

    The chosen course must belong to the calling instructor; the instructor
    is derived from the course, not supplied separately.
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
        """Require an instructor owner on create and forbid moving an assignment."""
        request = self.context["request"]
        user = request.user

        if self.instance is None:
            if not user.is_instructor:
                raise serializers.ValidationError(
                    {"detail": "Only instructors can create assignments."}
                )

            # Prevents publishing homework inside another instructor's course.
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
            # Moving an assignment would also move every submission inside it.
            new_course = attrs.get("course")
            if new_course is not None and new_course.pk != self.instance.course_id:
                raise serializers.ValidationError(
                    {"course": "An assignment cannot be moved to another course."}
                )

        return attrs


class SubmissionSerializer(serializers.ModelSerializer):
    """Input/output serializer for submissions.

    Only ``assignment`` and ``content`` are writable; identity comes from the
    token and grade/feedback are changed through the grading endpoint.
    """

    assignment = serializers.PrimaryKeyRelatedField(
        queryset=Assignment.objects.all()
    )

    student = serializers.PrimaryKeyRelatedField(read_only=True)

    student_username = serializers.CharField(
        source="student.username",
        read_only=True,
    )

    assignment_title = serializers.CharField(
        source="assignment.title",
        read_only=True,
    )

    # Read-only fields are dropped from validated_data, so a request body
    # cannot change them through this serializer.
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
        """Enforce identity, role, enrollment, uniqueness, deadline and grading rules."""
        request = self.context["request"]
        student = request.user

        # Identity always comes from the token.
        if "student" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "student": (
                        "Do not send 'student'. The submission always belongs "
                        "to the authenticated user."
                    )
                }
            )

        # Fail loudly instead of silently ignoring a self-grading attempt.
        if "grade" in self.initial_data or "feedback" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "detail": (
                        "Students cannot set or change grade or feedback. "
                        "Only the course instructor can grade a submission."
                    )
                }
            )

        if not student.is_student:
            raise serializers.ValidationError(
                {"detail": "Only students can submit assignments."}
            )

        if self.instance is None:
            assignment = attrs["assignment"]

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

            already_submitted = Submission.objects.filter(
                assignment=assignment,
                student=student,
            ).exists()
            if already_submitted:
                raise serializers.ValidationError(
                    {"assignment": "You have already submitted this assignment."}
                )
        else:
            assignment = self.instance.assignment

            new_assignment = attrs.get("assignment")
            if (
                new_assignment is not None
                and new_assignment.pk != self.instance.assignment_id
            ):
                raise serializers.ValidationError(
                    {"assignment": "A submission cannot be moved to another assignment."}
                )

            # A graded submission is final.
            if self.instance.grade is not None:
                raise serializers.ValidationError(
                    {
                        "detail": (
                            "This submission has already been graded and can "
                            "no longer be edited."
                        )
                    }
                )

        # Applies to creation and editing: an answer submitted before the
        # deadline cannot be rewritten afterwards.
        if timezone.now() > assignment.deadline:
            raise serializers.ValidationError(
                {"detail": "The deadline for this assignment has passed."}
            )

        return attrs

    def create(self, validated_data):
        student = self.context["request"].user
        return Submission.objects.create(student=student, **validated_data)


class GradeSubmissionSerializer(serializers.Serializer):
    """Input for the grading action.

    A plain Serializer because grading updates two fields on an existing row
    and must not expose student, assignment or content. ``min_value`` and
    ``max_value`` provide a 400; the database constraint is the second layer.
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
