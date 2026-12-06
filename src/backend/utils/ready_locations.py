"""Locations a game can use: a clue in its language, a GPS target, and a clip for its difficulty."""

from utils.audio_storage import audio_path

# A game sees the shared pool plus its own class's clues; a game with no class sees only the shared pool.
IN_CLASS_POOL = "(location_clues.class_id IS NULL OR location_clues.class_id = %s)"


def ready_location_ids(connection, language_code, difficulty, building=None, class_id=None):
    """Ids of the locations a game in this language and difficulty can play from start to finish."""
    return [location["id"] for location in ready_locations(connection, language_code, difficulty, building, class_id)]


def ready_locations(connection, language_code, difficulty, building=None, class_id=None):
    """Locations with a GPS target and playable default clue audio; class_id adds that class's own."""
    locations = connection.execute(
        """SELECT locations.id, locations.building, locations.room_number FROM locations
        JOIN location_clues ON location_clues.location_id = locations.id
        WHERE location_clues.language_code = %s AND locations.latitude IS NOT NULL AND """ + IN_CLASS_POOL,
        (language_code, class_id),
    ).fetchall()
    # Clips are files, not rows, so they are checked on disk.
    return [location for location in locations
            if (building is None or location["building"] == building)
            and audio_path(language_code, location, difficulty).is_file()]
