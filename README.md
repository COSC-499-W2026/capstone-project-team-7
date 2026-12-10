# Lost In Translation!

[Team Contract](docs/contract/499_team7_contract.pdf)

A web-based scavenger hunt for beginner language students at UBC Okanagan. Players listen to audio clues in the language they are learning, walk to rooms on campus, and prove they found the right one with GPS and a photo of the room number.

## Contents

- [Overview](#overview)
- [How the game works](#how-the-game-works)
- [User roles](#user-roles)
- [Tech stack](#tech-stack)
- [System architecture](#system-architecture)
- [Run with Docker](#run-with-docker)
- [Run without Docker (development)](#run-without-docker-development)
- [Deployment notes](#deployment-notes)
- [Testing](#testing)
- [Project structure](#project-structure)
- [More documentation](#more-documentation)
- [Design assets](#design-assets)
- [Team](#team)

## Overview

Lost In Translation! aims to make language practice more interactive and contextual by moving listening and vocabulary exercises beyond screen-based quizzes. Students practice recognizing numbers and simple location descriptions in a real place, under mild time pressure.

The game is designed for six languages: Chinese, French, German, Japanese, Korean and Spanish. Teachers choose the language of their class. The demo data that ships with the project is **French only**.

Main features:

- Student, teacher and admin accounts, with classes joined by a code
- Language and difficulty selection (Basic, Advanced, Expert)
- Audio clues, GPS location checks, and room-number recognition from a photo
- Points, badges, profile icons bought with points, and class leaderboards
- Teacher dashboards: classes, rosters, assigned hunts with due dates, and class reports
- Teachers can add their own locations and audio clips
- Guest play without an account, with a fastest-runs board
- Save a game and resume it later, skip a location, and a stopwatch during the game
- Student progress details: finished games, fastest and slowest games, and the locations that took the most listens

## How the game works

A student starts a game by choosing a language and a difficulty level.

| Level | What the clue says | Points for a correct photo (1st / 2nd / 3rd or later attempt) |
|---|---|---|
| Basic | Only the room number, spoken | 10 / 6 / 3 |
| Advanced | Directions followed by the room number | 20 / 12 / 6 |
| Expert | A description or small puzzle, with no number | 30 / 18 / 9 |

1. The game picks **5 random locations** from the pool of ready locations. A location is ready when it has a clue in the chosen language, a GPS target, and an audio clip for the chosen level.
2. The student listens to the clue (as many times as needed) and walks to the room. The app counts how often each clue is played.
3. When the student submits an answer, the **GPS check** makes sure the phone is within the arrival radius of the room (50 metres in the demo data).
4. The student takes a **photo of the room number**. PaddleOCR reads the building and room (for example `COM 316`) and compares it with the target. A correct match awards points; an unreadable or wrong photo awards none and can be retried.
5. After five minutes on one clue, a hint says whether the student is close or too far.
6. A student can **skip** a location (it is swapped for another ready one), **save** the game to resume later, or **quit** it (quitting resets that game's points to zero).
7. After the fifth correct answer the game finishes and shows the total points and time.

Points feed badges (a first-hunt badge, one per difficulty, and a master badge per language, plus a badge for playing every level in every language), the class leaderboard, and the store where profile icons are bought.

A hunt can be **assigned by a teacher** to a class with an optional due date, and for Basic hunts limited to one building that has at least five ready locations. The demo data has seven rooms in The Commons for this.

## User roles

- **Students** play games, join classes with a code, and see their progress, badges, leaderboard rank and store.
- **Teachers** create classes, manage rosters, assign hunts, add locations and audio, and see class reports. A teacher's email must be approved by an admin before the teacher can sign up.
- **Administrators** create other admins, approve teacher emails, edit accounts, reassign classes, and archive or un-archive students, teachers and classes instead of deleting them, so teachers keep past progress.
- **Guests** play a game without an account. They cannot earn badges or join classes.

A typical demo path: log in as the admin, approve a teacher email, sign up as that teacher, create a class, sign up as a student and join with the class code, then assign and play a hunt.

## Tech stack

| Area | Technology |
|---|---|
| Frontend | React, TypeScript, Vite (`src/frontend`) |
| Backend | Python, FastAPI (`src/backend`) |
| Database | PostgreSQL 17, versioned SQL migrations (`src/backend/migrations`) |
| Authentication | Backend-managed: bcrypt password hashes and cookie sessions stored in PostgreSQL |
| Room-number recognition | PaddleOCR, running inside the backend |
| Containers | Docker and Docker Compose |
| Frontend tests | Vitest, React Testing Library |
| Backend tests | Pytest |
| CI | GitHub Actions (`.github/workflows/ci.yml`) |

## System architecture

[View the system architecture diagram](docs/design/system_architecture.png).

The diagram shows the architecture for **Lost In Translation**, hosted on UBC servers. Students, teachers, and administrators access the application through a web browser on mobile or desktop devices over HTTPS.

- **Frontend (React + TypeScript):** Provides authentication screens, the game interface with maps, audio, and camera access, teacher and administrator dashboards, profiles, rewards, leaderboard, and progress views.
- **Backend (Python + FastAPI):** Provides a REST API and handles authentication, game sessions, GPS validation, room-number recognition, audio, class and account management, points, badges, rewards, debrief, and progress. Authentication uses session cookies, with sessions and bcrypt password hashes stored in PostgreSQL and role checks on protected routes. Room numbers are read with PaddleOCR, which runs inside the backend.
- **Data layer:** Uses PostgreSQL for users, classes, game sessions, progress, locations, clues, and rewards. Clue audio is stored as files alongside the backend.
- **External services:** Gmail SMTP sends password reset emails.

The frontend sends game actions and user input to the backend, which reads and saves data and returns results to the interface. The diagram shows the intended system, so some parts are still being built. See [database setup and design](docs/design/database.md) for migrations and integration tests.

### Level 0 DFD

The Level 0 DFD provides a high-level overview of the system. It shows the system as a single process and focuses on the main external entities that interact with it and the data exchanged between them.

[View the Level 0 DFD](./docs/design/DFDs/dfd-level0.png)

### Level 1 DFD

The Level 1 DFD breaks the main system process into its major functional areas, and shows the data they exchange with users, external systems, data stores, and each other.

[View the Level 1 DFD](./docs/design/DFDs/main-dfd-level1.png)

### Level 2 DFDs

The larger Level 1 processes are broken down further in their own diagrams:

- **1.0 Authenticate User**: Accounts, login, sessions, and password resets. [Authentication DFD](./docs/design/DFDs/auth-dfd.png)
- **2.0 Play Game**: Starting a game, clues and audio, GPS and photo checks, and points. [Game DFD](./docs/design/DFDs/game-dfd.png)
- **5.0 Class Management**: Classes, rosters, joining by code, and assigned hunts. [Class DFD](./docs/design/DFDs/class-dfd.png)
- **6.0 Manage Level Content**: Adding locations and audio. [Levels DFD](./docs/design/DFDs/levels-dfd.png)
- **7.0 User Management**: Approving teacher emails and managing accounts and classes. [User DFD](./docs/design/DFDs/user-dfd.png)

## Run with Docker

This is the fastest way to run everything: the database, the backend and the frontend, with no other setup.

**1. Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/)** (Mac or Windows).

**2. Get the code and copy the settings file.** From the repository root:

| | Command |
|---|---|
| Mac / Linux | `cp .env.example .env` |
| Windows, Command Prompt | `copy .env.example .env` |
| Windows, PowerShell | `Copy-Item .env.example .env` |

**3. Start it:**

```sh
docker compose up --build
```

**4. Open http://localhost:5173** once the backend log shows it is running. The API docs are at http://localhost:8000/docs.

The first start takes several minutes because the backend image installs the OCR packages. Later starts are quick.

### What goes in `.env`

The defaults in `.env.example` work as they are for a local demo. You only need to change a value if it says so here.

| Setting | What it does | Change it? |
|---|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Database name, user and password used the first time the database is created | Only for shared use. On an existing database volume, changing the password here does not change the stored one. |
| `POSTGRES_PORT` | The database port on your computer | Only if 5432 is already used |
| `DATABASE_URL` | How Python tools outside Docker reach the database. Keep it in sync with the three lines above. | Docker ignores it; compose builds its own |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | The admin account made on startup if no admin exists. Default login: `admin@demo.lit` / `adminDemo2026`. Leave either blank to skip. The password can be at most 72 bytes. | Yes, before any shared use |
| `SMTP_USERNAME`, `SMTP_APP_PASSWORD` | A Gmail account and App Password, used only to send password reset emails | Leave blank unless you test resets |
| `FRONTEND_URL` | The address used in reset-email links | Only when not on localhost |
| `AUDIO_DIR` | Folder for clue audio. Blank means `src/backend/audio`. | No |

### What happens on every start

The backend runs `src/backend/startup.py` before the API starts. It applies the database migrations, adds the 11 demo locations with their GPS targets, creates the admin account, and makes any missing clue clips. Running it again changes nothing, so restarting does not duplicate data or remake clips.

### First start needs internet

- **Advanced and Expert clips** are made on the first start with `edge-tts`, an online speech service, and saved in `src/backend/audio` so they are not made again. Basic clips are in the repository. Without internet the app still starts, a warning appears in the backend logs, and only Basic works. Restart the containers with internet to make the rest.
- **The first photo check** downloads the OCR models once.

### Playing away from campus

The GPS check compares the phone's location with the room. Away from campus, fake the location in Chrome: open DevTools, then More tools, then Sensors, and set a custom location of `49.94072817380431, -119.39550274685362`, which is The Commons (all COM rooms use it). The room-number check needs a photo that shows the room number, for example `COM 316`. Camera and location access work on `localhost`.

### Stopping and starting again

- `docker compose down` stops everything and keeps the data.
- `docker compose down -v` also deletes the database, so the next start begins from an empty one.
- Port already in use: stop whatever uses 5173, 8000 or 5432, or change `POSTGRES_PORT` for the database.
- After changing frontend dependencies: `docker compose run --rm frontend npm ci`, then `docker compose up --build`.

## Run without Docker (development)

Use this to work on the code with automatic reloads. You need Python 3.12 or 3.13, Node.js 22.12 or newer, and Docker Desktop for the database.

**Database and backend**, from the repository root:

```sh
cp .env.example .env
docker compose up -d --wait db
python3 -m venv .venv
source .venv/bin/activate
pip install -r src/backend/requirements.txt
pip install -r src/backend/requirements-ocr.txt   # needed for the photo check
cd src/backend
python startup.py                                  # migrations, demo data, admin, clips
uvicorn main:app --reload
```

On Windows use `.venv\Scripts\activate` in place of `source .venv/bin/activate`. The backend is at http://localhost:8000, with docs at http://localhost:8000/docs and a database check at `GET /api/health/db`.

**Frontend**, in a second terminal:

```sh
cd src/frontend
npm ci
npm run dev
```

Open http://localhost:5173. Vite sends `/api` requests to http://localhost:8000.

Useful commands:

```sh
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'   # PostgreSQL shell
python src/backend/migrate.py                                                # apply migrations only
```

Room-number recognition uses PaddleOCR, which needs the extra requirements above and downloads its model weights on first use. See [the API reference](docs/api-reference.md#room-number-ocr) for what it accepts.

## Deployment notes

The repository contains a development setup (`compose.yaml`). Before running it anywhere other than a personal computer:

- Change `POSTGRES_PASSWORD`, `ADMIN_EMAIL` and `ADMIN_PASSWORD`, and never commit `.env`.
- Serve the site over **HTTPS**. Camera and location access need HTTPS (or `localhost`), and the login cookie is a Secure cookie.
- Set `FRONTEND_URL` to the public address and fill in the Gmail App Password settings if password reset emails are needed.
- Keep `src/backend/audio` on persistent storage, and back up the `postgres_data` volume.
- The frontend has a production image (`docker build --target production -t lost-in-translation-frontend src/frontend`), but its `nginx.conf` returns 503 for `/api` until a proxy to the backend is added there. The Compose setup runs the Vite development server instead.

## Testing

```sh
python -m pytest tests/backend            # backend
cd src/frontend && npm test               # frontend
```

- Backend tests use Pytest and fake the database where they can. Tests that need a real database use temporary schemas and run when `TEST_DATABASE_URL` is set; otherwise they skip.
- Frontend tests use Vitest and React Testing Library.
- Each requirement has a positive and a negative test case. The requirements and test cases are in [the project proposal](docs/Proposal/499%20-%20Team%207%20Project%20Proposal%20-%20Revised.md).
- GitHub Actions runs both suites on pull requests to `main`.
- OCR unit tests use fake predictions, not real photos.

## Project structure

```
src/
  backend/                 FastAPI app, one module per feature
    main.py                app and router setup
    startup.py             migrations, demo data, admin and clips on start
    migrate.py             applies migrations
    migrations/            numbered SQL files
    utils/                 shared code: OCR, scoring, seeding, audio, passwords
    audio/                 clue clips: <language>/<building>-<room>.mp3
  frontend/
    src/pages/             full screens (login, student, teacher, admin, game)
    src/components/        one component per file
    src/api/               calls to the backend
tests/
  backend/                 Pytest
  frontend/                Vitest
docs/
  api-reference.md         every route and feature in detail
  design/                  database, DFDs, architecture, mockups, design notes
  Proposal/                requirements and test cases
compose.yaml               database, backend and frontend
.env.example               settings template
```

## More documentation

- [API and backend reference](docs/api-reference.md): every endpoint, its errors and its tests
- [Database setup and design](docs/design/database.md) and [the schema plan](docs/design/database-schema-plan.md)
- [Game difficulties](docs/design/game-difficulties.md), [location clues](docs/design/location-clues.md) and [GPS location](docs/design/gps-location.md)
- [Project proposal](docs/Proposal/499%20-%20Team%207%20Project%20Proposal%20-%20Revised.md)

## Design assets

The badges, profile icons and mockups are original art made with Claude (an AI assistant by Anthropic), based on our team's ideas and feedback. No icon libraries, clip art or outside images were used, and all fonts are from Google Fonts under the SIL Open Font License. See [design assets](docs/design/design-assets.md) for where each asset came from and its license.

## Team

**Team 7**
- Gamuchirai Mhere
- Madiba Burks Magara
- Ashish Nayak
- Dan Rukundo
