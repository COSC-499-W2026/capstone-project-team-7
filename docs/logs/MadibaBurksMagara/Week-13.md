### Week 13 — Madiba Burks Magara

November 30–December 6, 2026

This week I added two workflows to the Lost In Translation admin dashboard. Admins can open or export a progress report for any class, including archived classes, and correct names and usernames for student and teacher accounts. I split the work into three PRs, all merged into `main` on December 6 in Vancouver time. [Admin report API #351](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/351) · [Admin View report #353](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/353) · [Admin account editing #355](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355)

---

### For PR #351 — Add admin class report API

- [x] I added `GET /api/admin/classes/{class_id}/report` for student progress and hardest levels, and `GET /api/admin/classes/{class_id}/report.csv` for downloads. Both routes require an admin session and work for active and archived classes. [Issue #350](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/350)
- [x] I reused the teacher report queries and CSV formatting. The admin routes look up the requested class directly so archiving it keeps its report available.
- [x] The PR added 214 lines and removed 12 across four files, including tests and a README note. Dan and Ashish approved it. Ashish highlighted the access checks, error messages, and coverage for keeping report data private. [PR #351](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/351)

For Tests:

- [x] **1,166 backend tests** passed against PostgreSQL 17. I checked that JSON and CSV matched the teacher report for the same class, stayed available after archiving, and returned the expected errors for missing sessions, non-admins, unknown classes, and database failures. [Test evidence](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/351)

---

### For PR #353 — Add View report to the admin class list

- [x] I added **View report** to the selected class in **All classes**, including archived classes. It opens the same report page teachers use and calls the admin API for report data and CSV downloads. [Issue #352](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/352)
- [x] I kept the class selected when an admin clicks **Back**. I added screenshots of the archived class in **All classes** and its report page with progress, hardest levels, and the CSV button.
- [x] The PR added 141 lines and removed 22 across seven files. Dan and Ashish approved it, and it merged after the report API. [PR #353 and screenshots](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/353)

For Tests:

- [x] **354 frontend tests** and the production build passed. I used Chrome with a mock admin API to check active and archived reports, the CSV filename, Back navigation, missing-class errors, and session expiry. [Test evidence](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/353)

---

### For PR #355 — Let admins edit student and teacher accounts

- [x] I added an account picker and edit form for first names, last names, and usernames. The editor includes archived accounts and accounts without a class. Saving refreshes the class roster so the dashboard shows the corrected details. [Issue #354](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/354)
- [x] I shared validation with student self-editing and made the API accept partial updates. The existing case-insensitive username rule rejects duplicates. Edits keep the sign-in email, archive status, student enrollments, and teacher class assignments.
- [x] The PR added 435 lines and removed 18 across ten files. Dan and Ashish approved it. Ashish flagged possible overlap with other dashboard PRs. I included screenshots showing a duplicate username on a student edit and a successful teacher name correction. [PR #355 and screenshots](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355)

For Tests:

- [x] **1,166 backend tests** passed against PostgreSQL 17, **344 frontend tests** passed, and the production build passed. I also ran the full flow in Chrome against FastAPI and PostgreSQL. I checked the duplicate-username error, saved corrections for both roles, and confirmed the updated names appeared in the roster and persisted across refresh. [Test evidence](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355)

---

### Reviews and how this fits the overall system

- [x] I reviewed and approved Dan's PR for requiring new teachers to verify their email before signing in. [Teacher email verification #349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349)
- In the DFD, the admin dashboard sends report requests through the authenticated admin routes. The backend reads the class roster and completed game data from PostgreSQL and returns the report as JSON or CSV.
- The account editor uses the same admin session check. It updates the account's name and username on its existing user record, so enrollments and teaching assignments still point to the same account. The three PRs needed no database migration.

The test counts are from local development runs on the individual PR branches.
