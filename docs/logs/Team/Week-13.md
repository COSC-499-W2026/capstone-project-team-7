# Week 13 Team Log — Team 7

Ashish, Dan, Gamu, and Madiba | Lost In Translation | November 30–December 6, 2026

## PRs covered

| PR | Author | What changed | Status |
|---|---|---|---|
| [#321](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/321) | Gamu | Remove student numbers from signup and clear previously stored values | Merged |
| [#322](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/322) | Gamu | Let teachers and admins enroll students by username | Merged |
| [#323](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/323) | Gamu | Reduce avoidable CI runs and artifact storage | Merged |
| [#326](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/326) | Gamu | Archive and restore classes from the admin dashboard | Merged |
| [#327](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/327) | Gamu | Archive and restore student and teacher accounts | Merged |
| [#328](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/328) | Gamu | Give admins a roster for active and archived classes | Merged |
| [#330](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/330) | Ashish | Scope class-only locations to the assigned hunt’s class | Merged |
| [#332](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/332) | Ashish | Save newly added teacher clues for the teacher’s class | Merged |
| [#334](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/334) | Ashish | Add a location from the Clue audio section | Merged |
| [#336](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/336) | Gamu | Use usernames in roster and dashboard screens | Merged |
| [#337](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/337) | Gamu | Update demo admin controls and sign-in and signup messages | Merged |
| [#342](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/342) | Ashish | Limit failed sign-in attempts per email | Merged |
| [#346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346) | Dan | Let admins create a class for a registered, approved teacher | Merged |
| [#347](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/347) | Dan | List and revoke approved teacher emails from the dashboard | Merged |
| [#348](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/348) | Gamu | Update documentation, architecture, and DFDs for current workflows | Merged |
| [#349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349) | Dan | Add teacher email verification infrastructure and restore its login check | Open · 9 files |
| [#351](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/351) | Madiba | Add admin class report and CSV endpoints | Merged |
| [#353](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/353) | Madiba | Open class reports from the admin roster | Merged |
| [#355](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355) | Madiba | Let admins correct student and teacher names and usernames | Merged |
| [#357](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/357) | Dan | Enable teacher verification at signup and connect the frontend | Open · 10 files · stacked on #349 |

## Goal and work distribution

- **Gamu** completed the student-number transition in the database, enrollment APIs, and roster forms. The admin dashboard gained archive and restore controls and a view of classes and members across archive states. The demo UI and documentation were updated to match those workflows.
- **Ashish** added class-specific location support in three steps. An assigned hunt can use shared rooms and rooms belonging to its own class, including when the player skips a room. The teacher API saves a class-specific clue and the dashboard reloads the room list after submission so the teacher can select the new room for audio. Ashish also added a 15-minute per-email sign-in limit with a `Retry-After` response after five failed attempts.
- **Dan** added an admin form that creates a class for an approved teacher and refreshes the roster and reassignment dropdown. He also added a separate workflow for listing and removing teacher email approvals. For verification, he restored the sign-in guard that was dropped during a merge and split the infrastructure and signup changes into two reviewable PRs.
- **Madiba** gave admins JSON and CSV reports for any class, including archived classes. The dashboard reuses the teacher report page and restores the selected class on return. He also added a separate account editor for names and usernames, including users without a class.

The admin, location, and login-throttling work reached `main`. Teacher verification remained open at the end of the week, with signup activation stacked on the infrastructure branch.

## Code-base health

- **Reuse.** Admin class creation shares validation and insertion logic with teacher class creation. Admin reporting shares report queries and CSV formatting with the teacher endpoints. Admin and student profile updates share validation for names and usernames. [#346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346), [#351](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/351), [#355](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355)
- **Data and migrations.** Migration 024 made student numbers optional and cleared previously stored values. Migration 025 added archive state. Migration 026 tied clues to classes and stored the hunt class on game sessions. Migration 027 added login-failure tracking. Pending migration 028 stores verification-required state and hashed verification tokens. [#321](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/321), [#326](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/326), [#330](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/330), [#342](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/342), [#349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349)
- **Access and data integrity.** Class-only rooms are filtered in the database queries used by gameplay and clue management. Admin profile corrections keep account identity, sign-in email, and class links. Revoking an approval blocks later operations that require it while preserving the existing account and classes. [#330](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/330), [#347](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/347), [#355](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355)
- **Known limitations.** Two classes still cannot each add a clue for the same room and language. The current conflict message explains that another class may own the clue. A teacher-created room enters its class pool, so an individual game can still draw five other rooms. [#332](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/332), [#330](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/330)

## Testing and validation

These results come from separate PR branches and runs. The counts reflect the suites on those branches when checked.

| Check | Environment | Recorded result | Evidence |
|---|---|---|---|
| Student signup without student number | GitHub Actions | 1,082 backend and 299 frontend tests passed | [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47171452101) |
| Username enrollment | GitHub Actions | 1,085 backend and 299 frontend tests passed | [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47173827610) |
| Class archiving | GitHub Actions | 1,102 backend and 299 frontend tests passed | [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47183779246) |
| Account archiving | GitHub Actions | 1,121 backend and 299 frontend tests passed | [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47216663635) |
| Admin class roster | GitHub Actions | 1,109 backend and 299 frontend tests passed | [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47244478787) |
| Class-only hunt locations and skip | PostgreSQL integration suite | 1,095 backend tests passed | [Ashish’s log](../AshishNayak/week-13.md) |
| Class-only clue creation | PostgreSQL integration suite | 1,099 backend tests passed with #330 applied | [Ashish’s log](../AshishNayak/week-13.md) |
| Location form | Vitest and TypeScript | 310 frontend tests passed and type checking passed | [Ashish’s log](../AshishNayak/week-13.md) |
| Failed-login limit | PostgreSQL integration suite | 1,103 backend tests passed after applying migration 027 | [Ashish’s log](../AshishNayak/week-13.md) |
| Admin class creation | Local PostgreSQL 14 and GitHub Actions | 1,097 backend and 302 frontend tests passed locally, with a passing build. The PR-head CI passed backend and failed frontend. | [PR #346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346), [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47745436252) |
| Teacher approval management | Local PostgreSQL 14 and GitHub Actions | 1,107 backend and 301 frontend tests passed locally, with a passing build. PR-head CI passed. | [PR #347](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/347), [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47707200901) |
| Admin report API | Local PostgreSQL 17 | 1,166 backend tests passed, including access checks and report parity | [Madiba’s log](../MadibaBurksMagara/Week-13.md) |
| Admin report screen | Vitest, production build, and mocked Chrome API | 354 frontend tests and build passed. Browser checks covered active and archived reports, CSV, Back navigation, and errors. | [Madiba’s log](../MadibaBurksMagara/Week-13.md) |
| Admin profile correction | PostgreSQL 17, Vitest, and Chrome | 1,166 backend and 344 frontend tests passed locally. Build and PR CI passed. | [PR #355](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/355), [CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47727837656) |
| Combined teacher verification | Local PostgreSQL 14, Vitest, and production build | The login regression test passed. Before the split, 1,156 backend and 336 frontend tests passed and the production build succeeded. | [Dan’s log](../DanRukundo/Week-13.md) |
| Verification infrastructure after the split | GitHub Actions | Backend passed and frontend failed on the latest run checked. Signup activation is still stacked. | [#349 CI](https://github.com/COSC-499-W2026/capstone-project-team-7/actions/runs/47749198452), [#357](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/357) |

CI operations also changed. Superseded PR runs can now be cancelled and documentation-only changes can skip the code jobs, while runs on `main` finish independently. [#323](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/323)

## Architecture and DFD alignment

| Process | Week 13 alignment |
|---|---|
| 1.0 Authenticate User | The sign-in route checks failed attempts and the account’s archive state before creating a session. Pending verification adds token confirmation and resend through the existing mail delivery boundary. [Authentication DFD](../../design/DFDs/auth-dfd.png) |
| 2.0 Play Game | A game started from an assigned hunt retains the class context for selecting initial and replacement rooms. Shared play continues to draw from the shared pool. [Game DFD](../../design/DFDs/game-dfd.png) |
| 5.0 Class Management | Enrollment looks up a username. Admin class creation stores the teacher assignment and generated join code. Admin reports read roster and completed-game data and return JSON or CSV. [Class DFD](../../design/DFDs/class-dfd.png) |
| 6.0 Manage Level Content | Teachers create clues in the context of their own class and then select those rooms to manage clue audio. [Level content DFD](../../design/DFDs/levels-dfd.png) |
| 7.0 User Management | Admins archive and restore accounts or classes, manage approved teacher emails, and edit account names and usernames. [User management DFD](../../design/DFDs/user-dfd.png) |

The documentation PR updated the system architecture and DFDs for changes including archiving, usernames, class reporting, and authentication. Some flows shown in the diagrams, including teacher email verification, describe the intended design while implementation is still under review. [System architecture](../../design/system_architecture.png), [Level 0 DFD](../../design/DFDs/dfd-level0.png), [Level 1 DFD](../../design/DFDs/main-dfd-level1.png), [#348](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/348)

## Collaboration process and next steps

- Dan’s review found that the add-location form could stay on **Adding location...** in React Strict Mode. Ashish reset the active ref during effect setup so the form could handle the response after React reran the effect. Gamu also flagged that the shared-audio copy needed to describe the class-only case. [#334](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/334)
- Gamu’s review of location creation surfaced the same-room, same-language constraint for different classes. Ashish updated the conflict message and the test, while the underlying constraint remains a follow-up. [#332](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/332)
- The class-creation PR overlapped with the approved-email form and class reporting in the dashboard. The resolution preserved both form handlers and their imports. The verification branch separately lost its login guard when it took the login-throttling changes, so the guard was restored and checked with the existing regression test. [#346](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/346), [#349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349)
- Resolve the frontend CI failure on the verification infrastructure, then review and merge it before retargeting signup activation to `main`. The follow-up PR needs its own CI run once it targets `main`. [#349](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/349), [#357](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/357)
