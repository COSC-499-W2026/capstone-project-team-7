# Lost In Translation!

[Team Contract](docs/contract/499_team7_contract.pdf)

A web-based scavenger hunt for beginner language students at UBC Okanagan. Players listen to audio clues in the language they are learning, walk to rooms on campus, and prove they found the right one with GPS and a photo of the room number.

## Contents

- [Overview](#overview)
- [How the game works](#how-the-game-works)
- [User roles](#user-roles)
- [Tech stack](#tech-stack)
- [System architecture](#system-architecture)
- [Run with Docker](#run-with-docker)
- [Run without Docker (development)](#run-without-docker-development)
- [Deployment notes](#deployment-notes)
- [Testing](#testing)
- [Project structure](#project-structure)
- [More documentation](#more-documentation)
- [Design assets](#design-assets)
- [Team](#team)

## Overview

Lost In Translation! aims to make language practice more interactive and contextual by moving listening and vocabulary exercises beyond screen-based quizzes. Students practice recognizing numbers and simple location descriptions in a real place, under mild time pressure.

The game is designed for six languages: Chinese, French, German, Japanese, Korean and Spanish. Teachers choose the language of their class. The demo data that ships with the project is **French only**.

Main features:

- Student, teacher and admin accounts, with classes joined by a code
- Language and difficulty selection (Basic, Advanced, Expert)
- Audio clues, GPS location checks, and room-number recognition from a photo
- Points, badges, profile icons bought with points, and class leaderboards
- Teacher dashboards: classes, rosters, assigned hunts with due dates, and class reports
- Teachers can add their own locations and audio clips
- Guest play without an account, with a fastest-runs board
- Save a game and resume it later, skip a location, and a stopwatch during the game
- Student progress details: finished games, fastest and slowest games, and the locations that took the most listens

## How the game works

A student starts a game by choosing a language and a difficulty level.

| Level | What the clue says | Points for a correct photo (1st / 2nd / 3rd or later attempt) |
|---|---|---|
| Basic | Only the room number, spoken | 10 / 6 / 3 |
| Advanced | Directions followed by the room number | 20 / 12 / 6 |
| Expert | A description or small puzzle, with no number | 30 / 18 / 9 |

1. The game picks **5 random locations** from the pool of ready locations. A location is ready when it has a clue in the chosen language, a GPS target, and an audio clip for the chosen level.
2. The student listens to the clue (as many times as needed) and walks to the room. The app counts how often each clue is played.
3. When the student submits an answer, the **GPS check** makes sure the phone is within the arrival radius of the room (50 metres in the demo data).
4. The student takes a **photo of the room number**. PaddleOCR reads the building and room (for example `COM 316`) and compares it with the target. A correct match awards points; an unreadable or wrong photo awards none and can be retried.
5. After five minutes on one clue, a hint says whether the student is close or too far.
6. A student can **skip** a location (it is swapped for another ready one), **save** the game to resume later, or **quit** it (quitting resets that game's points to zero).
7. After the fifth correct answer the game finishes and shows the total points and time.

Points feed badges (a first-hunt badge, one per difficulty, and a master badge per language, plus a badge for playing every level in every language), the class leaderboard, and the store where profile icons are bought.

A hunt can be **assigned by a teacher** to a class with an optional due date, and for Basic hunts limited to one building that has at least five ready locations. The demo data has seven rooms in The Commons for this.

## User roles

- **Students** play games, join classes with a code, and see their progress, badges, leaderboard rank and store.
- **Teachers** create classes, manage rosters, assign hunts, add locations and audio, and see class reports. A teacher's email must be approved by an admin before the teacher can sign up.
- **Administrators** create other admins, approve teacher emails, edit accounts, reassign classes, and archive or un-archive students, teachers and classes instead of deleting them, so teachers keep past progress.
- **Guests** play a game without an account. They cannot earn badges or join classes.

A typical demo path: log in as the admin, approve a teacher email, sign up as that teacher, create a class, sign up as a student and join with the class code, then assign and play a hunt.

## Tech stack

| Area | Technology |
|---|---|
| Frontend | React, TypeScript, Vite (`src/frontend`) |
| Backend | Python, FastAPI (`src/backend`) |
| Database | PostgreSQL 17, versioned SQL migrations (`src/backend/migrations`) |
| Authentication | Backend-managed: bcrypt password hashes and cookie sessions stored in PostgreSQL |
| Room-number recognition | PaddleOCR, running inside the backend |
| Containers | Docker and Docker Compose |
| Frontend tests | Vitest, React Testing Library |
| Backend tests | Pytest |
| CI | GitHub Actions (`.github/workflows/ci.yml`) |

## System architecture

[View the system architecture diagram](docs/design/system_architecture.png).

The diagram shows the architecture for **Lost In Translation**, hosted on UBC servers. Students, teachers, and administrators access the application through a web browser on mobile or desktop devices over HTTPS.

- **Frontend (React + TypeScript):** Provides authentication screens, the game interface with maps, audio, and camera access, teacher and administrator dashboards, profiles, rewards, leaderboard, and progress views.
- **Backend (Python + FastAPI):** Provides a REST API and handles authentication, game sessions, GPS validation, room-number recognition, audio, class and account management, points, badges, rewards, debrief, and progress. Authentication uses session cookies, with sessions and bcrypt password hashes stored in PostgreSQL and role checks on protected routes. Room numbers are read with PaddleOCR, which runs inside the backend.
- **Data layer:** Uses PostgreSQL for users, classes, game sessions, progress, locations, clues, and rewards. Clue audio is stored as files alongside the backend.
- **External services:** Gmail SMTP sends password reset emails.

The frontend sends game actions and user input to the backend, which reads and saves data and returns results to the interface. The diagram shows the intended system, so some parts are still being built. See [database setup and design](docs/design/database.md) for migrations and integration tests.

### Level 0 DFD

The Level 0 DFD provides a high-level overview of the system. It shows the system as a single process and focuses on the main external entities that interact with it and the data exchanged between them.

[View the Level 0 DFD](./docs/design/DFDs/dfd-level0.png)

### Level 1 DFD

The Level 1 DFD breaks the main system process into its major functional areas, and shows the data they exchange with users, external systems, data stores, and each other.

[View the Level 1 DFD](./docs/design/DFDs/main-dfd-level1.png)

### Level 2 DFDs

The larger Level 1 processes are broken down further in their own diagrams:

- **1.0 Authenticate User**: Accounts, login, sessions, and password resets. [Authentication DFD](./docs/design/DFDs/auth-dfd.png)
- **2.0 Play Game**: Starting a game, clues and audio, GPS and photo checks, and points. [Game DFD](./docs/design/DFDs/game-dfd.png)
- **5.0 Class Management**: Classes, rosters, joining by code, and assigned hunts. [Class DFD](./docs/design/DFDs/class-dfd.png)
- **6.0 Manage Level Content**: Adding locations and audio. [Levels DFD](./docs/design/DFDs/levels-dfd.png)
- **7.0 User Management**: Approving teacher emails and managing accounts and classes. [User DFD](./docs/design/DFDs/user-dfd.png)

## Design Assets

The badges, profile icons and mockups are original art made with Claude (an AI assistant by Anthropic), based on our team's ideas and feedback. No icon libraries, clip art or outside images were used, and all fonts are from Google Fonts under the SIL Open Font License. See [design assets](docs/design/design-assets.md) for where each asset came from and its license.

## Run with Docker

Install Docker Desktop and start it. Then, from the repository root:

| | Mac / Linux | Windows (Command Prompt) | Windows (PowerShell) |
|---|---|---|---|
| Copy the settings | `cp .env.example .env` | `copy .env.example .env` | `Copy-Item .env.example .env` |

```sh
docker compose up --build
```

Open http://localhost:5173 when the logs show the backend is running. The first start takes several minutes
because the image installs the OCR packages. Later starts are quick.

On every start the backend (`src/backend/startup.py`) runs the database migrations, adds the 11 demo locations with
their GPS targets, creates the admin account, and makes any missing clue clips. Nothing is duplicated on a restart.

- **Admin login:** `admin@demo.lit` with `adminDemo2026`. These come from `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`;
  change them for any shared use, or leave one blank to skip creating the admin. The admin can approve teacher emails
  from the admin dashboard, and an approved teacher can then sign up.
- **Internet on the first start:** Basic clips are in the repository. Advanced and Expert clips are made on the first start
  with `edge-tts`, an online speech service, and are saved in `src/backend/audio` so they are not made again. Without internet
  the app still starts, a warning appears in the backend logs, and only Basic works. Restart with internet to make the rest.
  The first photo check also downloads the OCR models, so it needs internet once.
- **Playing away from campus:** the GPS check compares your location with the room. In Chrome, open DevTools, More tools,
  Sensors, and set a custom location to `49.94072817380431, -119.39550274685362`, which is The Commons (all COM rooms).
  See "GPS validation for game answers" below.
- **Stop:** `docker compose down`. To start again from an empty database, run `docker compose down -v` first.

## Run the Backend and PostgreSQL Locally

Install Python 3.13 and Docker Desktop, and start Docker Desktop. From the repository root:

```sh
cp .env.example .env
docker compose up -d --wait db
python3 -m venv .venv
source .venv/bin/activate
pip install -r src/backend/requirements.txt
uvicorn main:app --app-dir src/backend --reload
```

Visit `http://localhost:8000/docs` for the API docs. `GET /api/health/db` checks the database connection.
This setup starts PostgreSQL and connects the backend. Application tables and migrations are added separately.

This is the fastest way to run everything: the database, the backend and the frontend, with no other setup.

**1. Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/)** (Mac or Windows).

**2. Get the code and copy the settings file.** From the repository root:

| | Command |
|---|---|
| Mac / Linux | `cp .env.example .env` |
| Windows, Command Prompt | `copy .env.example .env` |
| Windows, PowerShell | `Copy-Item .env.example .env` |

**3. Start it:**

```sh
docker compose up --build
```

**4. Open http://localhost:5173** once the backend log shows it is running. The API docs are at http://localhost:8000/docs.

The first start takes several minutes because the backend image installs the OCR packages. Later starts are quick.
CI starts a disposable PostgreSQL database for the backend job and tests a real connection through
the health route. Locally, that integration test runs when `DATABASE_URL` is configured; otherwise
it is skipped. The other health-route tests simulate missing configuration and connection failures.
No tests require application tables.

The next PR, **Adding the database schema**, is outlined in
[the schema plan](docs/design/database-schema-plan.md). Keep each PR below 500 total added and
deleted lines, measured against its target branch, including documentation and tests.
Our Data Flow Diagrams (DFDs) document how data moves through the system and how the different components interact with each other.


## User Roles

### Teacher signup API

`POST /api/auth/teacher/signup` accepts `email`, `username`, `password`, `first_name`, and `last_name`.
Passwords require 8+ characters and at most 72 UTF-8 bytes; names/usernames cannot be blank.
Allowlist the lowercase email in `authorized_teacher_emails` first; success returns 201 with `id` and `role: "teacher"`, saving both records atomically.
Errors: 403 `"Error, unauthorized account"`, 409 duplicate identity, 422 invalid input, 503 database failure.
Signup does not verify email ownership, issue a session, or grant class access.

To test locally, start PostgreSQL, install backend dependencies, and export `TEST_DATABASE_URL` with your credentials/port (5433 for the local override).
Run `python -m pytest tests/backend/test_teacher_signup.py -v`.
Integration tests create/migrate/drop a temporary schema (requires schema creation permission); they skip without the URL.
For manual testing, run `python src/backend/migrate.py`, allowlist an email, and submit signup at `http://localhost:8000/docs`.

### Admin class enrollment API

On the admin dashboard, enter a class name, language, and the email of a registered, approved teacher to create a class for them.
After creation, the new class appears in **All classes** and the **Reassign a class** dropdown without a page reload.
`POST /api/admin/classes` accepts `{"name": "French 101", "language_code": "fr", "teacher_email": "teacher@example.com"}`
and returns 201 with `id`, `name`, `language_code`, and the generated `class_code`. The class appears on the assigned teacher's dashboard.
Errors include 400 for an unavailable teacher, 401 without a session, 403 for non-admins, 422 for invalid input or an unknown language, and 503 if the database is unavailable.

A logged-in administrator can enroll a registered student in any class with `POST /api/admin/classes/{uuid}/students` and `{"student_number": "..."}`.
Success returns 201 with `class_id`, `student_id`, and `student_number`. Errors: 401 no session, 403 non-admins, 404 `"Class not found"`, 404 `"Student not found"`,
409 `"Student already enrolled"`, 422 blank or over-long student number or invalid UUID, 503 database failure.
A logged-in administrator can enroll a registered student in any class with `POST /api/admin/classes/{uuid}/students` and `{"username": "..."}`.
The username is matched ignoring case. Success returns 201 with `class_id`, `student_id`, and `username`. Errors: 401 no session, 403 non-admins, 404 `"Class not found"`,
404 `"Student not found"` (no student has that username), 409 `"Student already enrolled"`, 422 blank or over-long username, unknown fields or invalid UUID, 503 database failure.
Run `python -m pytest tests/backend/test_admin_enrollment.py -v`; the integration test runs when `DATABASE_URL` is set.

### Teacher approvals API

An administrator can approve teacher signup with `POST /api/admin/approved-teachers`
and JSON `{"email": "teacher@example.com"}`, using the existing `session` cookie.
Emails are trimmed and lowercased. Success returns 201 with `email` and `approved: true`.
Missing, invalid, or expired sessions return 401; non-admins get 403; duplicate approvals
get 409; invalid input gets 422; database failures get 503. Approval enables teacher signup.
`GET /api/admin/approved-teachers` returns the approved email addresses in alphabetical order as
`[{"email": "teacher@example.com"}]`. `DELETE /api/admin/approved-teachers?email=teacher%40example.com`
returns 204 on removal or 404 if the email is already absent. Removing an approval prevents future signup with that email
and removes its eligibility for class reassignment. Existing teacher accounts and classes are preserved.
No schema migration is required. Integration tests use `TEST_DATABASE_URL` and temporary schemas:
`python -m pytest tests/backend/test_teacher_approval.py -v`.

### Admin dashboard

In **All classes**, choose an active or archived class, then select **View report** to see student progress and the hardest levels or download the CSV. **Back** returns to the same selected class.

Signed-in admins see forms to approve teacher signup emails and reassign a class using its UUID and an approved teacher's email.
Approval permits signup; the teacher must register before receiving a class. Reassignment preserves enrollments and progress.
The approved teacher email list on the dashboard lets admins select an address and remove its approval.
Requests show success/errors, preserve input on failure for retry, and disable actions while saving. Expired sessions return to login.
Admins can also select another admin account and confirm its permanent deletion.
Tests: `cd src/frontend && npm test && npm run build`.

### Editing student and teacher accounts

In the admin dashboard, choose an account under **Edit student or teacher accounts** to correct its first name, last name, or username. The editor includes accounts with no class and archived accounts. Saving keeps the account ID, sign-in email, and class memberships.

`GET /api/admin/accounts` lists editable accounts with their ID, role, names, and username. `PATCH /api/admin/accounts/{account_id}` accepts any of `first_name`, `last_name`, and `username` and returns the updated account. Send at least one field. A username already in use, including a different capitalization, returns 409. Both routes require an admin session. The edit route returns 404 for unknown IDs and admin accounts.

### Admin accounts API

A logged-in administrator can add another admin with `POST /api/admin/admins`, sending `email`, `username`, `password`, `first_name`, and `last_name`.
Fields follow the teacher signup rules. Success returns 201 with `id`, `email`, `username`, and `role: "admin"`; the new admin can log in right away.
Missing, invalid, or expired sessions return 401; non-admins get 403; a taken email or username gets 409; invalid input gets 422; database failures get 503.
Run `python -m pytest tests/backend/test_admin_creation.py -v`; the login integration test runs when `DATABASE_URL` is set.

`GET /api/admin/admins` lists other admin accounts by ID, username and email. `DELETE /api/admin/admins/{admin_id}` deletes an admin and their sessions and returns 204. Deleting your own account or the last admin returns 409. An unknown ID or an ID belonging to another role returns 404. Both endpoints require an admin session.
Run `python -m pytest tests/backend/test_admin_deletion.py -v` with `TEST_DATABASE_URL` set.

### Password reset email API

`POST /api/auth/forgot-password` accepts `{"email":"student@example.com"}` without login.
Registered, unknown, and cooldown requests return the same generic 200 message; invalid input gets 422 and database failures get 503.
Only token hashes are stored. Links expire after 30 minutes; each account is limited atomically to one email per minute and five per rolling hour, even after a token is consumed.
Run `python src/backend/migrate.py`. Set `SMTP_USERNAME`, `SMTP_APP_PASSWORD`, and `FRONTEND_URL` in your ignored `.env`.
Enable Gmail 2-Step Verification and generate an App Password. Use your deployed HTTPS frontend URL in production.
Delivery runs after the response; SMTP/configuration failures log a generic warning. Frontend forms are separate.
`POST /api/auth/reset-password` accepts `{"token":"<emailed token>","new_password":"<new password>"}` without login.
Passwords follow signup rules: at least 8 characters, not all whitespace, and at most 72 UTF-8 bytes.
Success returns 200, consumes the token, clears the session cookie, and revokes all sessions for that account; log in again.
Invalid, expired, replaced, or already-used links return the same 422 error. Database failures return 503 without partial changes.

### Current user API

`GET /api/auth/me` reads the `session` cookie and returns 200 with `email`, `first_name`, `role`, and `redirect_to`; it does not return the password hash.
A missing, expired, or logged-out session returns 401 `"Unauthorized"`; 503 if the database is down.
Protected routes reuse the same check with `Depends(current_user)` from `auth.py`.
Routes for one role use `require_student`, `require_teacher` or `require_admin` from `auth.py`, which return 403 `"Student access required"`, `"Teacher access required"` or `"Admin access required"` for other roles.
An account whose role has no dashboard gets 403 `"This account cannot sign in"` from login and `/me`, and login creates no session.
An archived account gets the normal 401 `"Invalid credentials"` for a wrong password. With the right password it gets 403
`"This account has been archived. Contact your teacher or an admin to reactivate it."` and no session; only the real owner sees this, so it doesn't reveal which emails have accounts.

### Login limit

`POST /api/auth/login` allows 5 failed logins per email in 15 minutes. After that it returns 429 `"Too many failed logins. Please try again in 15 minutes."` with a `Retry-After` header in seconds, even for the right password, and creates no session. Wrong passwords and unknown emails both count, so the limit doesn't show which emails have accounts. Emails are compared trimmed and case-insensitively. A successful login clears the count, and a failure older than 15 minutes stops counting.
Failures are kept in the `login_failures` table (migration 027) under a hash of the email, so mistyped passwords are never stored. Run `python migrate.py` after pulling.
Run `python -m pytest tests/backend/test_login_limit.py -v` with `TEST_DATABASE_URL` set.

### Change password API

`POST /api/auth/change-password` accepts `current_password` and `new_password` with a valid `session` cookie.
All account roles can change their own password. New passwords follow the signup policy: 8+ characters,
not all whitespace, and at most 72 UTF-8 bytes. Success returns 200 with `"Password changed. Please log in again."`,
clears the cookie, and revokes every session for the user in the same transaction as the password update.
Errors: 401 missing/invalid/expired session, 403 incorrect current password, 422 invalid input, 503 database failure.
Teacher class access and teacher signup approvals reuse `auth.current_user` for
session validation. Class routes enforce `require_teacher`; approval uses
`require_admin`. Invalid sessions return 401 `"Unauthorized"`; non-admin
approval requests return 403 `"Admin access required"`. Authentication runs before body
validation, so unauthenticated approval requests return 401 even with invalid input.

### Teacher class access API

Teachers land on a basic dashboard matching the student demo. They can select an
assigned class, view its language and join code, retry loading failures, and log out.
Expired sessions return to login. The New class form accepts a name and one of the six
supported languages. A successful creation selects the new class and shows its join
code; failures keep the entered details for retry. Selecting a class shows its roster.
Teachers can add registered students by username or confirm removal of their
enrollment; student accounts are kept. Removed students are listed under "Removed students" with
the date they were removed, and can be added back. A reload button appears only when loading the roster fails.
The Clue audio section lists the class's locations with whether each has audio, and uploads an MP3 for the chosen
location. A location that already has audio shows "Replace audio", because clips for shared locations are shared by every class using them. Clips for a location a teacher added are only for that class.
Language labels use the shared `languageName` helper to format language codes from the class API.

Dashboard screenshots (sample data): [assigned classes](docs/screenshots/teacher-dashboard.png)
and [no assigned classes](docs/screenshots/teacher-dashboard-empty.png).
Class creation screenshots (sample data): [New class form](docs/screenshots/create-class-form.png)
and [new class selected](docs/screenshots/create-class-success.png).
Roster screenshots (sample data): [enrolled students](docs/screenshots/manage-roster.png)
and [empty class](docs/screenshots/manage-roster-empty.png).

After login, `GET /api/teacher/classes` lists assigned classes; `GET /api/teacher/classes/{uuid}` returns one assigned class.
`POST /api/teacher/classes` with `name` and `language_code` creates a class owned by the teacher and returns 201; a blank name or unknown language returns 422.
All use the existing `session` cookie: 401 for missing/invalid/expired sessions, 403 for non-teachers, 404 for unassigned/missing classes, and 503 for database failures.
Responses include `id`, `name`, `language_code`, and `class_code`, and the list also includes `archived_at` (null unless the class is archived); no assigned classes returns `[]`. Use HTTPS for the Secure login cookie.
Run `python -m pytest tests/backend/test_teacher_access.py -v` with `TEST_DATABASE_URL` set; integration tests use temporary schemas and real login.

### Archiving accounts and classes

Admins archive students, teachers and classes instead of deleting them, so teachers keep students' progress for their records.
Archiving only sets `archived_at` (and `archived_by` for accounts: the admin who did it). Nothing else is changed or deleted, so
un-archiving puts everything back exactly as it was. All games, badges, enrollments and reports stay. Migration
`025_archive_users_and_classes.sql` adds these columns; null means active. The shared logic is in `src/backend/utils/archiving.py`.

All routes below need an admin `session` cookie: 401 without a session, 403 for non-admins, 422 for an invalid UUID, 503 for database failures.

**Students:** `POST /api/admin/students/{uuid}/archive` archives a student and logs them out (their sessions are deleted);
`POST /api/admin/students/{uuid}/unarchive` clears `archived_at` and `archived_by` so they can log in again. Both return 204.
Errors: 404 `"Student not found"` (unknown id or not a student account), 409 `"Student is already archived"` / `"Student is not archived"`.
Archived students don't appear on class leaderboards, but still appear in teacher reports.

**Teachers:** `POST /api/admin/teachers/{uuid}/archive` and `.../unarchive` work the same way and return 204.
A teacher can't be archived while any of their classes is active: 409 `"Reassign or archive this teacher's classes first"`
(reassign with `PATCH /api/admin/classes/{uuid}/teacher`). Other errors: 404 `"Teacher not found"`, 409 `"Teacher is already archived"` / `"Teacher is not archived"`.

**Classes:** `POST /api/admin/classes/{uuid}/archive` and `.../unarchive` return 200 with `id` and `archived_at`.
An archived class's code can't be used to join it, and teachers can't assign it new hunts. Errors: 404 `"Class not found"`,
409 `"Class is already archived"` / `"Class is not archived"`, and 409 `"Un-archive or reassign the teacher first"` when un-archiving a class whose teacher is archived.
Archived classes still appear in the teacher's class list (with `archived_at` set), so teachers can open their reports, but their hunts no longer show in students' assigned hunts.

**Roster of every class:** `GET /api/admin/classes` lists every class, active ones first, then by name. Each has `id`, `name`, `language_code`,
`class_code`, `archived_at`, a `teacher` (`id`, `first_name`, `last_name`, `email`, `archived_at`, `archived_by`) and its `students`
(`id`, `first_name`, `last_name`, `username`, enrollment `status`, `archived_at`, `archived_by`). Passwords are never returned.

**Reassigning a class:** `PATCH /api/admin/classes/{uuid}/teacher` with `{"teacher_email": "..."}` moves a class to an approved teacher and returns `id` and `teacher_id`.
Errors: 400 `"Invalid teacher"` (not an approved teacher), 404 `"Class not found"`, 409 `"That teacher is archived"`.

Run `python -m pytest tests/backend/test_admin_classes.py tests/backend/test_student_deletion.py tests/backend/test_teacher_deletion.py -v` with `TEST_DATABASE_URL` set.
### Class enrollment API

`POST /api/teacher/classes/{uuid}/students` with `{"username": "..."}` enrolls a registered student and returns 201 with `class_id`, `student_id`, and `username`.
The username is matched ignoring case, and only student accounts are found.
Only teachers can enroll, and only into classes they own. Errors: 401 no session, 403 students and admins, 404 `"Class not found"` (missing or another teacher's class),
404 `"Student not found"` (no student has that username), 409 `"Student already enrolled"`, 422 blank or over-long username or unknown fields, 503 database failure.
`DELETE /api/teacher/classes/{uuid}/students/{student_id}` removes the student from the class and returns 204. The account and the enrollment row are kept:
the row is marked `unenrolled` with `unenrolled_at`, so teachers keep the student's class history. Removed students stay on the roster as removed, and drop off
the class leaderboard and the student's own classes and hunts. Adding them back (teacher, admin, or join code) re-activates the same row and keeps the original `enrolled_at`.
Same auth rules. Errors: 404 `"Class not found"`, 404 `"Student not enrolled"` (never enrolled or already removed), 422 invalid UUID, 503 database failure.
Run `python -m pytest tests/backend/test_class_enrollment.py -v` with `TEST_DATABASE_URL` set.

### Class roster API

`GET /api/teacher/classes/{uuid}/students` lists the class's students, including removed ones, ordered by lastname. Each has `student_id`, `username`, `first_name`, `last_name`,
`status` (`enrolled` or `unenrolled`), and `unenrolled_at` (null while enrolled).
A class with no students returns `[]`. Same auth rules. Errors: 404 `"Class not found"` (missing or another teacher's class), 422 invalid UUID, 503 database failure.
Run `python -m pytest tests/backend/test_class_roster.py -v` with `TEST_DATABASE_URL` set.

### Admin class report API

Admins can read reports for any class, including archived classes, using their session cookie.

- `GET /api/admin/classes/{class_id}/report` returns the same `students` and `hardest_levels` data as the teacher report.
- `GET /api/admin/classes/{class_id}/report.csv` downloads the same data as a CSV named after the class and dated in UBCO's time zone.

Missing or invalid sessions return 401, non-admins get 403, unknown classes get 404, invalid class UUIDs get 422, and database failures get 503.
Run `python -m pytest tests/backend/test_admin_class_report.py -v` with `TEST_DATABASE_URL` set.

### Student class join API

After login, a student can `POST /api/student/classes/join` with `{"class_code": "ABC123DEF456"}` to enrol themselves; the code is trimmed and uppercased.
Success returns 201 with the class `id`, `name`, and `language_code`. An unknown code, or the code of an archived class, returns 404 `"Class not found"`, joining twice returns 409 `"Already enrolled"`, and a blank or over-long code returns 422.
Missing/invalid/expired sessions return 401, non-students get 403, and database failures return 503.
Run `python -m pytest tests/backend/test_student_enrollment.py -v` with `TEST_DATABASE_URL` set.
The student dashboard has a "Join a class" box that sends this request and shows the class name, or a message for each error.
Above it, "My classes" lists the student's classes (name and language) from `GET /api/student/profile`, and refreshes after each join.

### Student class leaderboard screen

Open **Leaderboard** from the student dashboard and choose an enrolled class to view ranks, profile icons, usernames, and points.
Failed requests offer Retry and preserve the last successful table with its class caption. Expired sessions return to login.
Students without classes see a prompt to join one; students without an equipped icon show the default profile icon.
Requires `GET /api/student/classes/{class_id}/leaderboard` from PR1 (#216); totals count completed games in the class language.
Tests: `cd src/frontend && npm test && npm run build`.
### Student class leaderboard API

`GET /api/student/classes/{class_id}/leaderboard` requires a logged-in student enrolled in that class.
Returns an array of `{rank, username, total_points, profile_icon}`; unequipped icons are `null`.
Totals include all completed games in the class's language, including games before enrollment.
Games have no class link: classes sharing a language use the same game totals for their members.
Unfinished games are excluded; students without qualifying games have zero points. Archived students aren't listed.
Equal scores share ranks (1, 1, 3), ordered by username within ties.
Errors: 401 unauthenticated, 403 wrong role/not enrolled, 404 class missing, 422 invalid UUID, 503 database unavailable.
Tests: `python -m pytest tests/backend/test_student_leaderboard.py -q` (set `TEST_DATABASE_URL` for SQL coverage).

### Fastest guest runs

Teachers and admins can open **Fastest guest runs** from their dashboards and choose a language and difficulty. `GET /api/guest-runs?language_code=fr&difficulty=basic` returns up to ten completed guest runs for that group, fastest first, with rank and elapsed milliseconds. Equal completion times share a rank.

### My progress API

`GET /api/student/debrief` returns `completed_hunts` and up to three `difficulties` for the signed-in student. Only finished, non-quit games count. A location is included when a completed hunt recorded more than one clue listen or more than one photo attempt; results are grouped by location, language and difficulty and ranked by extra attempts, then listens. Each result includes building, room number, language, difficulty, hunt count, total listens, total attempts and extra attempts. With no completed hunts, the count is zero and the list is empty. The endpoint returns 401 for an expired session, 403 for non-students and 503 when the database is unavailable. Vocabulary suggestions and the student-facing debrief are planned separately.

`GET /api/student/progress/details` returns the logged-in student's own progress for the "My progress" page, as plain numbers and names (the frontend writes the sentences).
Only finished games count; unfinished and quit games are left out.
Returns `total_points`, `games_finished`, and `games`: every finished game, newest first, with `finished_at`, `language_code`, `difficulty`, `points`, and `time_seconds` (finished minus started).
`fastest_game` and `slowest_game` use the same fields and are `null` when there are no finished games.
`hardest_locations` is the top 3 locations by clue listens (see `POST /api/game/{game_id}/listen`), each with `building`, `room_number`, `language_code`, `difficulty`, and `listens`; ties go to more photo attempts, and locations with 0 listens are left out. Only finished games count here, so a room is never shown for a spot the student hasn't found yet.
`per_language` gives `games_finished` and `points` for each language played. A student with no finished games gets zeros, empty lists, and `null`s.
Errors: 401 unauthenticated, 403 not a student, 503 database unavailable.
Tests: `python -m pytest tests/backend/test_student_progress.py -v` with `TEST_DATABASE_URL` set.

### Assigned hunts API

`POST /api/teacher/classes/{uuid}/hunts` with `{"difficulty": "basic", "due_date": "2026-11-30"}` assigns a hunt to a class the teacher owns and returns 201 with `id`, `class_id`, `language_code`, `difficulty`, `due_date`, and `building`.
`difficulty` is `basic`, `advanced`, or `expert`; `due_date` is optional and can't be before today. The language is taken from the class. Assigning the same hunt twice is allowed. An archived class returns 409 `"This class is archived"`.

For a Basic hunt, leave **Any building** selected to use ready locations across campus, or select a building from the dropdown, which only shows buildings with at least five ready Basic locations for the class language. The API accepts an optional `building` field and returns `null` for hunts without a building restriction.
Errors: 401 no session, 403 students, admins, or another teacher's class, 404 `"Class not found"`, 422 invalid difficulty or due date, 503 database failure.
`GET /api/teacher/classes/{uuid}/hunts` lists a class's hunts, newest first, each with `id`, `difficulty`, `due_date`, `assigned_at`, and `building`; no hunts returns `[]`.
Errors: 401 no session, 403 students and admins, 404 `"Class not found"` (missing or another teacher's class), 503 database failure.
`DELETE /api/teacher/classes/{uuid}/hunts/{hunt_uuid}` deletes a hunt and returns 204. Same errors, plus 404 `"Hunt not found"` if the hunt isn't in that class. Games played for a deleted hunt are kept but no longer linked to it.
The teacher dashboard hides hunts whose due date has passed unless "Show past-due hunts" is ticked.
`GET /api/student/hunts` lists hunts assigned to the student's active (not archived) classes, soonest due first, each with `id`, `class_id`, `class_name`, `language_code`, `difficulty`, `due_date`, and `completed` (`true` only if this student has a finished game for that hunt). No hunts returns `[]`.
Missing sessions return 401, non-students get 403.
Run `python -m pytest tests/backend/test_hunt_assignment.py tests/backend/test_student_hunts.py -v` with `TEST_DATABASE_URL` set.

Games can be linked to the hunt they were played for (`game_sessions.hunt_id`; apply `015_hunt_games.sql`). Normal games started with `POST /api/game/start` are never linked.
`POST /api/student/hunts/{hunt_uuid}/start` starts a game with the hunt's language and difficulty, links it to the hunt, and returns 201 with the same fields as starting a normal game.
Errors: 401 no session, 403 non-students, 404 `"Hunt not found"` (missing, or for a class the student isn't enrolled in), 409 not enough locations for the language, 503 database failure.
`GET /api/teacher/hunts/{hunt_uuid}/completion` lists every student enrolled in the hunt's class, by username, each with `username`, `status`, `best_points`, and `fastest_time` (seconds).
`status` is `completed` if the student has a finished game for the hunt, `in_progress` if they only have unfinished ones, otherwise `not_started`. `best_points` and `fastest_time` come from their finished games for the hunt and are `null` unless completed. Quit games never count.
Errors: 401 no session, 403 non-teachers, 404 `"Hunt not found"` (missing or another teacher's hunt), 503 database failure.
Run `python -m pytest tests/backend/test_hunt_progress.py -v` with `TEST_DATABASE_URL` set.

### Teacher locations and audio API

`GET /api/teacher/classes/{uuid}/locations` lists the shared locations and the class's own that have a clue in the class's language, each with `id`, `building`, `room_number`, and `audio`, which says whether each difficulty has a clip (`{"basic": true, "advanced": false, "expert": false}`).
`PUT /api/teacher/classes/{uuid}/locations/{location_id}/audio` with an MP3 as the raw request body (`Content-Type: audio/mpeg`, up to 5 MB) adds or replaces that location's clip and returns the location. Add `?difficulty=advanced` or `?difficulty=expert` to save that level's clip; without it the Basic clip is saved. Games play the clip for their difficulty. Clips are shared by every class using that location.
On the teacher dashboard, the Clue audio section lists what each location has and is missing, and has a Difficulty dropdown for uploads. Its "Add a location" form takes the building, room, the room number and a description in the class's language, and the latitude and longitude; the new location is for that class's hunts only, and appears in the list once added.
The My clips section lists the teacher's own clips (see the teacher own clips API) with a player and a Retire button, and an "Add another clip" form with location, difficulty, label, optional description and MP3 file. Own clips are private and don't replace the default clip.
In the Assign a hunt form, each room where the teacher has an own clip for the chosen difficulty gets a select: "Default clip" or one of their clips. Changing the difficulty clears the choices. The Currently assigned list shows each hunt's chosen clips, e.g. "Own clips: COM 316 (Café clue)".
Errors: 401 no session, 403 not a teacher, 404 `"Class not found"` (including another teacher's class) or `"Location not found"`, 413 file too large, 422 `"Please upload an MP3 file"` or an unknown difficulty, 503 database or file storage failure. A rejected or failed upload leaves the existing clip in place.
Run `python -m pytest tests/backend/test_teacher_locations.py tests/backend/test_audio_storage.py -v` with `TEST_DATABASE_URL` set.

`POST /api/teacher/classes/{uuid}/locations` with `{"building": "LIB", "room_number": "305", "number_text": "trois cent cinq", "description_text": "...", "latitude": 49.9401, "longitude": -119.3956}` adds a location with a clue in the class's language and returns 201 with `id`, `building`, `room_number`, `latitude`, `longitude`, and `radius_metres`.
The building is saved in uppercase, and the building and room must be ones the photo check can read (for example `COM 316` or `EME 1101`). Latitude and longitude are required, since a location can't be edited yet; the arrival radius is 50 metres for every location. If the room already exists, the clue is added to it and its GPS target is left as it was. The new clue belongs to that class only: its hunts can use the location, but other classes, other teachers and dashboard games never see it, and the other classes can't upload audio for it. If the room already has a clue in that language, whether shared or added by any other class, the request returns 409. Known limit: a room can have only one clue per language, so a teacher can be refused for a room they can't see in their own list. The message says so, and per-class clues are a planned follow-up. Each location records the teacher who added it. Teacher-added clues are saved with `base_game` false, and badges don't count them.
Errors: 401 no session, 403 not a teacher, 404 `"Class not found"` (including another teacher's class), 409 `"This room already has a clue in this language. It may belong to another class, so you might not see it here."`, 422 invalid building, room, clue text or coordinates, 503 database failure.
Run `python -m pytest tests/backend/test_location_creation.py -v` with `TEST_DATABASE_URL` set.

### Teacher own clips API

Teachers can add their own extra clips for a location as well as the shared default clip. Only the teacher who added a clip sees it, in every class they teach in that language. A teacher can choose own clips per room when assigning a hunt; dashboard games always play default clips. The hunt list's `clips` only shows clips the requesting teacher owns: if an admin reassigns the class, the new teacher doesn't see the previous teacher's clips, though those hunts still play them.
`POST /api/teacher/classes/{uuid}/locations/{location_id}/clips?difficulty=basic&label=Café%20clue&description=...` with an MP3 as the raw request body (`Content-Type: audio/mpeg`, up to 5 MB) adds a clip and returns 201 with `id`, `location_id`, `building`, `room_number`, `difficulty`, `label`, `description` and `created_at`. `difficulty` and `label` (up to 60 characters) are required; `description` (up to 300) is optional. Files are saved as `<AUDIO_DIR>/<language>/clips/<clip id>.mp3`.
`GET /api/teacher/classes/{uuid}/clips` lists your clips in the class's language, newest first; add `?difficulty=expert` for one level. `GET .../clips/{clip_id}/audio` plays one. `DELETE .../clips/{clip_id}` retires it (204): it leaves the list, but its file and row are kept.
Errors: 401 no session, 403 not a teacher, 404 `"Class not found"`, `"Location not found"` or `"Clip not found"` (including another teacher's clip or a retired one), 413 file too large, 422 `"Please upload an MP3 file"` or a bad difficulty, label or description, 503 database or file storage failure. A failed save leaves no clip behind.
Run `python -m pytest tests/backend/test_teacher_clips.py -v` with `TEST_DATABASE_URL` set.

### Game session API

After login, a student can start a game with their chosen language and difficulty.
The dashboard's **Start game** button opens a language and difficulty form.
Choose Chinese, French, German, Japanese, Korean, or Spanish and Basic, Advanced, or Expert,
then select **Begin hunt**; Cancel returns to the dashboard without starting a game.
The form retains selections after an error and disables its controls while starting.
`POST /api/game/start` accepts `{"language_code": "es", "difficulty": "expert"}` and saves
both choices on the game, selecting locations only from that language's clue pool.
Omitting the body or either field defaults to French (`fr`) and Basic for existing clients.
Unsupported values, null fields, and extra fields return 422. A language with fewer than five
ready locations returns 409 without creating a game.
Only French locations are seeded for the demo. Advanced/Expert audio needs the generator
from #209 run first; serving difficulty-specific audio is covered by #208.
The backend picks 5 random ready locations and saves them in order in `game_sessions` and `game_session_locations`. A location is ready when it has a clue in the selected language, a GPS target, and a clip for the selected difficulty, so a game never reaches a room it can't play. A hunt game can also use its class's own locations; a dashboard game uses only the shared ones. Without the generated Advanced and Expert clips, those difficulties return 409 locally.
Success returns 201 with `game_id`, `language_code`, `difficulty`, `current_position` (1), and `total_locations` (5); locations and clues are not returned.
Fewer than 5 ready locations returns 409 `"Not enough locations for this language yet"` and saves nothing.
Missing/invalid/expired sessions return 401, teachers and admins get 403, and database failures return 503. Deleting a student keeps their games with no student linked.

`POST /api/auth/guest` accepts an empty JSON object and starts a 24-hour cookie session. Guests can play standalone games using the game API. Guest runs retain their completion time, and guests cannot earn badges, join classes, or access class leaderboards.
On the login page, choose **Play as Guest** and select a language and difficulty. Use **Resume** to return to an unfinished game during the same guest session. The finish screen shows your completion time, and **End guest session** returns you to the login page.

Run `python -m pytest tests/backend/test_game_session.py tests/backend/test_start_game_choices.py tests/backend/test_ready_locations.py -v` with `TEST_DATABASE_URL` set.

`GET /api/game/ongoing` lists the player's unfinished games, newest first, each with `game_id`, `language_code`, `difficulty`, `current_position`, `total_locations`, and `started_at`. Finished games, quit games and other players' games are never listed; no unfinished games returns `[]`. Missing sessions return 401, teachers and admins get 403, and database failures return 503. The student dashboard shows these under "Ongoing games" with a Resume button that opens the game at its current clue. There is no limit on unfinished games yet.

`POST /api/game/{game_id}/quit` ends one of the player's unfinished games for good. The game is kept (not deleted): `quit_at` is set and its points go back to 0, in one update. A quit game isn't finished, so it doesn't count for badges, the leaderboard or the store, and it can't be played or answered (409 `"This game was quit"`). Returns `game_id` and `quit_at`. Another player's game or an unknown id returns 404 `"Game not found"`, an already finished or quit game returns 409, missing sessions return 401, teachers and admins get 403, and database failures return 503. On the game screen, **Back to dashboard** asks **Save for later** (keep the game under Ongoing games), **Quit game** ("You'll lose the points from this game") or **Keep playing**. Apply `013_quit_games.sql`. Run `python -m pytest tests/backend/test_quit_game.py -v` with `TEST_DATABASE_URL` set.

After starting, `GET /api/game/{game_id}/clue` returns the current clue: `position`, `total_locations`, `building`, `audio_url`, and `elapsed_seconds` (whole seconds since the game started). `building` is only sent on Basic, which only tests numbers; on Advanced and Expert it is `null` and the game screen hides it, so students work out where to go from the clue.
`GET /api/game/{game_id}/clue/audio` plays that clue's audio (`audio_url` adds `?position=<n>` so each clue gets a new link). Audio files are kept in the `AUDIO_DIR` folder (`src/backend/audio/<language>/` by default) and never linked by name, so neither the clue nor the audio link reveals the room number. Another student's game or an unknown id returns 404 `"Game not found"`, a finished game returns 409, an invalid id returns 422. A missing audio file returns 404 `"Audio not found for this clue"`. In a hunt game, a room the teacher chose a clip for plays that clip. The choice is saved on each round when the game starts (and when a skip picks a new room), so later choices don't change a game in progress. If the clip is retired or its file is missing, the default clip plays instead. The clue response never includes clip details.
Playback uses the difficulty saved on the game, ignoring any difficulty query parameter.
Basic clips keep `<language>/<building>-<room>.mp3`; Advanced and Expert use
`<language>/advanced/<building>-<room>.mp3` and `<language>/expert/<building>-<room>.mp3`.
A missing clip never falls back to another difficulty. Unsupported stored difficulties return
500 with a friendly message. Games still start at Basic until difficulty selection is connected.

`POST /api/game/{game_id}/listen` increments the clue's `listens` counter and returns the position and new count. The game screen sends the clue's `position` and `clue_id` when audio begins playing. Replaying after the clip ends counts again; pausing and resuming counts as the same play. Replays are unlimited and playback continues if recording fails.

A finished game, quit game, or mismatched clue returns 409. Missing or expired sessions return 401, teachers and admins get 403, an unknown or unowned game returns 404, and database failures return 503. Apply `014_clue_listens.sql` and run `python -m pytest tests/backend/test_game_listens.py -v` with `TEST_DATABASE_URL` set.

`POST /api/game/{game_id}/answer` takes the photo as the request body (e.g. `Content-Type: image/jpeg`, up to 5 MiB).
Each valid photo counts an attempt per spot, including incorrect/unreadable photos. A correct match awards points based on the game's stored difficulty and that spot's submission attempt: 100% of maximum points on the first attempt, 60% on the second, and 30% on the third and later attempts:

| Difficulty | 1st attempt | 2nd attempt | 3rd attempt and beyond |
|---|---:|---:|---:|
| Basic | 10 | 6 | 3 |
| Advanced | 20 | 12 | 6 |
| Expert | 30 | 18 | 9 |

Incorrect/unreadable photos award zero. Invalid uploads and OCR service failures do not count as attempts. Each new spot starts at the full-point tier. Scoring uses the difficulty saved when the game starts.
Unsupported stored difficulties log an error and return 500 with a friendly message before points, attempts, or progress change. The answer request does not accept a difficulty or point value.
A correct answer moves to the next spot; the 5th correct answer finishes the game. Returns `correct`, `attempts`, `finished`, `next_position`, `points_awarded`, `total_points` (game total), and `message`.
Apply `007_photo_verification_points.sql` and install the optional OCR requirements. Full building/room identifiers must match; points and progress commit together, preventing duplicate awards. GPS is outside this change.
Errors: 422 no photo, 413 photo too large, 404 not your game, 409 game finished or spot already answered, 503 OCR/database failure.

### Badges API

Each language has a First hunt badge (finish 1 game), one badge per difficulty (e.g. `fr_basic` "Baguette Buddy": find every location with a French base-game clue in Basic games; teacher-added clues don't count), and a Master badge (e.g. `fr_master` "Eiffel Elite": earn First hunt and every difficulty badge in that language). Names come from the badge designs (`BADGE_NAMES` in `badges.py`).
Languages are read from the `languages` table, so a new language gets badges automatically, with plain names like "Italian First Hunt" until design names are added.
The "Polyglot Legend" badge (id `polyglot`, `language` is `null`) is earned by finishing a game on Basic, Advanced and Expert in every language in the database; quit games don't count.
The badges list returns Polyglot Legend first, then each language's badges together (first hunt, basic, advanced, expert, master), languages in code order.
Badges are listed in `src/backend/badges.py`; add one with one line there. Apply `008_student_badges.sql`.
A correct answer checks the student's progress and saves any new badges in `student_badges`, in the same transaction as the answer. A badge is never given twice.
After login, `GET /api/student/badges` returns every badge with `id`, `name`, `language`, `earned`, and `earned_at` (`null` if locked). Students only see their own.
Missing/invalid/expired sessions return 401, non-students get 403, and database failures return 503.
The student dashboard's "My badges" button shows the Polyglot badge large at the top, then every other badge in a grid, with an "earned X of Y" count; locked badges are grey with a 🔒 (Polyglot uses its own locked design), and hovering or tapping a badge says what it's for. Language badges come from the big badges in `src/frontend/src/assets/badges.png` (rows fr, es, de, zh, ja, ko; columns first hunt, basic, advanced, expert, master); Polyglot comes from `polyglot.png` (earned, then locked). Pixel positions are in `SHEET` and `POLYGLOT` in `BadgesPage.tsx`, so re-measure them if a picture is re-exported. Badges not in a picture show a plain box with their name.
Run `python -m pytest tests/backend/test_badges.py tests/backend/test_student_badges.py -v`; the progress tests need `TEST_DATABASE_URL`.

### Profile icons API

Icons are listed in `src/backend/profile_icons.py`; add one with one line there. Apply `010_profile_icons.sql`.
After login, `GET /api/student/icons` returns every icon with `id`, `name`, `owned`, and `equipped`. `PUT /api/student/profile/icon` with `{"icon_id": "croissant_cutie"}` equips an icon the student owns, and `GET /api/student/profile` then returns its id as `profile_icon`.
An icon the student doesn't own returns 403 and an unknown icon returns 404; the previous icon stays equipped in both cases. Bad input returns 422, missing/invalid/expired sessions return 401, non-students get 403, and database failures return 503.
Run `python -m pytest tests/backend/test_student_icons.py -v`; the database tests need `TEST_DATABASE_URL`.

Students spend the points they earn in games on icons. Prices are in `ICON_PRICES` in `src/backend/icon_store.py`; an icon with no price isn't for sale. Apply `011_icon_points_spent.sql`.
A student's balance is the points from their finished games minus the points spent on icons. Unfinished and quit games don't count, so points from a game that is later quit (reset to 0) can't be spent. `GET /api/student/store` returns `balance` and every icon with `id`, `name`, `price`, `owned`, and `equipped`.
`POST /api/student/store/{icon_id}/redeem` buys an icon and returns 201 with `icon_id` and the new `balance`; it isn't equipped automatically. Errors: 404 `"Profile icon not found"` (unknown or not for sale), 409 `"You already own this icon"`, 400 `"Not enough points"` (nothing is spent), 401/403/503 as above.
Run `python -m pytest tests/backend/test_icon_store.py -v`; the database tests need `TEST_DATABASE_URL`.

### Demo locations and audio

During a hunt, **Skip location** replaces the current stop without requiring a failed attempt.
The replacement must have a GPS target and audio for the hunt’s language and difficulty.
The hunt keeps its current position, elapsed time, and points. Attempts and clue listens reset for the replacement, so they are not attributed to the wrong location. If no unused stop is available,
the current clue stays in place. A five-stop hunt needs a sixth playable location to test skipping.

Docker adds the demo locations on startup. Outside Docker, after running migrations, add the 11 demo locations and their French clues (safe to run again):

```sh
docker compose exec backend python -m utils.seed_locations   # or: cd src/backend && python -m utils.seed_locations
```

The French audio clues live in `src/backend/audio/fr/`, named by building and room (e.g. `COM-316.mp3`).
Docker bind-mounts that folder into the backend at `/app/audio` (`AUDIO_DIR` in `compose.yaml`), so the clips are not built into the image.
Adding or replacing a file there plays straight away, with no rebuild. Outside Docker, set `AUDIO_DIR` to use another folder.
Basic clips are committed; Advanced and Expert clips are git-ignored and made on startup when missing (see "Run with Docker").
To remake them all: `pip install edge-tts`, then `cd src/backend && python -m utils.generate_audio`.
The French demo generator reads the scripts from `src/backend/utils/seed_locations.py`.
Basic speaks the room number, Advanced gives directions followed by that number,
and Expert tells a room-specific story with details players can use to infer the room.
Basic keeps its existing path (`fr/COM-316.mp3`); Advanced and Expert use
`fr/advanced/COM-316.mp3` and `fr/expert/COM-316.mp3` under `AUDIO_DIR` (or the default audio folder).
The game plays the clip for its saved difficulty. Regenerate the audio after changing the scripts.
Tests: `python -m pytest tests/backend/test_audio_storage.py tests/backend/test_seed_locations.py tests/backend/test_generate_audio.py -v` (seed tests need `TEST_DATABASE_URL`).

### What goes in `.env`

The defaults in `.env.example` work as they are for a local demo. You only need to change a value if it says so here.

| Setting | What it does | Change it? |
|---|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Database name, user and password used the first time the database is created | Only for shared use. On an existing database volume, changing the password here does not change the stored one. |
| `POSTGRES_PORT` | The database port on your computer | Only if 5432 is already used |
| `DATABASE_URL` | How Python tools outside Docker reach the database. Keep it in sync with the three lines above. | Docker ignores it; compose builds its own |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | The admin account made on startup if no admin exists. Default login: `admin@demo.lit` / `adminDemo2026`. Leave either blank to skip. The password can be at most 72 bytes. | Yes, before any shared use |
| `SMTP_USERNAME`, `SMTP_APP_PASSWORD` | A Gmail account and App Password, used only to send password reset emails | Leave blank unless you test resets |
| `FRONTEND_URL` | The address used in reset-email links | Only when not on localhost |
| `AUDIO_DIR` | Folder for clue audio. Blank means `src/backend/audio`. | No |

### What happens on every start

The backend runs `src/backend/startup.py` before the API starts. It applies the database migrations, adds the 11 demo locations with their GPS targets, creates the admin account, and makes any missing clue clips. Running it again changes nothing, so restarting does not duplicate data or remake clips.

### First start needs internet

- **Advanced and Expert clips** are made on the first start with `edge-tts`, an online speech service, and saved in `src/backend/audio` so they are not made again. Basic clips are in the repository. Without internet the app still starts, a warning appears in the backend logs, and only Basic works. Restart the containers with internet to make the rest.
- **The first photo check** downloads the OCR models once.

### Playing away from campus

The GPS check compares the phone's location with the room. Away from campus, fake the location in Chrome: open DevTools, then More tools, then Sensors, and set a custom location of `49.94072817380431, -119.39550274685362`, which is The Commons (all COM rooms use it). The room-number check needs a photo that shows the room number, for example `COM 316`. Camera and location access work on `localhost`.

### Stopping and starting again

- `docker compose down` stops everything and keeps the data.
- `docker compose down -v` also deletes the database, so the next start begins from an empty one.
- Port already in use: stop whatever uses 5173, 8000 or 5432, or change `POSTGRES_PORT` for the database.
- After changing frontend dependencies: `docker compose run --rm frontend npm ci`, then `docker compose up --build`.

## Run without Docker (development)

Use this to work on the code with automatic reloads. You need Python 3.12 or 3.13, Node.js 22.12 or newer, and Docker Desktop for the database.

**Database and backend**, from the repository root:

```sh
cp .env.example .env
docker compose up -d --wait db
python3 -m venv .venv
source .venv/bin/activate
pip install -r src/backend/requirements.txt
pip install -r src/backend/requirements-ocr.txt   # needed for the photo check
cd src/backend
python startup.py                                  # migrations, demo data, admin, clips
uvicorn main:app --reload
```

On Windows use `.venv\Scripts\activate` in place of `source .venv/bin/activate`. The backend is at http://localhost:8000, with docs at http://localhost:8000/docs and a database check at `GET /api/health/db`.

**Frontend**, in a second terminal:

```sh
cd src/frontend
npm ci
npm run dev
```

Open http://localhost:5173. Vite sends `/api` requests to http://localhost:8000.

Useful commands:

```sh
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'   # PostgreSQL shell
python src/backend/migrate.py                                                # apply migrations only
```

Room-number recognition uses PaddleOCR, which needs the extra requirements above and downloads its model weights on first use. See [the API reference](docs/api-reference.md#room-number-ocr) for what it accepts.

## Deployment notes

The repository contains a development setup (`compose.yaml`). Before running it anywhere other than a personal computer:

- Change `POSTGRES_PASSWORD`, `ADMIN_EMAIL` and `ADMIN_PASSWORD`, and never commit `.env`.
- Serve the site over **HTTPS**. Camera and location access need HTTPS (or `localhost`), and the login cookie is a Secure cookie.
- Set `FRONTEND_URL` to the public address and fill in the Gmail App Password settings if password reset emails are needed.
- Keep `src/backend/audio` on persistent storage, and back up the `postgres_data` volume.
- The frontend has a production image (`docker build --target production -t lost-in-translation-frontend src/frontend`), but its `nginx.conf` returns 503 for `/api` until a proxy to the backend is added there. The Compose setup runs the Vite development server instead.

## Testing

```sh
python -m pytest tests/backend            # backend
cd src/frontend && npm test               # frontend
```

- Backend tests use Pytest and fake the database where they can. Tests that need a real database use temporary schemas and run when `TEST_DATABASE_URL` is set; otherwise they skip.
- Frontend tests use Vitest and React Testing Library.
- Each requirement has a positive and a negative test case. The requirements and test cases are in [the project proposal](docs/Proposal/499%20-%20Team%207%20Project%20Proposal%20-%20Revised.md).
- GitHub Actions runs both suites on pull requests to `main`.
- OCR unit tests use fake predictions, not real photos.

## Project structure

```
src/
  backend/                 FastAPI app, one module per feature
    main.py                app and router setup
    startup.py             migrations, demo data, admin and clips on start
    migrate.py             applies migrations
    migrations/            numbered SQL files
    utils/                 shared code: OCR, scoring, seeding, audio, passwords
    audio/                 clue clips: <language>/<building>-<room>.mp3
  frontend/
    src/pages/             full screens (login, student, teacher, admin, game)
    src/components/        one component per file
    src/api/               calls to the backend
tests/
  backend/                 Pytest
  frontend/                Vitest
docs/
  api-reference.md         every route and feature in detail
  design/                  database, DFDs, architecture, mockups, design notes
  Proposal/                requirements and test cases
compose.yaml               database, backend and frontend
.env.example               settings template
```

## More documentation

- [API and backend reference](docs/api-reference.md): every endpoint, its errors and its tests
- [Database setup and design](docs/design/database.md) and [the schema plan](docs/design/database-schema-plan.md)
- [Game difficulties](docs/design/game-difficulties.md), [location clues](docs/design/location-clues.md) and [GPS location](docs/design/gps-location.md)
- [Project proposal](docs/Proposal/499%20-%20Team%207%20Project%20Proposal%20-%20Revised.md)

## Design assets

The badges, profile icons and mockups are original art made with Claude (an AI assistant by Anthropic), based on our team's ideas and feedback. No icon libraries, clip art or outside images were used, and all fonts are from Google Fonts under the SIL Open Font License. See [design assets](docs/design/design-assets.md) for where each asset came from and its license.

## Team

**Team 7**
- Gamuchirai Mhere
- Madiba Burks Magara
- Ashish Nayak
- Dan Rukundo
