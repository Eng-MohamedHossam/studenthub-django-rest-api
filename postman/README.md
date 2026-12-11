# StudentHub Postman Workflow

This folder contains the complete, reproducible API demonstration for the
StudentHub project:

| File | Purpose |
|---|---|
| `StudentHub.postman_collection.json` | 43 ordered requests across four folders |
| `StudentHub.postman_environment.json` | Local `baseUrl`, generated account variables, tokens and resource IDs |

Nothing in the Django project is modified by this folder. The collection uses
the endpoints, serializers, permissions and token authentication that already
exist in the codebase.

## API documentation

The same API is documented interactively at
`http://127.0.0.1:8000/api/docs/` (Swagger UI) and as a generated OpenAPI
document at `http://127.0.0.1:8000/api/schema/`. In Swagger, click
**Authorize** and enter `Token <token>` (the word `Token`, one space, then the
key). See the root [`README.md`](../README.md) for the full endpoint and
permission matrix.

---

## 1. Start the API

From the project root:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

The server listens on `http://127.0.0.1:8000/`. The environment file uses that
address in `baseUrl`. If you use a different port, change `baseUrl` in the
Postman environment.

You do **not** need to create users in the admin site first: request `00`
creates fresh student and instructor accounts through the public registration
endpoint.

---

## 2. Import into Postman

1. Open Postman.
2. Choose **Import** and select both files from this `postman` folder.
3. In the top-right environment selector, choose **StudentHub Local**.
4. Open the collection **StudentHub API - Complete Workflow**.

The environment contains the four demo passwords and empty variables for
tokens and IDs. Tokens are filled in automatically as the collection runs.

---

## 3. Correct run order

Run the collection from start to finish with the **Collection Runner**:

1. Select the collection.
2. Select the **StudentHub Local** environment.
3. Click **Run** (one iteration is enough).

The numbering is deliberate. If you run requests manually, follow the order
below.

### Request `00` must run first

`00 - Start a fresh run (missing token)` does four things:

- creates a timestamp suffix in `runId`;
- generates unique usernames and e-mails for all four demo accounts;
- clears tokens and resource IDs from a previous run;
- calls `GET /api/courses/` without a token.

That last call returns **401 Unauthorized on purpose**. It is the
missing-token demonstration. Do not "fix" it by adding a token.

If you run request `00` again in the middle of a workflow, it clears the
tokens and IDs and creates a new set of accounts. Only run it at the start of a
new full run.

### Folder order

| Folder | Requests | What it demonstrates |
|---|---|---|
| `00 - Setup & Authentication` | 00–09 | registration, login, token storage, invalid login, missing token |
| `01 - Course & Enrollment` | 10–14 | instructor creates a course, student browses and enrolls |
| `02 - Assignment, Submission & Grading` | 15–21 | assignment creation, submission, instructor view, grading, student verification |
| `03 - Negative & Permission Tests` | 22–42 | wrong roles, duplicates, late work, invalid grade, hidden resources |

---

## 4. Full request list and expected statuses

### 00 - Setup & Authentication

| # | Request | Method | Expected |
|---|---|---|---|
| 00 | Start a fresh run (missing token) | GET `/api/courses/` | **401** |
| 01 | Register student | POST `/api/auth/register/` | **201** |
| 02 | Login student | POST `/api/auth/login/` | **200** |
| 03 | Register instructor | POST `/api/auth/register/` | **201** |
| 04 | Login instructor | POST `/api/auth/login/` | **200** |
| 05 | Register outside student | POST `/api/auth/register/` | **201** |
| 06 | Login outside student | POST `/api/auth/login/` | **200** |
| 07 | Register outside instructor | POST `/api/auth/register/` | **201** |
| 08 | Login outside instructor | POST `/api/auth/login/` | **200** |
| 09 | Negative: invalid credentials | POST `/api/auth/login/` | **400** |

The "outside" accounts are not part of the normal workflow. They exist only to
prove that another student cannot read the main student's work, and another
instructor cannot edit or grade the main instructor's resources.

### 01 - Course & Enrollment

| # | Request | Method | Expected |
|---|---|---|---|
| 10 | Instructor creates a course | POST `/api/courses/` | **201** |
| 11 | Student views the course catalogue | GET `/api/courses/` | **200** |
| 12 | Student enrolls in the course | POST `/api/enrollments/` | **201** |
| 13 | Student views own enrollments | GET `/api/enrollments/` | **200** |
| 14 | Instructor views enrollments in own course | GET `/api/enrollments/` | **200** |

### 02 - Assignment, Submission & Grading

| # | Request | Method | Expected |
|---|---|---|---|
| 15 | Instructor creates an assignment | POST `/api/assignments/` | **201** |
| 16 | Student views assignments for the enrolled course | GET `/api/assignments/` | **200** |
| 17 | Student submits the assignment | POST `/api/submissions/` | **201** |
| 18 | Instructor views submissions in own course | GET `/api/submissions/` | **200** |
| 19 | Student views own submission | GET `/api/submissions/{{submissionId}}/` | **200** |
| 20 | Instructor grades the submission | POST `/api/submissions/{{submissionId}}/grade/` | **200** |
| 21 | Student verifies the updated result | GET `/api/submissions/{{submissionId}}/` | **200** |

Request `21` is the proof that grading worked: the student's own GET now shows
`grade: 90` and the instructor's feedback.

### 03 - Negative & Permission Tests

| # | Request | Method | Expected |
|---|---|---|---|
| 22 | Instructor creates a past-deadline assignment (fixture) | POST `/api/assignments/` | **201** |
| 23 | Wrong role: student creates a course | POST `/api/courses/` | **403** |
| 24 | Wrong role: instructor enrolls | POST `/api/enrollments/` | **403** |
| 25 | Wrong role: instructor submits | POST `/api/submissions/` | **403** |
| 26 | Wrong role: student grades | POST `/api/submissions/{{submissionId}}/grade/` | **403** |
| 27 | Duplicate enrollment | POST `/api/enrollments/` | **400** |
| 28 | Duplicate submission | POST `/api/submissions/` | **400** |
| 29 | Late submission | POST `/api/submissions/` | **400** |
| 30 | Invalid grade: 150 | POST `/api/submissions/{{submissionId}}/grade/` | **400** |
| 31 | Invalid grade: -5 | POST `/api/submissions/{{submissionId}}/grade/` | **400** |
| 32 | Unauthorized: outside student reads main submission | GET `/api/submissions/{{submissionId}}/` | **404** |
| 33 | Unauthorized: outside student reads main assignment | GET `/api/assignments/{{assignmentId}}/` | **404** |
| 34 | Unauthorized: outside instructor grades main submission | POST `/api/submissions/{{submissionId}}/grade/` | **404** |
| 35 | Unauthorized: outside instructor edits main course | PATCH `/api/courses/{{courseId}}/` | **403** |
| 36 | Unauthorized: outside instructor creates assignment in main course | POST `/api/assignments/` | **400** |
| 37 | Unauthorized: outside student submits to main assignment | POST `/api/submissions/` | **400** |
| 38 | Student cannot edit after grading | PATCH `/api/submissions/{{submissionId}}/` | **400** |
| 39 | Student cannot set a grade through submission endpoint | PATCH `/api/submissions/{{submissionId}}/` | **400** |
| 40 | Negative: missing token | GET `/api/submissions/` | **401** |
| 41 | Negative: invalid token | GET `/api/courses/` | **401** |
| 42 | Unauthorized: student deletes the course | DELETE `/api/courses/{{courseId}}/` | **403** |

Request `22` is setup, not a negative test. The API allows an instructor to
create an assignment with a past deadline; the rule being demonstrated is that
a **student's late submission** is rejected by request `29`.

---

## 5. Key request bodies

Every request body is already saved in the collection under **Body → raw**.
The important ones are:

**Register** (`01`, `03`, `05`, `07`)

```json
{
  "username": "{{studentUsername}}",
  "email": "{{studentEmail}}",
  "password": "{{studentPassword}}",
  "first_name": "Sara",
  "last_name": "Student",
  "role": "STUDENT"
}
```

**Login** (`02`, `04`, `06`, `08`)

```json
{
  "username": "{{studentUsername}}",
  "password": "{{studentPassword}}"
}
```

**Create course** (`10`)

```json
{
  "title": "Web Development {{runId}}",
  "description": "A course created by the Postman workflow."
}
```

The `instructor` field is deliberately absent. It is taken from the token.

**Enroll** (`12`)

```json
{
  "course": {{courseId}}
}
```

The `student` field is deliberately absent. It is taken from the token.

**Create assignment** (`15`)

```json
{
  "title": "Build a REST API {{runId}}",
  "description": "Submit a short API design document.",
  "course": {{courseId}},
  "deadline": "{{assignmentDeadline}}"
}
```

**Submit** (`17`)

```json
{
  "assignment": {{assignmentId}},
  "content": "This is my submission for the StudentHub workflow."
}
```

**Grade** (`20`)

```json
{
  "grade": 90,
  "feedback": "Good structure. Keep the error handling."
}
```

Note that numeric IDs are written as `{{courseId}}` **without quotes**, while
text values are written as `"{{studentUsername}}"` **with quotes**. Postman
substitutes the environment value before sending the JSON.

---

## 6. Environment variables and automatic scripts

Request `00` creates:

| Variable | Example |
|---|---|
| `runId` | `1765500000000` |
| `studentUsername` | `student_1765500000000` |
| `studentEmail` | `student_1765500000000@example.com` |
| `instructorUsername` | `instructor_1765500000000` |
| `otherStudentUsername` | `otherstudent_1765500000000` |
| `otherInstructorUsername` | `otherinstructor_1765500000000` |

The test scripts then save:

| Variable | Saved by |
|---|---|
| `studentUserId` | request `01` |
| `studentToken` | request `02` |
| `instructorUserId` | request `03` |
| `instructorToken` | request `04` |
| `otherStudentToken` | request `06` |
| `otherInstructorToken` | request `08` |
| `courseId` | request `10` |
| `enrollmentId` | request `12` |
| `assignmentId` | request `15` |
| `submissionId` | request `17` |
| `lateAssignmentId` | request `22` |

Every authenticated request sends:

```http
Authorization: Token {{studentToken}}
```

or `{{instructorToken}}`, `{{otherStudentToken}}`,
`{{otherInstructorToken}}` depending on the role being demonstrated.

The collection uses `pm.environment.set(...)` inside test scripts rather than
typing tokens or IDs by hand. That is what makes the workflow reproducible:
one run creates the users, resources, tokens and IDs automatically.

---

## 7. Expected result

A complete run should finish with:

- **43 requests executed, 0 failed**
- **92 assertions, 0 failed**
- 200/201 for the happy path
- 400/401/403/404 for the negative tests

The last verification run was executed with Newman against the real Django
development server:

```text
requests            43        0
test-scripts        43        0
prerequest-scripts   3        0
assertions          92        0
```

The database was restored afterwards, so the workflow does not leave demo
accounts or rows behind.

---

## 8. Re-running the collection

Run request `00` again at the start of each new full run. It creates a new
timestamp suffix, so:

- usernames and e-mails stay unique;
- duplicate-enrollment and duplicate-submission tests still refer to the new
  run's records;
- old rows from a previous run do not interfere.

The old users and rows remain in `db.sqlite3`. That is harmless because each
run uses a new timestamped identity. If you want a completely empty database,
delete `db.sqlite3`, run `manage.py migrate`, and create a new superuser; do
not do that during an exam unless you have planned for it.

---

## 9. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ECONNREFUSED 127.0.0.1:8000` | Django is not running | Start `runserver` |
| Request `00` returns something other than 401 | A token was added or the environment is wrong | Remove the Authorization header; select **StudentHub Local** |
| Later requests return 401 | Login did not run, or the environment changed | Run `00`–`08` in order, then retry |
| `Invalid pk` or missing `courseId` | A create request did not run | Run the collection from the start |
| Duplicate enrollment/submission unexpectedly fails in the happy path | Request `00` was not run, or an old run's IDs are still selected | Run `00` again and rerun the workflow |
| `DisallowedHost` | `baseUrl` uses a host not in `ALLOWED_HOSTS` | Use `127.0.0.1` or `localhost` |
| A negative request returns 200 | The main resource IDs are empty or the wrong account token is selected | Check the request's `Authorization` header and environment variables |

Remember that a red test in folder `03` is only correct if the request is
supposed to fail. The collection's test scripts already assert the expected
failure status.

---

## 10. Live demonstration script

A simple order to follow during the individual exam:

1. **Start the server** and show the collection/environment imported.
2. **Run folder `00`**: point out registration, password hashing (no password in
   responses), token storage, invalid login (400), and missing token (401).
3. **Run folder `01`**: show the instructor creating a course, the student
   browsing it, and the student enrolling with only `{"course": ...}` in the
   body. Emphasise that `student` and `instructor` come from the token.
4. **Run folder `02`**: show the assignment, the student submission, the
   instructor's submission list, grading with `POST .../grade/`, and the
   student's GET showing the updated grade.
5. **Run folder `03`**: explain the status codes:
   - **400** = invalid data or business rule (duplicate, late, invalid grade);
   - **401** = no valid token;
   - **403** = authenticated but wrong role or not the owner of a visible row;
   - **404** = the queryset hides a private row on purpose.

The two-key idea to repeat in the viva:

> The permission class answers "may this user call this action?", while
> `get_queryset()` answers "which rows can this user even see?". Together they
> produce the expected 401/403/404 split.

---

## 11. Optional: run from the command line

If Newman is available, the same collection can be run without opening
Postman:

```powershell
npx newman run postman/StudentHub.postman_collection.json `
  -e postman/StudentHub.postman_environment.json
```

On Windows PowerShell, if script execution is blocked, use `npx.cmd` instead
of `npx`. The server must still be running at `baseUrl`.

---

## 12. Security note

The environment file contains **local demo passwords only**. Tokens are saved
at runtime and are not committed as real values. Before sharing an exported
environment, clear the token variables and change the demo passwords. The
collection is a learning/demo tool, not a production secret store.
