"""Add demo teachers, classes, students, hunts and played games, so the app has data to look at.

Run it once while the app is running: docker compose exec -T backend python - < demo_seed.py
Every demo account uses the password below. Running it again adds nothing.
"""

import random
from datetime import datetime, timedelta, timezone

from badges import award_badges
from database import get_connection
from utils.passwords import hash_password
from utils.scoring import points_for_attempt, points_for_difficulty

PASSWORD = "DemoPass2026!"
ICON_PRICES = {"croissant_cutie": 50, "mac_the_macaron": 100, "speedy_escargot": 150}


def seed_demo(db):
    """Return False if the demo data is already there."""
    if db.execute("SELECT 1 FROM users WHERE email = 'claire.dubois@demo.lit'").fetchone():
        return False
    now = datetime.now(timezone.utc)
    rng = random.Random(499)  # Same data every time.
    password = hash_password(PASSWORD)
    admin = db.execute("SELECT id FROM users WHERE role = 'admin' ORDER BY username LIMIT 1").fetchone()
    locations = [row["id"] for row in db.execute(
        """SELECT DISTINCT l.id, l.building, l.room_number FROM locations l
        JOIN location_clues c ON c.location_id = l.id AND c.language_code = 'fr' AND c.base_game
        ORDER BY l.building, l.room_number""").fetchall()]

    def days_ago(days, hour=14):
        return (now - timedelta(days=days)).replace(hour=hour, minute=rng.randint(0, 59), second=0, microsecond=0)

    def user(username, first, last, role):
        email = f"{first}.{last}@demo.lit".lower()
        user_id = db.execute("""INSERT INTO users (email, username, password, first_name, last_name, role)
            VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""", (email, username, password, first, last, role)).fetchone()["id"]
        if role == "teacher":
            db.execute("INSERT INTO authorized_teacher_emails (email) VALUES (%s) ON CONFLICT DO NOTHING", (email,))
            db.execute("INSERT INTO teachers (user_id) VALUES (%s)", (user_id,))
        else:
            db.execute("INSERT INTO students (user_id) VALUES (%s)", (user_id,))
        return user_id

    def classroom(teacher, name):
        return db.execute("INSERT INTO classes (teacher_id, name, language_code) VALUES (%s, %s, 'fr') RETURNING id",
                          (teacher, name)).fetchone()["id"]

    def enroll(class_id, student, days, removed_days=None):
        db.execute("""INSERT INTO class_enrollments (class_id, student_id, enrolled_at, status, unenrolled_at)
            VALUES (%s, %s, %s, %s, %s)""", (class_id, student, days_ago(days),
                                             "unenrolled" if removed_days else "enrolled",
                                             days_ago(removed_days) if removed_days else None))

    def hunt(class_id, difficulty, due_in_days, assigned_days_ago, building=None):
        due = (now + timedelta(days=due_in_days)).date() if due_in_days is not None else None
        return db.execute("""INSERT INTO assigned_hunts (class_id, language_code, difficulty, due_date, assigned_at, building)
            VALUES (%s, 'fr', %s, %s, %s, %s) RETURNING id""",
                          (class_id, difficulty, due, days_ago(assigned_days_ago), building)).fetchone()["id"]

    def game(student, difficulty, minutes, played_days_ago, struggle=0.0, hunt_id=None, class_id=None, state="finished"):
        """struggle 0..1: higher means more replays, photo retries and skips."""
        start = days_ago(played_days_ago, hour=rng.randint(9, 17))
        end = start + timedelta(minutes=minutes, seconds=rng.randint(0, 59))
        spots = rng.sample(locations, 5)
        spare = [loc for loc in locations if loc not in spots]
        game_id = db.execute(
            """INSERT INTO game_sessions (student_id, language_code, difficulty, current_position, started_at,
                finished_at, quit_at, hunt_id, hunt_class_id, clue_started_at)
            VALUES (%s, 'fr', %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (student, difficulty, 5 if state == "finished" else 3, start, end if state == "finished" else None,
             end if state == "quit" else None, hunt_id, class_id, end)).fetchone()["id"]
        points = 0
        for position, location in enumerate(spots, start=1):
            found = state == "finished" or position < 3
            listens = 1 + sum(rng.random() < struggle for _ in range(4))
            attempts = 1 + sum(rng.random() < struggle * 0.7 for _ in range(3)) if found else 0
            skipped = [spare.pop()] if spare and rng.random() < struggle * 0.5 else []
            if found:
                points += points_for_attempt(points_for_difficulty(difficulty), attempts)
            db.execute(
                """INSERT INTO game_session_locations (game_session_id, position, location_id, attempts, found_at, listens,
                    skipped_location_ids, skipped_location_listens, skipped_location_attempts)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (game_id, position, location, attempts, end if found else None, listens, skipped,
                 [rng.randint(1, 4)] if skipped else [], [rng.randint(0, 2)] if skipped else []))
        db.execute("UPDATE game_sessions SET points = %s WHERE id = %s", (0 if state == "quit" else points, game_id))

    claire = user("mmedubois", "Claire", "Dubois", "teacher")
    marc = user("mtremblay", "Marc", "Tremblay", "teacher")
    sofia = user("srossi", "Sofia", "Rossi", "teacher")
    emma = user("emma.c", "Emma", "Chen", "student")
    sophie = user("sophiel", "Sophie", "Lambert", "student")
    liam = user("liampatel", "Liam", "Patel", "student")
    noah = user("noahk", "Noah", "Kim", "student")
    olivia = user("olivia_b", "Olivia", "Brown", "student")
    ava = user("avanguyen", "Ava", "Nguyen", "student")
    lucas = user("lucasm", "Lucas", "Martin", "student")
    mia = user("miagarcia", "Mia", "Garcia", "student")
    ethan = user("ethanw", "Ethan", "Wilson", "student")

    fren101 = classroom(claire, "FREN 101 - Section 001")
    fren102 = classroom(claire, "FREN 102 - Section 002")
    fren201 = classroom(marc, "FREN 201 - Conversation")
    fren100 = classroom(sofia, "FREN 100 - Fall 2026")
    for student in (emma, sophie, liam, noah, olivia, ava, mia):
        enroll(fren101, student, 40)
    enroll(fren101, lucas, 40, removed_days=10)  # Removed from the class; the report keeps his history.
    for class_id, student, days in [(fren102, liam, 30), (fren102, ethan, 30), (fren201, ethan, 35),
                                    (fren201, emma, 35), (fren201, sophie, 35), (fren100, olivia, 90),
                                    (fren100, noah, 90)]:
        enroll(class_id, student, days)

    basic_hunt = hunt(fren101, "basic", 7, 12)
    advanced_hunt = hunt(fren101, "advanced", 14, 5)
    hunt(fren101, "expert", None, 2)
    hunt(fren102, "basic", 10, 3, building="COM")
    expert_hunt = hunt(fren201, "expert", 3, 6)
    hunt(fren100, "basic", -60, 80)

    # Emma and Sophie are the class stars, Noah struggles, Ava hasn't played yet.
    for star, struggle in [(emma, 0.1), (sophie, 0.12)]:
        for difficulty, minutes, days in [("basic", 11, 30), ("basic", 8, 20), ("advanced", 14, 12), ("expert", 19, 4)]:
            game(star, difficulty, minutes, days, struggle)
        game(star, "basic", 7, 9, struggle, basic_hunt, fren101)
        game(star, "advanced", 12, 3, struggle, advanced_hunt, fren101)
        game(star, "expert", 17, 2, struggle, expert_hunt, fren201)
    for difficulty, minutes, days in [("basic", 13, 25), ("basic", 10, 15), ("advanced", 18, 6)]:
        game(liam, difficulty, minutes, days, 0.3)
    game(liam, "basic", 9, 8, 0.25, basic_hunt, fren101)
    for difficulty, minutes, days in [("basic", 24, 28), ("basic", 21, 14), ("advanced", 31, 5)]:
        game(noah, difficulty, minutes, days, 0.75)
    game(noah, "advanced", 9, 1, 0.8, state="quit")
    game(olivia, "basic", 15, 18, 0.4)
    game(olivia, "basic", 6, 0, 0.3, state="in progress")
    game(lucas, "basic", 12, 22, 0.3)
    game(lucas, "advanced", 20, 16, 0.45)
    game(mia, "basic", 10, 26, 0.2)
    game(mia, "advanced", 16, 19, 0.3)
    for difficulty, minutes, days in [("advanced", 13, 21), ("expert", 15, 11), ("expert", 14, 7)]:
        game(ethan, difficulty, minutes, days, 0.15)
    game(ethan, "expert", 12, 1, 0.1, expert_hunt, fren201)
    for student in (emma, sophie, liam, noah, olivia, lucas, mia, ethan):
        award_badges(db, student)

    for student, icons in [(emma, ["croissant_cutie", "mac_the_macaron"]), (sophie, ["mac_the_macaron"]),
                           (ethan, ["speedy_escargot"]), (liam, ["croissant_cutie"])]:
        for icon in icons:
            db.execute("INSERT INTO student_icons (student_id, icon_id, points_spent) VALUES (%s, %s, %s)",
                       (student, icon, ICON_PRICES[icon]))
        if student != liam:  # Liam bought an icon but never put it on.
            db.execute("UPDATE students SET equipped_icon_id = %s WHERE user_id = %s", (icons[0], student))

    # Archived: Mia (student), and Sofia (teacher) after her class was archived.
    db.execute("UPDATE classes SET archived_at = %s WHERE id = %s", (days_ago(8), fren100))
    db.execute("UPDATE users SET archived_at = %s, archived_by = %s WHERE id = ANY(%s)",
               (days_ago(6), admin["id"] if admin else None, [mia, sofia]))
    return True


if __name__ == "__main__":
    with get_connection() as connection:
        added = seed_demo(connection)
    if not added:
        print("The demo data is already there; nothing added.")
    else:
        print(f"Demo data added. Every demo account's password is {PASSWORD}")
        print("Teachers: claire.dubois@demo.lit, marc.tremblay@demo.lit")
        print("Students: emma.chen@demo.lit, sophie.lambert@demo.lit, noah.kim@demo.lit (and more)")
