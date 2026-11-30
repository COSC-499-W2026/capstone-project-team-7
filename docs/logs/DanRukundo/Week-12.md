# Week 12 Individual Log for Dan Rukundo

Team 7 | Lost In Translation | November 23–29, 2026

This week I worked on Basic hunt assignments, admin account deletion, and student profile edits. Admin deletion and student profile edits merged into `main`. I updated the Basic hunt PR after teammate review.

## Optional building selection for Basic hunts

- I added a building choice to the teacher's hunt assignment form. After review, I made **Any building** the default and filtered the dropdown to buildings with at least five ready Basic locations in the class language. When a teacher selects a building, the game draws its five rooms from that building and keeps replacement rooms there if a student skips a clue.
- Merging the teacher audio clip changes broke backend startup and left duplicate code in the assignment form. I fixed the merge so the form submits one assignment with both the optional building and the teacher's clip choices. I also verified that the rebuilt Docker image started and served the API.
- I renamed the hunt migration to `023_hunt_building.sql` after guest gameplay took `022`. On a fresh PostgreSQL database, both migrations applied in order and a second run applied nothing. After the dropdown fix, 1,055 backend tests passed with 8 skipped, 286 frontend tests passed, and the frontend build passed. The dropdown regression test checks that a building with five ready rooms appears and one with four is excluded. [PR #298](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/298)

## Admin account deletion

- I added a section to the admin dashboard where admins can view and delete other admin accounts after confirming. Deleting an account also ends its sessions. The backend blocks self-deletion and protects the last admin, including when two admins try to delete each other at the same time.
- I added tests for successful deletion, role checks, database failures, and concurrent deletion. The team log records 974 backend tests passed with 8 skipped, 261 frontend tests passed, and a successful frontend build. [PR #300](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/300)

## Student profile edits

- I extended the student profile API so signed-in students can update their own first name, last name, or username. The API only accepts those fields and rejects the whole update if the username is already taken. The profile edit screen is still a follow-up.
- I added tests for partial profile updates, invalid fields, role checks, duplicate usernames, and database failures. The team log records 978 backend tests passed with 8 skipped and 258 frontend tests passed. [PR #302](https://github.com/COSC-499-W2026/capstone-project-team-7/pull/302)
