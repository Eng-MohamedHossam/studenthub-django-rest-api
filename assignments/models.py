"""
Database models for the assignments app.

RESPONSIBILITY
--------------
This app owns two tables:

    Assignment  -> a task that belongs to one course and has a deadline
    Submission  -> one student's answer to one assignment, plus its grade

WHY DOES SUBMISSION EXIST?
--------------------------
"Which students submitted which assignments?" is a many-to-many relationship,
but each answer also carries data of its own: the text, the time it was sent,
the grade and the feedback. Those extra columns are why the relationship
needs its own table instead of a plain ManyToManyField.

Two database rules protect the data:
  * UniqueConstraint(assignment, student) - one submission per student per
    assignment. Enforced by the database itself, so it also holds for the
    admin site, the shell and simultaneous requests.
  * CheckConstraint(grade between 0 and 100) - a grade outside the range can
    never be stored, even by a bug in our own code.

IMPLEMENTED IN PHASE 2.
"""
