"""Serializers for the courses app.

``Course.instructor`` and ``Enrollment.student`` are read-only and always come
from the authenticated request, so a client cannot act on another user's
behalf.
"""

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Course, Enrollment

User = get_user_model()


class CourseSerializer(serializers.ModelSerializer):
    """Input/output serializer for courses.

    Responses include the instructor's id and username; writes accept title
    and description only, and the instructor comes from the token.
    """

    # Read-only: displayed in responses, ignored in requests.
    instructor = serializers.PrimaryKeyRelatedField(read_only=True)

    instructor_username = serializers.CharField(
        source="instructor.username",
        read_only=True,
    )

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "description",
            "instructor",
            "instructor_username",
            "created_at",
        ]
        read_only_fields = ["created_at"]

    def validate(self, attrs):
        """Reject a supplied instructor and require the INSTRUCTOR role on create."""
        # Reject rather than ignore: silently dropping the field would mislead
        # a client into thinking it took effect.
        if "instructor" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "instructor": (
                        "Do not send 'instructor'. It is taken from your "
                        "authentication token."
                    )
                }
            )

        # Duplicate role check, so a missing view permission cannot become a
        # data problem.
        if self.instance is None:
            request = self.context["request"]
            if not request.user.is_instructor:
                raise serializers.ValidationError(
                    {"detail": "Only instructors can create courses."}
                )

        return attrs

    def create(self, validated_data):
        # The instructor is read-only, so the token owner is the only possible
        # source.
        owner = self.context["request"].user
        return Course.objects.create(instructor=owner, **validated_data)


class EnrollmentSerializer(serializers.ModelSerializer):
    """Input/output serializer for enrollments.

    The only writable field is ``course``; the student and timestamp are set
    by the server.
    """

    student = serializers.PrimaryKeyRelatedField(read_only=True)

    student_username = serializers.CharField(
        source="student.username",
        read_only=True,
    )

    # Restricting the queryset turns an unknown primary key into a 400.
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all())

    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "student",
            "student_username",
            "course",
            "course_title",
            "enrolled_at",
        ]
        read_only_fields = ["enrolled_at"]

    def validate(self, attrs):
        """Reject a supplied student and enforce one enrollment per course."""
        request = self.context["request"]
        student = request.user

        # Refuse an attempt to enroll somebody else.
        if "student" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "student": (
                        "Do not send 'student'. The enrollment always belongs "
                        "to the authenticated user."
                    )
                }
            )

        if not student.is_student:
            raise serializers.ValidationError(
                {"detail": "Only students can enroll in courses."}
            )

        # Applies only on create; an update is not a new enrollment.
        if self.instance is None:
            course = attrs["course"]
            already_enrolled = Enrollment.objects.filter(
                student=student,
                course=course,
            ).exists()

            if already_enrolled:
                # The database constraint still blocks a concurrent duplicate
                # that passes this check.
                raise serializers.ValidationError(
                    {"course": "You are already enrolled in this course."}
                )

        return attrs

    def create(self, validated_data):
        student = self.context["request"].user
        return Enrollment.objects.create(student=student, **validated_data)
