# Week 13 Individual Log: Gamu

Team 7 | Repo: capstone-project-team-7 | PRs this week: #321 (signup without a student number), #322 (add students by username), #323 (CI uses fewer minutes), #326 (archive classes), #327 (archive students and teachers), #328 (admin roster of all classes), #336 (demo: usernames instead of student numbers) and #337 (demo: admin archiving, add admins, login and signup messages). All are open, waiting for review.

I worked on two pieces of client feedback. First, the client asked us to stop collecting student numbers for privacy reasons, so students now sign up without one, and teachers and admins add students to a class by username. Second, the client and our TA said student records are often needed for months or years after someone leaves, so admins now archive and un-archive classes, students and teachers instead of deleting them. I also built the demo screens for both for our final M1 demo, and made CI use fewer GitHub Actions minutes so we're less likely to get locked again. Finally, I updated the DFDs and the system architecture diagram to match the app.

CI note: CI is working again this week, so each PR below links its GitHub Actions CI run.

More screenshots of the UI for each frontend PR are in the PR descriptions on GitHub.


---


## PR #321: Students sign up without a student number (branch `311-students-sign-up-without-a-student-number-backend`, into `main`), open, waiting for review

**Size:** 8 files changed, +44 / -28 lines.

- The client asked us to stop collecting student numbers for privacy reasons (task #311).
- Therefore, signup no longer needs a student number, and a new migration makes `students.student_number` optional and wipes every saved value.

**Review receipts**

- Signup still accepts a `student_number` field so the current signup page keeps working, but the value is ignored and never saved. `exclude=True` keeps it out of `model_dump()`, and `repr=False` keeps it out of logs.
- Limitation: I kept the column for now, because about 20 other test files still insert fake students with a number. It's marked to be removed in M2.

**Architecture receipts**

- Migration `024_optional_student_number.sql`. `create_student` now only inserts `user_id`, and the student-number duplicate check is gone.

**Testing receipts**

- 3 new tests: signup works without a number, a number sent anyway is left out of `model_dump()` and `repr()`, and a number sent anyway is saved as NULL.
- [CI run](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47171452101) passed: 1082 backend and 299 frontend tests.


## PR #322: Teachers and admins add students to a class by username (branch `313-teachers-and-admins-add-students-to-a-class-by-username-backend`, into `main`), open, waiting for review

**Size:** 8 files changed, +54 / -52 lines.

- Adding a student to a class still looked them up by student number, which #321 removes (task #313).
- Therefore, teachers and admins now add students by username, and the roster and student profile no longer return a student number.

**Review receipts**

- The lookup matches `lower(username)`, which fits the existing `users_username_unique` index, so "Ada" and "ada" find the same student. A teacher's or admin's username isn't found.
- The old `{"student_number": ...}` body is rejected with 422, and the 404 and 409 messages are unchanged.
- Limitation: the frontend breaks until #336 merges, because "Add student" still sends a student number.

**Architecture receipts**

- It reuses the existing `Username` type from signup (trimmed, required, at most 50 characters).

**Testing receipts**

- New tests: an unknown username and a teacher's username both give 404, the old body gives 422, and an admin enrolls a student by their upper-cased username on real Postgres.
- [CI run](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47173827610) passed: 1085 backend and 299 frontend tests.




## PR #326: Admins archive and un-archive a class (branch `316-admins-archive-a-class`, into `main`), open, waiting for review

**Size:** 7 files changed, +154 / -2 lines.

- Teachers need to keep students' progress for their records, so classes should be archived instead of deleted (task #316, part of #315).
- Therefore, admins can archive and un-archive a class. Archiving only sets `archived_at`, so enrollments, games, badges and reports all stay.

**Review receipts**

- An archived class code gets the same 404 "Class not found" as an unknown code, so it doesn't reveal that the class exists. An archived class also can't get new hunts (409).
- A class can't be un-archived while its teacher is archived.
- The class row is locked (`FOR UPDATE`) while it's checked and changed, so two admins can't change the same class at once.
- Limitation: archiving stops new hunts, but students in the class still see and can play hunts that were already assigned, because the student hunt list doesn't check `archived_at` yet. #328 fixes this.

**Architecture receipts**

- New `admin_classes.py` router. It reuses `require_admin` and `database_unavailable` from `admin.py`. The migration also adds the user archive columns for #327.

**Testing receipts**

- Tests include the enrollment being identical before, during and after archiving, the class code working again after un-archiving, and 401/403/404/409 checks.
- [CI run](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47183779246) passed: 1102 backend and 299 frontend tests.


## PR #327: Archive and un-archive students and teachers instead of deleting them (branch `318-archive-and-un-archive-students-and-teachers-instead-of-deleting-them`, into `main`), open, waiting for review

**Size:** 9 files changed, +214 / -250 lines.

- Deleting a student or teacher loses records teachers may need (task #318, part of #315).
- Therefore, admins now archive and un-archive students and teachers. Archiving sets `archived_at` and `archived_by` and logs them out, and everything else is kept.

**Review receipts**

- Bug fixed: deleting a student who had played a game returned 503, because `game_sessions` points at them. Archiving never deletes, so that's gone.
- An archived account with the wrong password gets the normal 401. Only the right password gets 403 "This account has been archived...", so it doesn't reveal which emails have accounts.
- A teacher with an active class can't be archived (409).
- Archived students leave class leaderboards, but teacher reports still show them.

**Architecture receipts**

- The logic is in one shared helper, `utils/archiving.py`, so the "close my account" routes (#324) can reuse it.

**Testing receipts**

- I rewrote the deletion tests to use the isolated `enrollment_db` test schema instead of the shared dev database, because the old cleanup deleted users, which doesn't work once a student has a game.
- One test archives a student with a finished game, checks their points and enrollment are kept and login gives 403, then un-archives and logs in again.
- [CI run](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47216663635) passed: 1121 backend and 299 frontend tests.


## PR #328: Admin roster of every active and archived class (branch `319-admin-roster-of-every-active-and-archived-class`, into `main`), open, waiting for review

**Size:** 8 files changed, +102 / -7 lines.

- Admins had no one place to see every class with its teacher and students (task #319, part of #315).
- Therefore, `GET /api/admin/classes` lists every class, active first, with its teacher, students and who archived them. I also made other parts of the app handle archiving: students don't see hunts from archived classes, teachers can see which of their classes are archived, and a class can't be reassigned to an archived teacher.

**Review receipts**

- Password columns are never selected, and the test checks "password" appears nowhere in the response.


**Architecture receipts**

- It uses 2 queries in total, not one per class, and groups students onto their class in Python.

**Testing receipts**

- Tests check the class order, the exact teacher and student fields, hidden hunts from an archived class, and the 409 for an archived teacher.
- [CI run](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47244478787) passed: 1109 backend and 299 frontend tests.


## PR #336: Demo roster and dashboard use usernames instead of student numbers (branch `312-demo-frontend-roster-and-dashboard-stop-using-the-student-number`, into `main`), open, waiting for review

**Size:** 7 files changed, +32 / -43 lines.

- The demo screens still showed or sent a student number after #321 and #322 (task #312).
- Therefore, teachers add students by username, the roster shows `@username`, and the student dashboard no longer shows a student number. I also removed the unused "Coming soon" section, since My progress will be part of My profile in M2.

**Review receipts**

- The Username box allows up to 50 characters, to match the backend limit.

**Architecture receipts**

- Frontend only, 7 files.

**Testing receipts**

- [CI run](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47378493587) passed: 1085 backend and 299 frontend tests.
- I checked it by hand with #322 applied: the roster shows `@analee`, `@benng` and `@camdiaz`, and an unknown username shows "Student not found".

![Roster with usernames](screenshots/week-13/roster%20usernames.png)

![Student added back by username](screenshots/week-13/add%20student%20by%20username.png)


## PR #337: Demo admin archiving, add admins, login and signup messages (branch `335-demo-frontend-demo-frontend-admin-archiving-buttons-login-error-messages-signup-without-student-number`, into `main`), open, waiting for review

**Size:** 9 files changed, +373 / -62 lines.

- The archive endpoints had no screen for the final M1 demo, and signup still asked for a student number (task #335).
- Therefore, the admin dashboard can archive and un-archive classes, teachers and students, add other admins, and reassign a class from a dropdown. Login shows the backend's message for archived accounts, and signup no longer asks for a student number.

**Review receipts**

- Reassigning a class used to need its UUID typed in. It's now a dropdown with the class name, code and teacher email.
- `reassignClass` used to always say "Teacher email already approved" on a 409. It now shows the real reason, e.g. "That teacher is archived".
- Archiving asks for confirmation, and the list reloads after every button, even when the request failed.
- Limitation: no backend route returns 429 yet, so the "too many attempts" message can't show until rate limiting exists.

**Architecture receipts**

- One `setArchived(kind, id, archive)` function handles all six archive routes, and admin requests now use the shared `apiRequest`. The class list is its own component, `AdminClassList.tsx`.

**Testing receipts**

- [CI run](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47386220874): the frontend check passed (322 tests), but the backend check failed in 771 tests with a `TypeError` inside FastAPI's own installed package (`fastapi/telemetry`), not in our code. #336 passed with the same backend code, so it looks like a package version problem in CI.
- I checked it by hand with extra demo data (9 classes, 2 archived): an archived student can't log in, a teacher with an active class can't be archived, and a new admin can log in.

![Admin class view with archive buttons](screenshots/week-13/admin%20class%20archive%20buttons.png)

![Archived student login message](screenshots/week-13/archived%20student%20login.png)


## DFDs and system architecture (commits `e7ec295` and `a1a44ad` on the `docs` branch), not merged into `main` yet

**Files:** `docs/design/DFDs/dfd-level0.png`, `docs/design/DFDs/main-dfd-level1.png` and `docs/design/system_architecture.png`.

- The diagrams were last updated on November 20, and a lot was added since: archiving, class reports, guest runs, skips and hints, profile edits and email verification.
- Therefore, I updated the DFDs and the system architecture to match what the app does now.

**What changed**

- **System architecture:** each user's list of actions is up to date, e.g. teachers add locations, view and download class reports and see fastest guest runs, and admins archive and un-archive accounts, add and remove admins and view all classes. The frontend boxes now include login rate limit, email verification and archived accounts (login), reports and guest runs (teacher dashboard), and archiving, all classes and add/delete admins (admin panel). On the backend, Teacher and Admin Management includes archiving, and the Progress Service includes teacher reports and the debrief. The email service also sends verification emails, and the data layer stores archived accounts and classes (and who archived them) and class-only locations.
- **DFD level 0:** new flows for students (skips, hint requests, profile edits, close or reactivate account, verification link, debrief), teachers (verification link, class reports, fastest guest runs) and admins (removed teacher emails, archive and un-archive requests, user lists, all classes, active and archived). Gmail now sends password reset and verification emails, and guests no longer get badges.
- **DFD level 1:** the processes list the new actions. 1.0 Authenticate User adds close / reactivate account and login rate limit, 2.0 Play Game adds skip location and view debrief, 3.0 Profile and Rewards adds edit name/username, 5.0 Class Management adds view class reports, and 7.0 User Management adds remove teacher emails, add / remove admins, archive / un-archive teachers, students and classes, view all classes and list users.

![System architecture](../../design/system_architecture.png)

![DFD level 0](../../design/DFDs/dfd-level0.png)

![DFD level 1](../../design/DFDs/main-dfd-level1.png)


## Code reviews for teammates

**PR #302: Students update their name and username (Dan), merged**

- I approved. The tests passed, and I liked that it reuses the `Username` type from signup and blocks email changes.

**PR #330: Keep a class's own locations out of games except its assigned hunts (Ashish), open**

- I approved and ran the full backend suite locally. My first question was what actually makes a clue class-only, and #332 answers it, so this works well as the groundwork PR.

**PR #332: Save a teacher's new location for their class only (Ashish), open**

- I requested changes. It answers my question from #330, and all backend tests pass. But because of `PRIMARY KEY (location_id, language_code)`, if another French class already added LIB 305, this teacher gets "This room already has a clue in this language" for a room they can't see. I asked for the README and error message to mention it, with a follow-up issue for the real fix.

