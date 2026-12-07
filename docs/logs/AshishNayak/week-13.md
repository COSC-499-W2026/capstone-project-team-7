### Week 13: Ashish Nayak
Nov 30 to Dec 6

**Contents**

1. [Summary](#1-summary)
2. [PR #330: Class-only locations stay out of other games](#2-pr-330-class-only-locations-stay-out-of-other-games)
3. [PR #332: A teacher's new location is saved for their class only](#3-pr-332-a-teachers-new-location-is-saved-for-their-class-only)
4. [PR #334: Add-a-location form on the dashboard](#4-pr-334-add-a-location-form-on-the-dashboard)
5. [PR #342: Limit failed logins per email](#5-pr-342-limit-failed-logins-per-email)
6. [Reviews I gave](#6-reviews-i-gave)
7. [How this fits the overall system](#7-how-this-fits-the-overall-system)

---

## 1. Summary

Last week's limitation was that a teacher could not add a room, and any room added would have been public to every class. This week I made teacher-added rooms private to the class that added them (three PRs, in the order that keeps games working), and I added the login rate limit that was left on the security list (#342).

| PR | Issue | What it adds | Size | Reviewers | Status |
|---|---|---|---|---|---|
| [#330](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/330) | [#329](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/329) | A clue can be linked to a class, and every game and hunt query respects the link | 6 files, +135/−25 | Gamu, Dan | Merged Dec 5 |
| [#332](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/332) | [#331](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/331) | New teacher locations are saved for their class only; list and upload show shared plus own | 4 files, +74/−17 | Gamu, Dan | Merged Dec 5 |
| [#334](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/334) | [#333](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/333) | "Add a location" form in the Clue audio section | 6 files, +200/−5 | Gamu, Dan | Merged Dec 5 |
| [#342](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/342) | [#341](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/341) | 5 failed logins per email, then 429 for 15 minutes | 6 files, +276/−13 | Gamu, Dan | Merged Dec 6 |

I split the class-only work so nothing changes until the last PR: #330 adds the link but nothing sets it, so games behave as before; #332 starts setting it; #334 adds the screen.

**Claim labels.** *Observed* means I ran it or saw it. *Generated* means AI-written code that I reviewed.

Test results below are local runs on each branch (observed). I have not recorded the CI run links for this week.

---

## 2. PR #330: Class-only locations stay out of other games

Backend: `migrations/026_class_only_clues.sql` (new), `utils/ready_locations.py`, `game_session.py`, `hunt_assignment.py`

- [x] As part of #329, a class's own room must never appear in another class's game, so a hunt can use shared rooms plus its own class's, and a dashboard game shared rooms only. Therefore, a clue can have a `class_id`, `IN_CLASS_POOL` is the one SQL condition for the rule, and `ready_locations`, `create_game`, `skip_location` and the building check all use it.
- [x] Games started from a hunt save `hunt_class_id` next to `hunt_building`, so Skip still works after the teacher deletes the hunt.
- [x] Gamu approved and asked what actually makes a clue class-only. That is #332, so this PR is groundwork and nothing sets `class_id` yet. Dan also approved.
- [x] Problem found after opening: CI failed on the backend job. I first suspected my migration rename (`024` → `026`, to avoid a clash with another PR). By reproducing it in a scratch venv (observed), I found it was unrelated: the unpinned `opentelemetry-api` 1.46.0 was incompatible with `fastapi==0.142.2` (`get_logger()` TypeError). Main then pinned `opentelemetry-api<1.46`, and I merged main.
- [x] No temporary workaround: the link lives on the clue, not the room, so a room that already exists in the shared pool can't gain a private clue by accident. It is removed with its class, because setting it empty would quietly make the clue public.
- [x] Duplicate code check: the rule is written once in `IN_CLASS_POOL` and reused by four queries instead of four copies of the condition.


**Data receipts**

- [x] `location_clues.class_id` is a nullable foreign key with delete cascade: empty means the shared pool, and deleting a class removes only its own clues and keeps the room. The alternative was a flag on the location, which would let a private clue change a shared room.
- [x] Privacy: another class's rooms are excluded in the query itself, not filtered afterwards in Python.

**Tests**

- [x] Positive: `test_hunt_game_uses_its_class_only_locations_and_other_classes_cannot`, `test_skip_offers_its_own_class_only_location_even_after_the_hunt_is_deleted`; the existing ready-location and game tests pass unchanged.
- [x] Negative: `test_normal_game_never_picks_a_class_only_location`, `test_class_only_location_is_ready_for_its_own_class_only`, `test_skip_never_offers_another_class_only_location`, `test_deleting_a_class_removes_its_class_only_clues_but_keeps_the_location`.
- [x] These are integration tests (Postgres, the existing `game_db` fixture). Directory: `tests/backend/test_ready_locations.py` (5 new), `tests/backend/test_start_game_choices.py` (fake updated).
- [x] This PR did not break anything else (observed): `pytest tests/backend` 1095 passed, none skipped.
- [x] Limitation: a hunt still picks 5 random rooms, so a class's own room only plays when it is picked.

---

## 3. PR #332: A teacher's new location is saved for their class only

Backend: `location_creation.py`, `teacher_locations.py`. Docs: `README.md`

- [x] As part of #331, a teacher adds a room that only their class's hunts can use. Therefore, `POST /api/teacher/classes/{id}/locations` saves the class on the new clue, a clue added to an existing shared room is for the class only and leaves the room unchanged, and the location list and `class_location` (used by audio upload and own clips) show shared rooms plus the class's own.
- [x] Another class's room returns 404 "Location not found", the same as a room that does not exist.
- [x] Gamu requested changes: because of `PRIMARY KEY (location_id, language_code)`, if another class already added a room, this teacher gets 409 "This room already has a clue in this language" for a room they can't see. That is a real limitation I had listed only as a note. Therefore, I changed the message to say the room may belong to another class (`README.md` and the unit test updated), and the real fix is a follow-up issue, not this PR. Gamu then approved; Dan approved.
- [x] This work belongs in 6.3 Add Location in the Level 2 Manage Level Content DFD, as before. No new process or data store.

**Data receipts**

- [x] Access: only the class's own teacher can add, list or upload for a class-only room.
- [x] Privacy limitation (still true): the 409 tells a teacher a room exists in that language, though not whose it is.

**Tests**

- [x] Positive: `test_added_clue_belongs_to_the_class_it_was_added_for`, `test_class_only_location_is_playable_for_its_class_and_not_the_shared_pool`, `test_clue_added_to_a_shared_room_is_for_the_class_only`.
- [x] Negative: `test_other_classes_never_see_a_class_only_location`, `test_room_with_a_clue_in_the_language_is_a_conflict`, now also checking the new 409 message.
- [x] These are integration tests (Postgres). Directory: `tests/backend/test_location_creation.py`.
- [x] This PR did not break anything else (observed): `pytest tests/backend` 1099 passed with #330 applied. The existing location and clip tests pass unchanged.

---

## 4. PR #334: Add-a-location form on the dashboard

Frontend: `components/AddLocationForm.tsx` (new), `api/teacherLocations.ts`, `components/ClueAudioForm.tsx`. Docs: `README.md`

- [x] As part of #333, a teacher adds a room from the dashboard. Therefore, the form takes building, room, the number and description in the class's language, and coordinates. The button stays disabled until every field is filled, the form says the room is for this class only, and after an add the list reloads and the new room is selected for audio upload.
- [x] The list is reloaded, not appended, because a room that already existed may already have audio.
- [x] Dan found a real bug: the form could stay on "Adding location..." after the room was saved, and the audio dropdown did not refresh. Cause (observed by reading the code): the effect's cleanup set the `active` ref to false, and React Strict Mode runs that cleanup once right after mount, so the ref stayed false and every later response was ignored. Therefore, the effect now sets the ref to true on every setup, with a comment saying why (`AddLocationForm.tsx`).
- [x] Limitation: I did not add the Strict Mode test Dan asked for. The project has no jsdom or testing library (only `renderToStaticMarkup`), and he agreed not to add a dependency. So the fix is checked by reading and the existing tests, not by a test that fails without it. The same pattern is still in `OwnClipsForm.tsx:28`; I have not changed it, because it is outside this issue.
- [x] Gamu pointed out the "Clips are shared…" note under the audio form is false for class-only rooms. Therefore, the text now reads "Clips for shared locations are shared…, Clips for locations you added are only for this class", and `clueAudio.test.ts` and a code comment were updated to match.
- [x] The form is its own component because `ClueAudioForm` already holds the audio form (one component per file).
- [x] This work belongs in 6.3 Add Location. It only calls the #332 route.


**Tests**

- [x] Positive: `adds the location for the class, trimming the text and sending the coordinates as numbers`, `the Clue audio section includes the form`.
- [x] Negative: `the form asks for every field, limits the coordinates and says the location is for this class only`, `explains failures` (403, 404, 409, 422, 503), `network failures offer a friendly retry message`, `expired sessions return to login`, `the whole form is disabled when the dashboard is busy`.
- [x] These are unit tests in `tests/frontend/addLocation.test.ts`. Clicks and effects are not tested (no DOM library).
- [x] This PR did not break anything else (observed): `npm test` 310 passed; `tsc --noEmit` clean. After the review fixes I re-ran `clueAudio.test.ts` and updated its two text expectations.

---

## 5. PR #342: Limit failed logins per email

Backend: `migrations/027_login_failures.sql` (new), `utils/login_limit.py` (new), `auth.py`. Docs: `README.md`

- [x] As part of the security list, someone guessing a password must be slowed down. Therefore, 5 failed logins for an email within 15 minutes return 429 "Too many failed logins. Please try again in 15 minutes." with a `Retry-After` header, until the oldest failure is 15 minutes old.
- [x] Choice of limit: I judged 5 per 15 minutes by reasoning about a student mistyping versus a script. It is an assumption, not measured, and it is two constants in `login_limit.py`.
- [x] Wrong password and unknown email both count and both still return 401, so the limit doesn't show which emails have accounts. A limited email gets 429 even with the right password, and nothing is counted for the refused try.
- [x] Problem found while building (observed in a unit test): the project's `get_connection()` rolls back when an exception leaves the `with` block, so raising 401 inside it would undo the failure count. Therefore, the failure is recorded inside the block and the 401 is raised after it.
- [x] Problem found when merging main: the archived-account 403 from #327 and my success path touched the same lines. I kept the archived check inside the `else:` after the password check, so it is still only revealed for the right password, and `clear_failures` runs only for an allowed login.
- [x] Gamu and Dan approved. Gamu called out the 401-after-the-block point.
- [x] Small functions: `email_key`, `seconds_until_allowed`, `record_failure` and `clear_failures` are each a few lines. Limitation: `login` is now 45 lines (`auth.py:53-97`), longer than before; I did not split it because the rate limit, archived and session steps share one connection and transaction.
- [x] `login_limit.py` is a new `utils/` file because the rule (key, window, counts) is separate from the route.


**Data receipts**

- [x] Failures are stored as a `TIMESTAMPTZ[]` per email (max 5, enforced by a check), because the limit only needs the newest five times. The alternative was one row per attempt, which grows and needs cleanup.
- [x] The key is a SHA-256 of the trimmed, lower-cased email, so a password typed into the email box by mistake is never stored.
- [x] `record_failure` keeps only the newest 5 inside the window, so two parallel requests can't break the check, and removes rows whose failures have all expired.
- [x] Limitation: the limit is per email, not per address, so someone can deliberately lock out another person's email for 15 minutes. I accepted this because the 15-minute lockout is short and the email is not revealed.

**Tests**

- [x] Positive: `test_login_limit.py`: 4 failures then the right password logs in and resets the count; the limit is per email (spacing and case share a count, another email still works); after 16 minutes login works again.
- [x] Negative: 5 failures then 429 even with the right password, with `Retry-After` between 1 and 900 and no session; an unknown email is limited the same way; a database failure returns 503; no cookie is set for a refused try.
- [x] Unit tests (fake database): key normalisation, counting, clearing, 429 and 503. Integration tests (isolated Postgres schema): the limit, reset, per-email and expiry cases.
- [x] Directory: `tests/backend/test_login_limit.py` (new), `tests/backend/test_auth.py` (fake extended).
- [x] This PR did not break anything else (observed): `pytest tests/backend` 1103 passed, none skipped. I first ran the real-database tests before applying migration 027 locally and got 503s, so I ran `migrate.py` and re-ran.
- [x] Migration number: I checked the other open PRs and used 027 because 025 and 026 were taken. `migrate.py` applies by filename and gaps are fine (observed in its code).

---

## 6. Reviews I gave

| PR | Author | My review | Outcome |
|---|---|---|---|
| #321 Students sign up without a student number | Gamu | Number removed correctly and tests still pass | Approved, merged |
| #322 Add students by username | Gamu | Good change; README should also be updated | Approved, merged |
| #326 Admins archive a class | Gamu | Follow-up needed: block players from playing hunts of an archived class | Approved, merged |
| #327 Archive students and teachers | Gamu | Fits our plan; safe concurrency on the reads and writes | Approved, merged |
| #328 Admin roster of every class | Gamu | Only admins can see it and no sensitive data is leaked | Approved, merged |
| #336 Demo: usernames instead of student numbers | Gamu | Frontend now matches the backend | Approved, merged |
| #337 Demo: admin archiving, login and signup messages | Gamu | Errors reach admins; good use of helpers | Approved, merged |
| #346 Admin creates a class | Dan | First pass found that archived teachers could get new classes and the class list did not refresh; both were fixed before I approved | Approved, merged |
| #347 Admin lists and removes approved emails | Dan | Reused `require_admin` and locks well; no sensitive data leaked. Left as follow-ups: no confirmation before removing, and the UI doesn't say existing accounts stay | Approved, merged |
| #351 Admin report API | Madiba | Minimal and well tested; auth checked and no data leaked | Approved, merged |
| #353 Admin view-report button | Madiba | Matches the API; edge cases tested | Approved, merged |
| #355 Admin edits student and teacher accounts | Madiba | Edge cases and data passed back checked | Approved, merged |

Method: for each I read the diff and the tests and did not run the suite, because CI runs it.

---

## 7. How this fits the overall system

A teacher can now add a room from the dashboard (#334), it is saved for their class only (#332), and only that class's hunts can pick it, never dashboard games or other classes (#330). Separately, login is rate-limited per email (#342) without revealing which emails have accounts.


Limitations: only one clue per room and language across all classes (the 409), a chosen room only plays when a hunt picks it, the Add-a-location effect fix has no automated test, `OwnClipsForm.tsx` has the same Strict Mode pattern, and all results are local runs rather than recorded CI links. This is consistent with out plan so far, and changes will come during the break to add other features involving the clue plays and handling.