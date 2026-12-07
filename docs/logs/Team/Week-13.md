# Week 13 Team Log — Team 7

Lost In Translation | November 30–December 6, 2026

## Goal and work distribution

The team expanded admin workflows for managing classes and accounts, gave teachers a way to add rooms for their own classes, and improved sign-in protections. Class management, reporting, and location changes merged into `main` this week. Teacher email verification is still under review.

| Contributor | Work | Status at the end of Week 13 |
|---|---|---|
| Gamu Mhere | Removed student numbers from signup, switched class enrollment to usernames, and added archive controls and a roster for active and archived classes. Updated the dashboard, README, and diagrams. | Merged [#321](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/321), [#322](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/322), [#326](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/326), [#327](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/327), [#328](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/328), [#336](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/336), [#337](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/337), and [#348](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/348) |
| Ashish Nayak | Scoped teacher-created locations to their class, added a dashboard form for creating locations, and limited failed logins by email. | Merged [#330](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/330), [#332](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/332), [#334](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/334), and [#342](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/342) |
| Dan Rukundo | Added admin class creation for approved teachers and management of approved teacher emails. Split teacher email verification into infrastructure and signup activation. | Merged [#346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346) and [#347](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/347). Verification remains open in [#349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349) and [#357](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/357). |
| Madiba Burks Magara | Added admin class reports and CSV exports, an entry point from the class roster, and editing of student and teacher names and usernames. | Merged [#351](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/351), [#353](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/353), and [#355](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355) |

## Codebase health and testing

- Admin class creation reuses the teacher-side class validation and creation logic. Admin reports reuse the teacher report queries and CSV formatting. Account edits preserve sign-in emails and class memberships. [#346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346), [#351](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/351), [#355](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355)
- Class-specific rooms stay out of shared games and other classes’ hunts. Login throttling returns HTTP 429 for 15 minutes after five failed attempts for the same email. [#330](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/330), [#342](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/342)
- The verification branch lost the login check while incorporating the login-throttling changes. The fix restores the check immediately after the archived-account check. The regression test passed, and the combined changes passed 1,156 backend tests on migrated PostgreSQL 14, 336 frontend tests, and the production build before the split. [#349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349), [#357](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/357)
- CI now cancels superseded PR runs and skips code jobs for documentation-only changes. The account-editing PR passed backend and frontend CI. [CI workflow change #323](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/323), [#355 CI run](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47727837656)

## Architecture and DFD alignment

- **Authentication and user management** now cover username-based enrollment, archive state, teacher approval management, and per-email login throttling. The planned teacher verification flow adds a pending status and hashed, expiring tokens.
- **Class management and level content** now include admin class creation, admin access to class reports, and class-scoped teacher locations. The documentation update reflects username enrollment and archiving in the design documents and diagrams. [#348](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/348)

## Collaboration and next steps

The admin dashboard changes overlapped in review. The class-creation merge combined its form and tests with the incoming approval-management and reporting changes. Teacher verification was split into a nine-file infrastructure PR and a ten-file signup PR to meet the review limit. Review the infrastructure first, then retarget the signup PR to `main` and verify its CI before merging the activation. [#346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346), [#349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349), [#357](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/357)
