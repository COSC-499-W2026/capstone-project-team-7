### Week 12 — Madiba Burks Magara

November 23–29, 2026

This week I added guest play to Lost In Translation. A visitor can start and finish a standalone hunt without creating an account, and staff can review the fastest guest completion times by language and difficulty. I split the work into three PRs, all merged into `main` on November 29 in Vancouver time. [Guest gameplay #304](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/304) · [Play as Guest UI #306](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/306) · [Fastest guest runs #308](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/308)

---

### For PR #304 — Add guest gameplay access

- [x] I added a 24-hour cookie session through `POST /api/auth/guest`. Guests can start, resume, and finish their own standalone hunts using the existing game endpoints. [Issue #303](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/303)
- [x] I added migration `022_guest_gameplay.sql` to distinguish guest sessions and games from student sessions and games. A completed guest run stays available for ranking after sign-out.
- [x] I blocked guests from joining classes, earning saved badges, or opening class leaderboards. I tested that a second guest cannot open someone else's game.
- [x] The PR changed 199 lines, including tests and documentation. Ashish and Dan approved it. Ashish identified cleanup of expired sessions and old guest data as follow-up work. [PR #304](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/304)

For Tests:

- [x] **1,056 backend tests** passed against PostgreSQL 17 and **281 frontend tests** passed. The guest integration test covers a completed run, badge restrictions, class access restrictions, and game ownership. [Test evidence](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/304)

---

### For PR #306 — Play as Guest UI

- [x] I added **Play as Guest** to the login page and built a guest dashboard using the existing language and difficulty picker. Guests can resume a hunt in the same session or end the session from the dashboard. [Issue #305](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/305)
- [x] I reused the existing clue, camera, and finish screens. The app restores an active guest session after refresh and displays the completion time returned by the server.
- [x] The UI changes totalled 165 lines when measured against the guest backend branch. I added screenshots of the login page, guest dashboard, and finish screen to the PR. [PR #306 and screenshots](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/306)

For Tests:

- [x] **286 frontend tests** and the production build passed. A headless Chrome run with a mocked backend covered guest sign-in, retry, hunt selection, refresh and resume, photo submission, completion time, and sign-out. [Test evidence](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/306)

---

### For PR #308 — Add fastest guest runs leaderboard

- [x] I added `GET /api/guest-runs` and a leaderboard on the teacher and admin dashboards. Staff can pick a language and difficulty and see the ten quickest completed guest runs in that group. [Issue #307](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/307)
- [x] I ranked runs using the server's stored start and finish times. The display shows elapsed time to the millisecond, and equal completion times share a rank. The endpoint excludes student runs, unfinished guest runs, and quit games.
- [x] I resolved a merge conflict in the admin dashboard by keeping the guest leaderboard and the admin account deletion form. The final PR changed 196 lines. I included screenshots from both staff dashboards. [Merge resolution](https://github.com/COSC-499-W2026/capstone-project-team-7/commit/89af5aa902c7f66698879c0ade70a97f750e153c) · [PR #308 and screenshots](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/308)

For Tests:

- [x] **1,059 backend tests** passed against PostgreSQL 17, **286 frontend tests** passed, and the production build passed. The backend cases cover role restrictions, filtering, ties, the ten-run limit, and database failures. Chrome checks with a mocked backend covered both staff dashboards, filters, empty results, and retry. [Test evidence](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/308)

---

### Reviews and how this fits the overall system

- [x] I reviewed and approved Dan's PRs for deleting admin accounts while protecting the last admin and letting students edit their name and username. On the profile PR, I highlighted the consistent validation, partial updates, and error coverage. [Admin deletion #300](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/300) · [Student profile edits #302](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/302)
- In the DFD, guest sign-in follows the authentication process, and the guest then uses the existing Play Game process. PostgreSQL stores the guest session and run. The staff leaderboard reads completed guest runs and returns ranks and elapsed times.
- Follow-up work is to define when expired guest sessions and older runs should be cleaned up while preserving the completion data needed by the leaderboard.

The test counts are from local development runs on the individual PR branches.
