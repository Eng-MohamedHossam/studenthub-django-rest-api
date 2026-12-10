"""
Database models for the courses app.

RESPONSIBILITY
--------------
This app owns two tables:

    Course      -> a subject taught by one instructor
    Enrollment  -> the "join table" recording which students are registered
                   in which course

WHY DOES ENROLLMENT EXIST?
--------------------------
A student takes many courses and a course has many students: a
many-to-many relationship. A plain many-to-many field cannot store extra
information such as the enrollment date, so the relationship becomes its own
table with two foreign keys plus "enrolled_at". This is also what makes the
schema "normalised": no student name or course title is duplicated.

A UniqueConstraint on (student, course) prevents the same student from being
enrolled twice in the same course.

IMPLEMENTED IN PHASE 2.
"""
