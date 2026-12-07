# Week 13 Individual Log for Dan Rukundo

Team 7 | Lost In Translation | November 30–December 6, 2026

This week I worked on admin class creation, approved teacher email management, and teacher email verification. The first two changes merged into `main`. Email verification is in two open PRs.

## Admin class creation

- I added a dashboard form for creating a class for a registered, approved teacher. Admins enter the class name, language, and teacher email. The backend uses the existing class creation logic and generates a class code. The dashboard refreshes the roster and reassignment dropdown after saving.
- I resolved conflicts with the approval-management and reporting changes in the dashboard and kept the username-based enrollment instructions from `main`. The PR records 1,097 backend tests on PostgreSQL 14, 302 frontend tests, and a successful production build. [PR #346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346)

## Approved teacher email management

- I added admin-only endpoints and a dashboard section for listing approved teacher emails and removing an approval. Removing an approval prevents future teacher signup and class reassignment for that email while preserving existing accounts and classes.
- I added coverage for listing and removing approvals, role checks, and request failures. The PR records 1,107 backend tests on PostgreSQL 14, 301 frontend tests, and a successful production build. [PR #347](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/347)

## Teacher email verification

- I added a flow for newly registered teachers to verify their email through a single-use link that expires after 24 hours. Teachers can request a replacement, and existing teachers keep their sign-in access.
- After a merge dropped the sign-in check, I restored it immediately after the archived-account check. The regression test verifies that an unverified teacher receives a 403 without a session cookie and can sign in after verifying. The combined branch passed 1,156 backend tests on migrated PostgreSQL 14, 336 frontend tests, and the production build.
- I split the work into a nine-file infrastructure PR and a ten-file signup activation PR. My next step is to get the infrastructure reviewed and merged, then retarget the signup PR to `main` and check CI. [Infrastructure #349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349), [Signup activation #357](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/357)
