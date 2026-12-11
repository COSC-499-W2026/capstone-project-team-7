"""Prepare the database when the backend starts: python startup.py.

Runs the migrations, then adds the demo locations with their GPS targets and the admin account
from ADMIN_EMAIL and ADMIN_PASSWORD, then makes any missing clue clips. Safe to run on every restart:
each step skips what exists.
"""

import asyncio
import os

import psycopg

from database import get_connection
from migrate import apply_migrations
from utils.generate_audio import generate_audio
from utils.seed_admin import seed_admin
from utils.seed_locations import LOCATIONS, seed_locations
from utils.seed_target_coordinates import seed_target_coordinates


def run_migrations():
    """Use a plain connection: migrate.py reads rows by position, get_connection returns dicts."""
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as connection:
        return apply_migrations(connection)


def seed_demo_data(connection):
    seed_locations(connection)
    seed_target_coordinates(connection, LOCATIONS)


def seed_admin_from_env(connection, environ=os.environ):
    """Return True if an admin was created; None when ADMIN_EMAIL or ADMIN_PASSWORD is blank."""
    email = environ.get("ADMIN_EMAIL", "").strip()
    password = environ.get("ADMIN_PASSWORD", "")
    if not email or not password:
        return None
    return seed_admin(connection, email, password)


def generate_missing_clips():
    """Needs internet; without it the app still starts, with only the clips already on disk."""
    try:
        asyncio.run(generate_audio(skip_existing=True))
    except Exception as error:
        print(f"Warning: could not make the missing clue clips ({error}). "
              "Levels without clips cannot start until this works.")
    else:
        print("Clue clips are ready.")


def main():
    applied = run_migrations()
    print("Applied migrations: " + ", ".join(applied) if applied else "Database is up to date.")
    with get_connection() as connection:
        seed_demo_data(connection)
        print("Demo locations are ready.")
        created = seed_admin_from_env(connection)
    if created is None:
        print("ADMIN_EMAIL or ADMIN_PASSWORD is blank; no admin account created.")
    else:
        print("Created the admin account." if created else "Admin already exists; nothing created.")
    generate_missing_clips()


if __name__ == "__main__":
    main()
