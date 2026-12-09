"""Make French demo audio for all difficulties: cd src/backend && python -m utils.generate_audio.

Needs internet (edge-tts uses an online speech service). The backend runs this on startup for any
missing clips. Files are saved in the audio folder (see audio_storage), which the backend plays to
students through the game API so the file names (which contain room numbers) stay hidden.
"""

import asyncio

from difficulties import Difficulty
from utils.audio_storage import audio_path
from utils.clue_text import clue_text
from utils.seed_locations import LOCATIONS

VOICE = "fr-FR-DeniseNeural"


async def make_audio(text, path):
    import edge_tts  # imported here so tests can run without it installed

    # Write beside the clip and rename when done, so a failure or a stopped container never leaves a
    # half-written file that the game would treat as a playable clip.
    partial = path.with_name(path.name + ".part")
    try:
        await edge_tts.Communicate(text, VOICE).save(str(partial))
        partial.replace(path)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise


async def generate_audio(locations=LOCATIONS, skip_existing=False):
    """Generate a separate clip for every demo location and difficulty; skip_existing keeps clips already made."""
    for location in locations:
        number_text, _ = location["fr"]
        scripts = {
            Difficulty.BASIC: clue_text(number_text, "", Difficulty.BASIC),
            Difficulty.ADVANCED: location["advanced"].format(number=number_text),
            Difficulty.EXPERT: clue_text("", location["expert"], Difficulty.EXPERT),
        }
        for difficulty, text in scripts.items():
            path = audio_path("fr", location, difficulty)
            if skip_existing and path.is_file():
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            await make_audio(text, path)
            print(f"Saved {path}")


if __name__ == "__main__":
    asyncio.run(generate_audio())
