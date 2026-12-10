# Lost In Translation: how to run it

Lost In Translation is a language-learning scavenger hunt for UBC Okanagan students. A student hears a clue in
French, walks to that room on campus, and takes a photo of the room number. The app checks the photo and the
student's GPS location, then awards points, badges and a place on the leaderboard. Teachers create classes and
assign hunts, and an admin approves teachers.

Everything runs inside Docker, so you do not need to install Python, Node.js or a database.
(Developer notes are in `README-developers.md`.)

## 1. Install Docker Desktop (once)

1. Download Docker Desktop from https://www.docker.com/products/docker-desktop/ and install it.
   - **Windows:** if it asks to install or update WSL 2, say yes and restart the computer.
2. Open Docker Desktop and wait until it says **Engine running**. Keep it open while you use the app.

## 2. Extract the ZIP

Right-click `lost-in-translation.zip` and choose **Extract All** (Windows) or double-click it (Mac).
You get a folder called `lost-in-translation`. On Windows it is inside another `lost-in-translation` folder:
use the inner one, which has `README.md` and `compose.yaml` in it.

## 3. Open a terminal in that folder

- **Windows:** open the `lost-in-translation` folder in File Explorer, click the address bar, type `cmd`
  and press Enter.
- **Mac:** right-click the `lost-in-translation` folder in Finder and choose **New Terminal at Folder**.
  (If you don't see it, open Terminal, type `cd `, drag the folder into the window, and press Enter.)

Run every command below in this terminal.

## 4. Load the images (once, about 2 to 5 minutes)

```
docker load -i project-images.tar
```

It should end with three `Loaded image` lines.

## 5. Start the app

```
docker compose up -d
```

Wait about a minute, then open **http://localhost:5173** in Google Chrome.
If the page doesn't load yet, wait 30 seconds and refresh.

## 6. Try it

The settings file (`.env`) already has working demo values, so you don't need to change anything.

- **Admin:** log in with `admin@demo.lit` and password `adminDemo2026`. The admin can approve a teacher's email.
- **Teacher:** after the admin approves an email, sign up as a teacher with that email, create a class and
  assign a hunt.
- **Student:** sign up as a student, then start a game (Basic, Advanced or Expert) and play the clue.

**Optional: add demo data.** The app starts with only the admin account. To add demo teachers, classes,
students and played games (so the dashboards, reports and leaderboards have something to show), run this once
in the terminal from step 3, while the app is running:

```
docker compose exec -T backend python - < demo_seed.py
```

Running it again adds nothing. Every demo account's password is `DemoPass2026!`.

| Account | Role | What to look at |
|---|---|---|
| `claire.dubois@demo.lit` | Teacher | FREN 101 and FREN 102: class reports, hunts, leaderboard, CSV export |
| `marc.tremblay@demo.lit` | Teacher | FREN 201 - Conversation, with an Expert hunt |
| `emma.chen@demo.lit` | Student | A top student: finished hunts, badges, bought profile icons |
| `sophie.lambert@demo.lit` | Student | Another top student, in FREN 101 and FREN 201 |
| `liam.patel@demo.lit` | Student | An average student in FREN 101 and FREN 102 |
| `noah.kim@demo.lit` | Student | A struggling student: slow games, retries and a quit game |
| `olivia.brown@demo.lit` | Student | Has a game still in progress |
| `ava.nguyen@demo.lit` | Student | Enrolled but has not played yet |
| `ethan.wilson@demo.lit` | Student | Plays mostly Expert games |
| `lucas.martin@demo.lit` | Student | Removed from FREN 101; his past games still show in its report |
| `mia.garcia@demo.lit` | Student | Archived by the admin, so she cannot log in |
| `sofia.rossi@demo.lit` | Teacher | Archived with her class (FREN 100), so she cannot log in |

The admin (`admin@demo.lit`) can see and manage all of these accounts and classes.

**Playing away from campus:** the game checks that you are standing at the room. To pretend you are in
The Commons, open Chrome's DevTools (F12, or Cmd+Option+I on Mac), click the three dots, then **More tools**,
then **Sensors**, and set **Location** to a custom location: latitude `49.94072817380431`, longitude `-119.39550274685362`.
Allow location and camera access when Chrome asks.

The first photo check takes up to a minute while the text reader loads. Later checks are quick.

## 7. Stop, restart and reset

| What | Command |
|---|---|
| Stop the app (your data is kept) | `docker compose down` |
| Start it again | `docker compose up -d` |
| Start over with an empty database | `docker compose down -v`, then `docker compose up -d` |

Password reset emails are not sent in this demo copy, because sending them needs a Gmail account in `.env`.

## Troubleshooting

| Problem | What to do |
|---|---|
| `Cannot connect to the Docker daemon` or `docker: command not found` | Open Docker Desktop and wait for **Engine running**, then try again. |
| `port is already allocated` | Another program is using port 5173, 8000 or 5432. Close it, or restart the computer, then run `docker compose up -d` again. |
| `pull access denied` or it starts building | The images were not loaded. Run step 4 first. (With internet it can also build them itself, which takes 10 to 20 minutes.) |
| The page shows an error or won't load | Wait a minute and refresh. Still broken? Run `docker compose logs backend` and send us the last lines. |
| `dependency failed to start` | Run `docker compose up -d` again. The first start can be slow. |
| The camera doesn't open | Use Chrome at `http://localhost:5173` exactly, and allow camera access. |
| Warning that the image's platform doesn't match | The images were built for a different kind of computer. They usually still run, just more slowly. |
