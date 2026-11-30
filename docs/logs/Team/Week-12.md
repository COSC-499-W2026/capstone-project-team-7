# Week 12 Team Log: Team 7

Authors: Ashish, Dan, Gamu, Madiba

November 23–29, 2026


## PRs covered

Statuses were checked against GitHub on November 29.

| PR | Author | What | Status |
|---|---|---|---|
| [#275](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/275) | Gamu (gamurrrrr) | Polyglot Legend needs every difficulty in every language; badges grouped by language | Merged into `main` |
| [#276](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/276) | Gamu | Demo: teacher account signup | Merged into `main` |
| [#279](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/279) | Gamu | Teacher class report: per-student summary (part 1 of #277) | Merged into `main` |
| [#280](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/280) | Gamu | Teacher class report: hardest levels and CSV export (part 2 of #277) | Merged into `main` after a requested change |
| [#282](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/282) | Gamu | Demo: teacher class report screen | Merged into `main` |
| [#284](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/284) | Gamu | Demo: teacher class leaderboard (split out of #276) | Merged into `main` |
| [#286](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/286) | Ashish (nayakashish) | Tables and file storage for teachers' own location clips | Merged into `main` |
| [#288](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/288) | Ashish | Teacher API to add, list, play and retire their own clips | Merged into `main` after a requested change |
| [#290](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/290) | Ashish | "My clips" section on the teacher dashboard | Merged into `main` |
| [#292](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/292) | Ashish | Teachers choose one of their own clips per room when assigning a hunt | Merged into `main` |
| [#294](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/294) | Ashish | Hunt games play the teacher's chosen clips, falling back to the default | Merged into `main` after a requested change |
| [#296](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/296) | Ashish | Clip choices in the assign hunt form | Merged into `main` |
| [#298](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/298) | Dan (danruk) | Teachers can choose a building for a Basic hunt | Merged into `main` after a requested change |
| [#300](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/300) | Dan | Admins can delete other admins, but never the last one | Merged into `main` |
| [#302](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/302) | Dan | Students can change their name and username | Merged into `main` |
| [#304](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/304) | Madiba (KoesOremus) | Backend for 24-hour guest sessions and guest hunts | Merged into `main` |
| [#306](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/306) | Madiba | "Play as Guest" on the login page and a guest dashboard | Merged into `main` |
| [#308](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/308) | Madiba | "Fastest guest runs" leaderboard for teachers and admins | Merged into `main` |


## Goal and work distribution

- **Goal:** after the Milestone 1 client demo on November 19, continue the teacher-side items from the November 17 meeting: "Class stats" so teachers can see how their students are doing, and a better answer to teacher audio, where one upload replaced the clip for every class. We also built plain demo screens for the Milestone 1 video.
- **Gamu** built the teacher class report: a per-student summary (#279), then the hardest levels and a CSV download (#280), with a demo screen to view and download it (#282). She also made Polyglot Legend harder (#275), added teacher signup to the create-account page (#276), and a class leaderboard on the teacher dashboard (#284).
- **Ashish** started teachers' own location clips, so a teacher can add extra clips without replacing the shared default: the tables and file storage (#286), the API (#288) and a "My clips" dashboard section (#290). He then let teachers choose a clip per room when assigning a hunt (#292), made hunt games play those clips (#294), and added the choices to the assign hunt form (#296). 
- **Dan** built three features, all merged into `main`:
  - **Basic hunts in one building (#298).** When assigning a Basic hunt, a teacher can pick a building, and the starting clues and skip replacements then stay in that building. After review, **Any building** is the default, and the dropdown only lists buildings with at least 5 ready locations (GPS coordinates and clue audio) in the class language. Advanced and Expert hunts still use the full location pool. Merging in Ashish's clip changes first broke backend startup and duplicated code in the assign hunt form. Dan fixed the merge so the form sends one assignment with both the building and the clip choices.
  - **Admins delete other admins (#300).** Admins can pick another admin on the dashboard and delete them after a confirmation. Deleting an admin also ends their sessions. The API blocks deleting yourself and the last admin, even when two requests run at the same time.
  - **Students edit their profile (#302).** `PATCH /api/student/profile` lets a signed-in student change their first name, last name or username. Any field left out keeps its value. A username that's already taken returns 409, and the email can't be changed. Usernames follow the same rules as signup, and the endpoint is documented in `docs/design/student-profile.md`. There's no screen for it yet.
- **Madiba** added guest play in three stacked PRs, all merged into `main`:
  - **Guest backend (#304).** Guests get a 24-hour session without an email or password. They can play and finish their own hunts, but they can't join classes, earn badges, appear on class leaderboards or change a password. Migration `022_guest_gameplay.sql` marks guest games, so their finish times are kept after the guest signs out.
  - **Play as Guest screens (#306).** The login page has a **Play as Guest** button. A guest dashboard lets them pick a language and difficulty, resume an unfinished hunt after a page refresh, and end the session. Guests use the existing hunt, photo and finish screens, and see their time at the end.
  - **Fastest guest runs (#308).** The teacher and admin dashboards show the 10 fastest finished guest hunts for a chosen language and difficulty. Rankings use times recorded by the server, and equal times share a rank. Student runs, unfinished runs and quit games are left out. Ashish noted on review that this also helps show how hard locations are.


**Did we meet the goal?** Mostly. All 18 PRs this week are merged into `main`: the class report with hardest levels and a CSV export, the teacher leaderboard, teacher signup, and teachers' own clips across six PRs, from storage to choosing clips in a hunt. Dan's Basic hunt building, admin deletion and profile edits merged on November 29, and so did Madiba's guest play. The debrief screen from #271 is still not in `main`, as noted last week, and the profile edit has no screen yet.

## Code-base health

- **Reuse.** The class report counts the same games as the class leaderboard through one shared rule, `CLASS_GAMES` (#279, #280), and the teacher leaderboard reuses the student leaderboard's `class_rankings()` (#284). #286 moved the safe temp-file write into a shared `replace_file()`, and #290 moved the difficulty list into `utils/difficulties.ts`, which #296 then reused. #292 reuses `own_clips` from the clip API to check each hunt choice.
- **Data the report needed.** Skipping a clue used to reset its plays and photo attempts to 0, which meant the report lost them. Migrations `019` and `020` save them in `skipped_location_listens` and `skipped_location_attempts` first. Skips from before these migrations count as 0.
- **Fair "hardest levels".** Review on #280 found that total plays and attempts mostly showed how often a room was picked, because every clue is played once and every found room takes one right photo. It now counts only extra plays and wrong photos, and each list shows the top 5.
- **Schema changes.** `019` and `020` (#279, #280) and `021_location_clips.sql` (#286). #286 used `021` because `019` and `020` were already taken by open branches, and the migrations touch different columns, so they can merge in any order. Guest play added `022_guest_gameplay.sql` (#304), and the Basic hunt building added `023_hunt_building.sql` (#298). Dan checked that both apply in order on a fresh PostgreSQL database, and that a second run applies nothing.
- **Privacy.** A teacher's own clip is private: another teacher's clip, a retired clip and an unknown id all return 404 "Clip not found" (#288), and an invalid hunt choice gives the same 422 whether the clip is someone else's, retired or missing (#292). After review, the hunt list only shows the requesting teacher's clips (#294). The report returns no emails, passwords or student numbers (#279). Deleting an admin also ends their sessions, and the last admin can't be deleted even by two requests at once (#300). Students can't change their email (#302). Guests only see their own hunts and can't join classes, earn badges or show up on class leaderboards (#304).
- **Safe fallbacks.** A hunt saves its clip choice on each round when the game starts, so later changes don't affect a game in progress. A retired clip or a missing file plays the default clip instead (#294).
- **Known debt.** `game_session_locations.clip_id` only checks the clip id; `hunt_clips` already blocks another room's clip with a composite key (review on #286). A chosen clip only plays if its room is one of the hunt's 5 random rooms (#292). The teacher leaderboard doesn't refresh when the roster changes (#284). An approved teacher email can still sign up as a student (#276). Guest sessions and guest games stay in the database, so a recurring cleanup job is needed (review on #304). Students can only change their name and username through the API so far; there is no screen for it yet (#302). The demo screens are plain on purpose and will be redesigned in Milestone 2.

## Testing and validation

| Check | Environment and command | Recorded result | Execution evidence |
|---|---|---|---|
| Harder Polyglot Legend | Local PostgreSQL 17; backend and frontend suites | 948 backend and 238 frontend tests passed | [#275](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/275) |
| Teacher signup | Local PostgreSQL; backend and frontend suites | 943 backend and 244 frontend tests passed; build passed | [#276](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/276) |
| Class report, part 1 | Local PostgreSQL; backend suite | 950 backend tests passed | [#279](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/279) |
| Hardest levels and CSV | Local PostgreSQL; backend suite | 960 backend tests passed, after the review fix | [#280](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/280) |
| Report screen | Local PostgreSQL; backend and frontend suites | 958 backend and 245 frontend tests passed; build passed | [#282](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/282) |
| Teacher leaderboard | Local PostgreSQL; backend and frontend suites | 951 backend and 245 frontend tests passed; build passed | [#284](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/284) |
| Clip tables and storage | `TEST_DATABASE_URL` set; backend and frontend suites | 966 backend tests passed with none skipped; 238 frontend | [#286](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/286) |
| Own clips API | `TEST_DATABASE_URL` set; backend and frontend suites | 994 backend tests passed with none skipped; 238 frontend | [#288](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/288) |
| My clips section | Frontend suite and build | 254 frontend tests passed; build passed | [#290](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/290) |
| Hunt clip choices | `TEST_DATABASE_URL` set; backend and frontend suites | 1004 backend passed and 8 skipped (they need `DATABASE_URL` and don't touch clips); 238 frontend | [#292](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/292) |
| Hunt clip playback | `TEST_DATABASE_URL` set; backend and frontend suites | 1022 backend tests passed with none skipped; 238 frontend | [#294](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/294) |
| Assign hunt clip choices | Frontend suite | 261 frontend tests passed | [#296](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/296) |
| Basic hunt building | Local PostgreSQL 14; backend and frontend suites and build, after the review fixes | 1055 backend passed and 8 skipped; 286 frontend; build passed | [#298](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/298) |
| Admin deletion | Local PostgreSQL 14; backend and frontend suites | 974 backend passed and 8 skipped; 261 frontend; build passed | [#300](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/300) |
| Student profile edits | Local PostgreSQL 14; backend and frontend suites | 978 backend passed and 8 skipped; 258 frontend | [#302](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/302) |
| Guest gameplay | PostgreSQL 17; backend and frontend suites | 1056 backend and 281 frontend tests passed | [#304](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/304) |
| Play as Guest screens | Frontend suite and build; headless Chrome with a mocked backend | 286 frontend tests passed; build passed; sign-in, resume, photo and finish checked by hand | [#306](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/306) |
| Fastest guest runs | PostgreSQL 17; backend and frontend suites and build; headless Chrome with a mocked backend | 1059 backend and 286 frontend tests passed; build passed | [#308](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/308) |
| `main` after the merges | Local PostgreSQL; full suites and build on `main` at `89597cf` (after #284, before #282) | 973 backend and 251 frontend tests passed; build passed | Local run |

Also checked:

- #280: a new test for the reviewer's example (a room found first try in 5 games next to a room that took 4 photos once) failed on the old totals and passes after the fix.
- #282: checked by hand without Docker, using a local PostgreSQL database with demo students, games and a quit game. The report, hardest levels and CSV download all matched the backend.
- #298: a regression test checks that a building with 5 ready rooms shows in the dropdown and one with 4 doesn't. After fixing the merge with the clip changes, Dan rebuilt the Docker image and checked that it started and served the API.

**CI limitation:** GitHub Actions still can't start jobs because of the billing lock, so every run this week failed within seconds without running a test. The local results above don't replace a passing CI run.

## Architecture and DFD alignment

The diagrams are linked from the [system architecture](../../design/system_architecture.png), [Level 0 DFD](../../design/DFDs/dfd-level0.png), [Level 1 DFD](../../design/DFDs/main-dfd-level1.png), and detailed [game](../../design/DFDs/game-dfd.png), [class](../../design/DFDs/class-dfd.png), [level content](../../design/DFDs/levels-dfd.png), [authentication](../../design/DFDs/auth-dfd.png), and [user management](../../design/DFDs/user-dfd.png) diagrams. They were updated in #259 (November 21), and Ashish updated four of them on November 29 for teachers' own clips (`24ac374` on `docs`, copied to `weekly_logs` in `5d167ff`). He changed the existing diagrams and added no new entities or data stores:

| Diagram | Change |
|---|---|
| [Level 1](../../design/DFDs/main-dfd-level1.png) | 6.0 now lists Add Location and Manage Own Clips. Its D1 flow includes teachers' own clips, and its D2 flow goes both ways, since teachers play their clips back |
| [Level 2, 6.0 Manage Level Content](../../design/DFDs/levels-dfd.png) | New 6.4 Manage Own Clips, with clip details to and from D1 and MP3s to and from D2. New 6.3 Add Location, which had been missing since #254 |
| [Level 2, 5.0 Class Management](../../design/DFDs/class-dfd.png) | Clip choices added to the two 5.4 Assign / Delete Hunts flows |
| [Level 2, 2.0 Play Game](../../design/DFDs/game-dfd.png) | 2.3 reads the hunt's clip choices from D1 and passes each round's clip to 2.4, which plays it from D2 |

The rest of this week's work also fits existing processes, except guest play (#304–#308). It adds a Guest external entity that the diagrams don't show yet:

1. **Class report (5.0 Class Management).** `GET /api/teacher/classes/{class_id}/report` and `.../report.csv` read the class's finished games from D1, like 5.10 View Hunt Completion. Skipping a clue in 2.0 Play Game now also saves its plays and photo attempts, so the report doesn't lose them.
2. **Teacher leaderboard (5.8 View Class Leaderboard).** Teachers now get the same rankings students see, through a teacher route that checks class ownership.
3. **Teacher signup (1.0 Authenticate User).** The create-account page sends teachers to the existing teacher signup, which only accepts emails an admin approved.
4. **Teachers' own clips (6.4 Manage Own Clips).** Teachers add, list, play and retire their own clips. Clip details go in D1 (`location_clips`) and the MP3s in D2 Clue Audio Files.
5. **Hunt clips (5.4 Assign Hunts and 2.0 Play Game).** A teacher can choose one of their own clips per room when assigning a hunt, saved in `hunt_clips`. A hunt game plays the chosen clip from D2, or the default clip if it was retired or its file is missing.
6. **Basic hunt building (5.4 Assign Hunts and 2.0 Play Game).** The building is saved on the assignment in D1, and 2.0 picks the starting and replacement rooms from that building.
7. **Admin deletion and profile edits (user management).** Admins delete other admins and their sessions (#300), and students update their own name and username in D1 (#302).
8. **Guest play (1.0 Authenticate User and 2.0 Play Game).** A guest signs in through 1.0 with a temporary session and plays through the existing 2.0 process. D1 stores the guest session and run (#304, #306). The fastest guest runs leaderboard reads finished guest runs from D1 and returns ranks and times to teachers and admins (#308).


## Collaboration process and next steps

Reviews caught:

- hardest levels that ranked how often a room was picked, not how hard it was (#280), fixed by counting only extra plays and wrong photos
- `clip_id` not checking that a clip belongs to the round's room (#286)
- retired clips staying in `hunt_clips` (#288), which #292 and #294 now leave out
- a clip row saved before its MP3, which could list a clip with no audio (#288), fixed before approval
- a new teacher seeing the previous teacher's private clip labels after a class is reassigned (#294), fixed with a clip ownership check and a reassignment test
- the teacher leaderboard not refreshing when the roster changes (#284), left for the Milestone 2 dashboard
- Basic hunts being forced into one building (#298): Gamu asked for an "any building" choice and for the list to only show buildings with 5 ready locations, and Ashish requested that the building be optional. Dan made **Any building** the default and filtered the list before approval.
- guest data piling up in the database (#304), left as a follow-up cleanup job


Merge conflicts this week:

- #284 conflicted with `main` after #279 merged, because both added a router line in the same spot in `main.py`. Keeping both lines fixed it.
- #298 broke backend startup after Ashish's clip PRs merged, and the assign hunt form had duplicate code. Dan fixed both.
- #308 conflicted with #300 in the admin dashboard. Madiba kept both the guest leaderboard and the admin deletion form.

Next steps: add a profile edit screen for #302; add a guest cleanup job; bring the #271 debrief screen into `main`; add the small DFD label updates for the class report, and add the Guest entity for guest play.
