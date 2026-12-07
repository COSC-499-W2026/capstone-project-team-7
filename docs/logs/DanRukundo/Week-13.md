# Week 13 Individual Log for Dan Rukundo

Team 7 | Lost In Translation | November 30–December 6, 2026

I worked on class creation for approved teachers and administration of approved teacher emails. Both features merged into `main`.

| PR | Issue | Contribution | Status |
|---|---|---|---|
| [#346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346) | #343 | Create classes from the admin dashboard | Merged |
| [#347](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/347) | #344 | List and revoke approved teacher emails | Merged |

## Admin class creation

- I added a **Create a class** form for class name, language, and teacher email. The API checks that the teacher has a registered, approved account and can take the assignment. It reuses the teacher-side class validation and insertion logic and returns the generated join code. A successful save reloads **All classes** and the reassignment dropdown.
- The dashboard also gained approval removal and class reports while this PR was open. The conflict resolution combined the imports, kept the separate class-creation and approval-removal handlers and forms, and retained the username-based enrollment documentation from `main`.
- The tests cover successful class creation, invalid input and teacher eligibility, and how the frontend sends the normalized form data. The PR records 1,097 backend tests passing on PostgreSQL 14, 302 frontend tests passing, and a successful production build. The later PR-head CI passed backend and failed frontend. [PR #346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346), [PR-head CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47745436252)

## Approved teacher email management

- I added admin-only operations to list the approved addresses alphabetically and remove a selected address. The UI refreshes the list after adding or revoking an approval and directs an expired session back to login.
- Revocation removes eligibility for future signup and class reassignment that requires an approved email. An existing teacher account and its class assignments are preserved.
- Tests cover the list, removal, access controls, and error handling. The PR records 1,107 backend tests passing on PostgreSQL 14, 301 frontend tests passing, and a successful build. GitHub Actions also passed for the PR head. [PR #347](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/347), [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47707200901)

## Reviews

- I reviewed the class-only location PRs. On the add-location form, I flagged that React Strict Mode could leave the active ref false after the initial cleanup, causing the form to ignore a completed request. Ashish fixed the setup and checked the affected frontend tests. [PR #334](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/334)
- I reviewed the admin report API, report-screen entry point, and account editor. These changes let admins check progress without moving a student or teacher to another account and keep reports available for archived classes. [PR #351](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/351), [PR #353](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/353), [PR #355](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355)
