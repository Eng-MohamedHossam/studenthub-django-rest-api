"""
Serializers for the courses app.

RESPONSIBILITY
--------------
Turn Course and Enrollment objects into JSON, and validate incoming JSON.

THE CENTRAL SECURITY IDEA OF THIS FILE
--------------------------------------
Some fields must never be taken from the request body:

    Course.instructor      -> comes from the logged-in user's token
    Enrollment.student     -> comes from the logged-in user's token

If a client could choose them, an instructor could create a course in
somebody else's name, and a student could enroll a classmate. Both fields are
therefore READ-ONLY, and the matching create() method fills them in from
self.context["request"].user.

DRF passes "context" to a serializer automatically when it is used inside a
viewset. In a test you can pass it by hand:

    CourseSerializer(data=..., context={"request": request})
"""

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Course, Enrollment

User = get_user_model()


class CourseSerializer(serializers.ModelSerializer):
    """
    Input/output serializer for courses.

    READ: returns the instructor's id and username so the subject can be
    understood without a second request.
    WRITE: accepts title and description only. The instructor is assigned from
    the token, which is why a course can never be "given" to another person.
    """

    # read_only=True means: include the field in responses, ignore it in
    # requests. Declaring it explicitly (instead of relying on the model)
    # documents that it is deliberately not writable.
    instructor = serializers.PrimaryKeyRelatedField(read_only=True)

    # "source" tells DRF where the value comes from. Here it walks the
    # relationship: Course -> instructor -> username. A nested value like
    # this is always read-only, because DRF cannot write through it.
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
        """
        Rules that apply to the request as a whole.

        We deliberately REJECT a request that contains "instructor" instead of
        silently ignoring it. Silence is confusing: a client would think the
        value was accepted and only notice much later that somebody else owns
        the course.
        """
        if "instructor" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "instructor": (
                        "Do not send 'instructor'. It is taken from your "
                        "authentication token."
                    )
                }
            )

        # Only on create: is the caller allowed to own a course at all?
        # Students are stopped here as well as by the view permission, so a
        # forgotten permission cannot turn into a data problem.
        if self.instance is None:
            request = self.context["request"]
            if not request.user.is_instructor:
                raise serializers.ValidationError(
                    {"detail": "Only instructors can create courses."}
                )

        return attrs

    def create(self, validated_data):
        """
        Create the course and make the logged-in user its instructor.

        "instructor" is not in validated_data (the field is read-only), so the
        only possible source is the token. This is the difference between
        trusting a client and trusting authentication.
        """
        owner = self.context["request"].user
        return Course.objects.create(instructor=owner, **validated_data)


class EnrollmentSerializer(serializers.ModelSerializer):
    """
    Input/output serializer for enrollments.

    The only writable field is "course". Everything else is either set by the
    server (student, enrolled_at) or derived from the course (course_title).
    """

    # Identity is always the caller. The field is read-only, so it can be
    # displayed but never supplied.
    student = serializers.PrimaryKeyRelatedField(read_only=True)

    student_username = serializers.CharField(
        source="student.username",
        read_only=True,
    )

    # The course MUST be supplied (it is the whole point of enrolling), but
    # it is restricted to courses that actually exist. DRF turns an unknown
    # primary key into a friendly 400: "Invalid pk ... object does not exist."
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
        """
        Enforce the enrollment rules that the database cannot express as a
        single column:

          1. the caller must be a student;
          2. the caller must not name a student in the body;
          3. the caller must not already be enrolled in this course.
        """
        request = self.context["request"]
        student = request.user

        # Rule 2: refuse an attempt to enroll somebody else. Ignoring the
        # field would also be safe, but an explicit error is easier to
        # demonstrate and impossible to misread.
        if "student" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "student": (
                        "Do not send 'student'. The enrollment always belongs "
                        "to the authenticated user."
                    )
                }
            )

        # Rule 1: instructors have no enrollments in this system.
        if not student.is_student:
            raise serializers.ValidationError(
                {"detail": "Only students can enroll in courses."}
            )

        # Rule 3 applies only when creating a new row; an existing enrollment
        # is not being duplicated by an update.
        if self.instance is None:
            course = attrs["course"]
            already_enrolled = Enrollment.objects.filter(
                student=student,
                course=course,
            ).exists()

            if already_enrolled:
                # This gives the friendly 400. The UniqueConstraint on
                # (student, course) is the second layer: it still blocks the
                # row if two requests pass this check at the same moment.
                raise serializers.ValidationError(
                    {"course": "You are already enrolled in this course."}
                )

        return attrs

    def create(self, validated_data):
        """Create the enrollment for the logged-in student."""
        student = self.context["request"].user
        return Enrollment.objects.create(student=student, **validated_data)
