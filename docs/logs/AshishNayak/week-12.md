### Week 12: Ashish Nayak
Nov 23 to Nov 29

**Contents**

1. [Summary](#1-summary)
2. [PR #286: Tables and storage for own clips](#2-pr-286-tables-and-storage-for-own-clips)
3. [PR #288: Teacher own clips API](#3-pr-288-teacher-own-clips-api)
4. [PR #290: My clips on the dashboard](#4-pr-290-my-clips-on-the-dashboard)
5. [PR #292: Clip choices when assigning a hunt](#5-pr-292-clip-choices-when-assigning-a-hunt)
6. [PR #294: Hunt games play the chosen clips](#6-pr-294-hunt-games-play-the-chosen-clips)
7. [PR #296: Clip choices in the hunt form](#7-pr-296-clip-choices-in-the-hunt-form)
8. [Reviews I gave](#8-reviews-i-gave)
9. [How this fits the overall system](#9-how-this-fits-the-overall-system)

---

## 1. Summary

Last week's limitation was that clips are shared by every class, so one teacher's upload replaced the clip for everyone. This week I designed and built per-class audio: teachers add private clips of their own and choose, per room, which clip an assigned hunt plays. The shared default clip is never replaced.

| PR | Issue | What it adds | Size | Reviewers | Status |
|---|---|---|---|---|---|
| [#286](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/286) | [#285](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/285) | Tables and file storage | 4 files, +206/−4 | Gamu, Dan | Merged Nov 28 |
| [#288](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/288) | [#287](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/287) | Add, list, play and retire own clips | 4 files, +398/−0 | Gamu, Dan | Merged Nov 28 |
| [#290](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/290) | [#289](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/289) | "My clips" dashboard section | 9 files, +330/−7 | Gamu, Dan | Merged Nov 28 |
| [#292](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/292) | [#291](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/291) | Clip choices on hunt assignment | 2 files, +213/−3 | Gamu, Dan | Merged Nov 28 |
| [#294](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/294) | [#293](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/293) | Hunt games play the chosen clips | 6 files, +236/−14 | Gamu, Dan | Merged Nov 28 |
| [#296](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/296) | [#295](https://github.com/COSC-499-W2026/capstone-project-team-7/issues/295) | Clip choices in the hunt form | 8 files, +178/−11 | Gamu, Dan | Merged Nov 29 |

I split the feature in this order so each PR could merge without breaking games: nothing reads the new tables until #288, and games don't change until #294.

All test results below are local runs on each branch on my machine.

**Claim labels.** *Observed* means I ran it or saw it. *Generated* means AI-written code that I reviewed.

---

## 2. PR #286: Tables and storage for own clips

Backend: `migrations/021_location_clips.sql` (new), `utils/audio_storage.py`

- [x] As part of #285 and teacher audio, a teacher needs to keep extra clips for a room without replacing the default. Therefore, I added `location_clips` and `hunt_clips`, a `clip_id` column on each game round, and `save_clip` for the files.
- [x] The safe temp-file write was inside `save_audio`. I moved it into `replace_file` so default and extra clips share it. `save_audio` behaves the same.
- [x] Gamu approved and pointed out that `game_session_locations.clip_id` only references the clip's id, so a round could point at another room's clip. `hunt_clips` already blocks this with a composite key. Not changed: the only code that sets it (#294) copies it from `hunt_clips`. Dan also approved.
- [x] No temporary workaround: default clips don't move and a null `clip_id` means default, so no data had to be migrated.
- [x] This work belongs in 6.0 Manage Level Content: clip details go in D1 and MP3s in D2 Clue Audio Files. I added these two flows to the Level 2 diagram as part of 6.4 Manage Own Clips.

**Data receipts**

- [x] A clip is a row (location, language, difficulty, label, description, owner, created and retired times) because it needs an owner and a lifetime, which a file name can't hold. The MP3 stays a file at `<language>/clips/<clip id>.mp3`. The alternative was storing the audio in the database, but playback already serves files.
- [x] The database rejects blank or untrimmed labels and descriptions, unknown difficulties and languages, a second choice for one hunt and room, and a hunt choosing another room's clip.
- [x] `clip_path` parses the id as a UUID, so a path like `../COM-316` can't be built.
- [x] Deleting a teacher sets the owner to null and keeps the clips, so hunts that chose them keep working. Clips are retired, not deleted.

**Tests**

- [x] Positive: `test_new_clip_gets_an_id_and_time_and_is_not_retired`, `test_hunt_saves_one_clip_choice_per_room`, `test_save_clip_writes_only_the_clip_file`.
- [x] Negative: `test_hunt_cannot_choose_another_rooms_clip`, `test_invalid_clip_is_rejected`, `test_failed_clip_save_keeps_the_existing_file_and_no_temp_file`, `test_clip_id_must_be_a_uuid_to_build_a_path`.
- [x] The schema tests are integration tests (Postgres). The storage tests are unit tests with a temp folder.
- [x] Directories: `tests/backend/test_location_clips_schema.py`, `tests/backend/test_audio_storage.py`.
- [x] This PR did not break anything else (observed): `pytest tests/backend` 966 passed, none skipped; `npm test` 238 passed.

---

## 3. PR #288: Teacher own clips API

Backend: `src/backend/teacher_clips.py` (new), `main.py`

- [x] As part of #287, a teacher needs to add a clip, check it and take it back. Therefore, I added POST, GET list, GET audio and DELETE routes under `/api/teacher/classes/{id}`.
- [x] The review by Dan identified that the row was inserted before the MP3 was saved, so a clip could be listed with no audio. Therefore, the file is now saved first and removed if the insert fails (`24385c6`). A crash between the two only leaves a file that's never listed.
- [x] Gamu approved and noted that retiring a clip leaves its `hunt_clips` rows. #292 and #294 filter retired clips out.
- [x] The PR contains small functions: `add_clip` is 13 lines, `own_clips` 13, `insert_clip` 12.
- [x] I checked for duplicate code: it reuses `class_location`, `class_language`, `read_audio` and `require_teacher` from the default upload.
- [x] It's a new `teacher_clips.py` because own clips have different rules (private, retired) from the shared default in `teacher_locations.py`.
- [x] This work belongs in 6.4 Manage Own Clips, a new process in the Level 2 Manage Level Content DFD.

**Data receipts**

- [x] Input: difficulty is the backend's enum, label 1–60 and description 1–300 characters after trimming, unknown parameters rejected, MP3 only, with the default upload's size limit. The language comes from the class, never from the request.
- [x] Access: only the owner can list, play or retire a clip. Another teacher's clip, a retired clip and an unknown id all return the same 404 "Clip not found", so nobody can tell whether someone else's clip exists.
- [x] Limitation: retiring can't be undone. The teacher has to upload the clip again.

**Tests**

- [x] Positive: `test_added_clip_is_saved_and_listed_with_its_label`, `test_teacher_plays_their_own_clip`, `test_retired_clip_is_hidden_but_kept`, `test_own_clips_show_in_every_class_of_the_same_language_only`.
- [x] Negative: `test_other_teachers_never_see_or_use_a_clip`, `test_invalid_clip_details_are_rejected_and_nothing_is_saved`, `test_non_mp3_is_rejected_and_nothing_is_saved`, `test_too_large_clip_is_rejected`, `test_missing_session_and_students_are_rejected`, `test_failed_insert_returns_503_and_leaves_no_file`, `test_failed_file_save_returns_503_and_leaves_no_clip`.
- [x] These are integration tests (Postgres and a temp audio folder).
- [x] Directory: `tests/backend/test_teacher_clips.py`.
- [x] This PR did not break anything else (observed): `pytest tests/backend` 994 passed before the review fix; `<count after the fix>`.

---

## 4. PR #290: My clips on the dashboard

Frontend: `components/OwnClips.tsx`, `components/OwnClipsForm.tsx`, `api/teacherClips.ts`, `utils/difficulties.ts` (all new)

- [x] As part of #289, a teacher needs to manage their clips without the API docs. Therefore, "My clips" lists, plays, retires and adds clips, and says they're private and don't replace the default.
- [x] This clears last week's follow-up: the difficulty list now lives in `utils/difficulties.ts`, used by `ClueAudioForm` here and by `AssignHuntForm` in #296.
- [x] The list and the add form are separate components, one per file. I checked for duplicate code: `OwnClipsForm` repeats the loading and error handling pattern of `ClueAudioForm`. I left it, since a shared hook would change forms outside this issue.
- [x] The 60 and 300 character limits are written in both the form and the backend. The backend is the one that enforces them.
- [x] Limitations: the screen is plain on purpose and will be redone in the Milestone 2 frontend. Retire has no "are you sure", because nothing is deleted.
- [x] Gamu and Dan approved. Gamu noted the plain screen is enough for the demo and can be made friendlier in Milestone 2.
- [x] This work belongs in 6.4 Manage Own Clips (the teacher's add, play and retire flow). It only calls the #288 routes.
- [ ] `<screenshot of My clips and the add form>`

**Tests**

- [x] Positive: `lists the teacher's own clips for the class`, `adds a clip with the file as the body and trimmed details in the query`, `retires a clip and builds its play link`.
- [x] Negative: `the form needs a label and a file before it can add a clip`, `explains failures` (403, 404, 413, 422, 503), `network failures offer a friendly retry message`, `expired sessions return to login`.
- [x] These are unit tests in `tests/frontend/ownClips.test.ts`. The project has no DOM testing library, so clicks aren't tested.
- [x] This PR did not break anything else (observed): `npm test` 254 passed; `npm run build` succeeds; the existing `clueAudio.test.ts` tests pass unchanged.

---

## 5. PR #292: Clip choices when assigning a hunt

Backend: `src/backend/hunt_assignment.py`

- [x] As part of #291, a teacher needs to pick which clip a room plays for one class's hunt. Therefore, assigning a hunt takes optional `clips`, and the hunt list returns them. Without `clips`, it works as before.
- [x] I put the choice on the hunt instead of building custom hunts (a hunt with its own rooms) first. It needs one small table and doesn't block on that work.
- [x] Limitation: hunts still pick 5 random rooms, so a chosen clip only plays if its room is picked.
- [x] No temporary workaround: the choices are saved in `hunt_clips` in the same transaction as the hunt.
- [x] It reuses `own_clips` from #288 to check every choice, so "usable clip" has one definition. `check_clip_choices` is 11 lines, `assign_hunt` 21.
- [x] Gamu and Dan approved. Gamu confirmed it covers the checks raised on #286: another teacher's clip, wrong room, wrong language or difficulty, and retired clips.
- [x] This work belongs in 5.4 Assign / Delete Hunts. Its flows in the Level 2 Class Management DFD now include the clip choices.

**Data receipts**

- [x] Input: at most 20 choices, one per room, unknown fields rejected. Each must be the teacher's own live clip for that room, language and difficulty.
- [x] Privacy: the 422 message is the same whether the clip is another teacher's, retired or missing.

**Tests**

- [x] Positive: `test_hunt_saves_and_lists_clip_choices`, `test_hunt_without_clip_choices_lists_none`.
- [x] Negative: `test_unusable_clip_is_rejected_and_nothing_is_saved`, `test_clip_for_a_different_room_is_rejected`, `test_invalid_clip_choices_are_rejected`, `test_one_bad_choice_rejects_the_whole_hunt`, `test_failed_clip_choice_save_keeps_no_hunt`.
- [x] These are integration tests (Postgres). Directory: `tests/backend/test_hunt_assignment.py`.
- [x] This PR did not break anything else (observed): `pytest tests/backend` 1004 passed, 8 skipped (they need `DATABASE_URL` and don't touch hunts or clips).

---

## 6. PR #294: Hunt games play the chosen clips

Backend: `utils/clip_audio.py` (new), `game_session.py`, `hunt_assignment.py`

- [x] As part of #293, students in a hunt need to hear their teacher's clip. Therefore, each round saves its clip when the game starts, and playback uses `resolve_clip_path`.
- [x] Saving it on the round means a later change doesn't affect a game in progress. A retired clip or missing file plays the default, so a student is never stuck without audio.
- [x] The review by Dan identified that after an admin reassigns a class, the new teacher could see the old teacher's private clip labels in the hunt list. Gamu agreed and suggested the fix. Therefore, the list only returns the requesting teacher's clips (`2cd6e0d`), with reassignment tests (`db63420`). Dan then approved. Old hunts still play the previous teacher's clip.
- [x] Students never see clip details: `clue_response` builds its fields by name.
- [x] Skip saves the hunt's choice for the replacement room, so the skipped room's clip doesn't carry over.
- [x] `resolve_clip_path` is 7 lines and `hunt_clip_ids` 11. `skip_location` is 44 lines; it was already long and this adds the clip lookup. Splitting it is a follow-up.
- [x] The fallback rule is in its own `utils/` file because it's about files, not routes.
- [x] This work belongs in 2.0 Play Game. In its Level 2 DFD, 2.3 now reads the hunt's clip choices from D1 and passes each round's clip to 2.4, which plays it from D2.

**Tests**

- [x] Positive: `test_hunt_game_saves_and_plays_the_chosen_clip`, `test_skip_onto_a_chosen_room_plays_its_clip`, `test_dashboard_game_plays_the_default_for_a_chosen_room`.
- [x] Negative: `test_clip_retired_during_the_game_plays_the_default`, `test_missing_clip_file_plays_the_default`, `test_clue_response_never_shows_clip_details`, `test_another_students_hunt_game_audio_is_not_found`, `test_reassigned_class_hides_previous_teachers_clips`.
- [x] These are integration tests. Directories: `tests/backend/test_hunt_clip_playback.py`, `tests/backend/test_hunt_assignment.py`.
- [x] This PR did not break anything else (observed): `pytest tests/backend` 1022 passed before the review fix; `<count after the fix>`. The existing clue audio and skip tests pass unchanged.

---

## 7. PR #296: Clip choices in the hunt form

Frontend: `components/HuntClipChoices.tsx` (new), `AssignHuntForm.tsx`, `api/assignHunt.ts`. Docs: `README.md`, `docs/design/location-clues.md`, `game-difficulties.md`

- [x] As part of #295, a teacher needs to make the choice in the dashboard. Therefore, the form shows a "Default clip or own clip" dropdown for each room where they have one at that difficulty, and the hunt list names the chosen clips.
- [x] Changing the difficulty clears the picks, so a Basic clip can't be sent with an Expert hunt. If clips fail to load, the hunt can still be assigned with default audio.
- [x] The choices are a separate component because `AssignHuntForm` is already long (136 lines).
- [x] Dan approved. Gamu approved and asked me to pull in the #294 privacy fix first, which I did. Gamu also suggested telling teachers a clip only plays if its room is picked, and reloading clips after one is added. Neither is done: a new clip shows in the hunt form after a page reload.
- [x] No temporary workaround: hunts without choices send the same request as before.
- [x] This work belongs in 5.4 Assign / Delete Hunts.
- [ ] `<screenshot of the hunt form with clip choices and the hunt list>`

**Tests**

- [x] Positive: `groups own clips by room for the chosen difficulty, sorted by room`, `only rooms set to an own clip are sent`, `assigning a hunt sends the clip choices`.
- [x] Negative: `no own clips for the difficulty shows no choices`, `a clip the hunt cannot use shows the server message`, `a bad due date still shows the due date message`.
- [x] These are unit tests in `tests/frontend/huntClipChoices.test.ts`. Not covered: clearing picks, the load error and the hunt list. `<I checked these by hand / not checked>`
- [x] This PR did not break anything else (observed): `npm test` 261 passed; `tsc --noEmit` clean.

---

## 8. Reviews I gave

| PR | Author | My review | Outcome |
|---|---|---|---|
| #275 Harder Polyglot badge | Gamu | Keeping the badge order in one place is good, and so is the new Polyglot rule | Approved, merged |
| #276 Teacher signup screen | Gamu | Small and reusable, with a friendly message when the email isn't approved | Approved, merged |
| #279 Class report, part 1 | Gamu | Good reusable helper | Approved, merged |
| #280 Hardest levels and CSV | Gamu | Total plays and attempts ranked how often a room was picked, not how hard it was | Changes requested, fixed, approved, merged |
| #282 Report screen | Gamu | Good work, with helpful screenshots | Approved, merged |
| #284 Teacher leaderboard | Gamu | It doesn't update when the roster changes. Not worth fixing now, since the page is redone in Milestone 2 | Approved, merged |
| #298 Single-building Basic hunts | Dan | A building shouldn't be required, so teachers keep flexibility when creating hunts. Migration `021` was taken, so use `022`. On re-review, noted `022` had since been taken too, which doesn't block since filenames are unique | Changes requested, fixed, approved, merged |
| #300 Admin deletes an admin | Dan | Good reuse, and it catches the edge case | Approved, merged |
| #302 Student edits name | Dan | Looks good; the frontend still needs to offer it | Approved, merged |
| #304 Guest gameplay | Madiba | Good work. A follow-up should clean up guest sessions and data, probably with a recurring job | Approved, merged |
| #306 Play as Guest screen | Madiba | Well structured. Guests can't reach badges or the store. I want to test it from my phone once it's on the dev server | Approved, merged |
| #308 Fastest guest runs | Madiba | Well done and well explained in the PR description | Approved, merged |

---

## 9. How this fits the overall system

A teacher can now add private clips for a room (#286, #288, #290) and choose them per class hunt (#292, #296), and students in that hunt hear them (#294). Games started from the dashboard, and rooms with no choice, play the default clip, so nothing changes for classes that don't use it. This replaces last week's limitation that clips were shared by every class.

**DFD changes** (`24ac374`). I patched the existing diagrams and added no new entities or data stores:

| Diagram | Change |
|---|---|
| Level 1 | 6.0 now lists Add Location and Manage Own Clips. Its D1 flow includes own audio clips, and its D2 flow goes both ways, since teachers play their clips back |
| Level 2, 6.0 Manage Level Content | New 6.4 Manage Own Clips, with clip details to and from D1 and MP3s to and from D2. New 6.3 Add Location, which was missing since last week's #254 |
| Level 2, 5.0 Class Management | Clip choices added to the two 5.4 flows |
| Level 2, 2.0 Play Game | Clip choices read from D1 into 2.3, and round clips passed to 2.4 |

Limitations: a chosen clip only plays when its room is among the hunt's 5 rooms, admins still can't manage default clips, and the six PRs were tested on their own branches.

Next week I plan to finish leftover tasks: the dashboard form for adding a location and showing teachers which rooms aren't ready, making audio management easier for teachers, etc.
