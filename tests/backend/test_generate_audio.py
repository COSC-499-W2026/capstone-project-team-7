import asyncio
import sys
from types import SimpleNamespace

import pytest

from difficulties import Difficulty
from utils import generate_audio
from utils.audio_storage import audio_filename, audio_path
from utils.seed_locations import LOCATIONS


def test_every_demo_location_gets_its_own_file():
    names = {audio_filename(location) for location in LOCATIONS}
    assert len(names) == len(LOCATIONS)


def test_generates_distinct_clips_with_each_levels_content(monkeypatch, tmp_path):
    monkeypatch.setenv("AUDIO_DIR", str(tmp_path))
    saved = {}

    async def save(text, path):
        assert path.parent.is_dir()
        saved[path.relative_to(tmp_path).as_posix()] = text

    monkeypatch.setattr(generate_audio, "make_audio", save)
    asyncio.run(generate_audio.generate_audio())
    assert len(saved) == len(LOCATIONS) * 3
    for location in LOCATIONS:
        number, _ = location["fr"]
        filename = audio_filename(location)
        assert saved[f"fr/{filename}"] == number
        assert saved[f"fr/advanced/{filename}"] == location["advanced"].format(number=number)
        assert number in saved[f"fr/advanced/{filename}"]
        assert saved[f"fr/expert/{filename}"] == location["expert"]
        assert number not in saved[f"fr/expert/{filename}"]
        assert location["room_number"] not in saved[f"fr/expert/{filename}"]
    assert len({text for path, text in saved.items() if path.startswith("fr/expert/")}) == len(LOCATIONS)


def test_generation_failure_is_reported(monkeypatch, tmp_path):
    monkeypatch.setenv("AUDIO_DIR", str(tmp_path))

    async def unavailable(text, path):
        raise RuntimeError("Speech service unavailable")

    monkeypatch.setattr(generate_audio, "make_audio", unavailable)
    with pytest.raises(RuntimeError, match="Speech service unavailable"):
        asyncio.run(generate_audio.generate_audio(LOCATIONS[:1]))


def test_skip_existing_keeps_clips_already_made(monkeypatch, tmp_path):
    monkeypatch.setenv("AUDIO_DIR", str(tmp_path))
    existing = audio_path("fr", LOCATIONS[0], Difficulty.ADVANCED)
    existing.parent.mkdir(parents=True)
    existing.write_bytes(b"old clip")
    saved = []

    async def save(text, path):
        saved.append(path)

    monkeypatch.setattr(generate_audio, "make_audio", save)
    asyncio.run(generate_audio.generate_audio(LOCATIONS, skip_existing=True))
    assert existing not in saved
    assert existing.read_bytes() == b"old clip"
    assert len(saved) == len(LOCATIONS) * 3 - 1


def test_without_skip_existing_every_clip_is_made_again(monkeypatch, tmp_path):
    monkeypatch.setenv("AUDIO_DIR", str(tmp_path))
    existing = audio_path("fr", LOCATIONS[0], Difficulty.BASIC)
    existing.parent.mkdir(parents=True)
    existing.write_bytes(b"old clip")
    saved = []

    async def save(text, path):
        saved.append(path)

    monkeypatch.setattr(generate_audio, "make_audio", save)
    asyncio.run(generate_audio.generate_audio(LOCATIONS))
    assert existing in saved


def fake_edge_tts(monkeypatch, fail):
    class Communicate:
        def __init__(self, text, voice):
            pass

        async def save(self, path):
            with open(path, "wb") as file:
                file.write(b"half a clip")
            if fail:
                raise ConnectionError("No internet")

    monkeypatch.setitem(sys.modules, "edge_tts", SimpleNamespace(Communicate=Communicate))


def test_finished_clip_is_saved_without_a_leftover_partial_file(monkeypatch, tmp_path):
    fake_edge_tts(monkeypatch, fail=False)
    clip = tmp_path / "COM-316.mp3"
    asyncio.run(generate_audio.make_audio("trois cent seize", clip))
    assert clip.read_bytes() == b"half a clip"
    assert list(tmp_path.iterdir()) == [clip]


def test_failed_clip_leaves_no_file_behind(monkeypatch, tmp_path):
    fake_edge_tts(monkeypatch, fail=True)
    with pytest.raises(ConnectionError):
        asyncio.run(generate_audio.make_audio("trois cent seize", tmp_path / "COM-316.mp3"))
    assert list(tmp_path.iterdir()) == []
