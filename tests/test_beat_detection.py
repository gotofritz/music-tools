"""Finding a set's beats and downbeats with beat-this, through a fake one."""

import json

import pytest

from beemo.db import repository as repo
from beemo.domain import beat_detection, media
from tests.conftest import DRILL_NOW


# @openspec bar-detection#installed
def test_available_with_the_binary_and_the_model_is_true(detector):
    assert beat_detection.available()


# @openspec bar-detection#not-installed
@pytest.mark.parametrize("missing", ["target/release/beat-this", "models/beat_this.onnx", ""])
def test_available_with_something_missing_is_false_and_names_make(
    detector, missing, tmp_path, monkeypatch
):
    if missing:
        (detector.home / missing).unlink()
    else:
        monkeypatch.setenv("BEEMO_BEAT_THIS", str(tmp_path / "nowhere"))

    assert not beat_detection.available()
    with pytest.raises(beat_detection.DetectorMissingError, match="make beat-this"):
        beat_detection.check()


def test_home_without_the_variable_is_under_local_share(home):
    assert beat_detection.home() == home / ".local/share/beemo/beat-this"


# @openspec bar-detection#old-setting
def test_home_reads_the_old_setting(home, monkeypatch):
    monkeypatch.setenv("MUSIC_TOOLS_BEAT_THIS", str(home / "old"))

    assert beat_detection.home() == home / "old"


# @openspec bar-detection#beats-and-downbeats
def test_detect_file_gives_beats_and_downbeats_in_ms(detector, tmp_path):
    audio = tmp_path / "tune.wav"
    audio.write_bytes(b"audio")

    found = beat_detection.detect_file(audio, cache=tmp_path / "cache")

    assert found.beats_ms == [500, 1000, 1500, 2000, 2500, 3000]
    assert found.downbeats_ms == [1000, 3000]


def test_detect_file_reads_one_object_per_beat_too(detector, tmp_path):
    detector.answer = {"beats": [{"time": 0.5, "downbeat": True}, {"time": 1.0, "downbeat": False}]}
    audio = tmp_path / "tune.wav"
    audio.write_bytes(b"audio")

    found = beat_detection.detect_file(audio, cache=tmp_path / "cache")

    assert (found.beats_ms, found.downbeats_ms) == ([500, 1000], [500])


# @openspec bar-detection#detector-fails
def test_detect_file_when_the_detector_fails_names_its_error(detector, tmp_path):
    detector.fail()
    audio = tmp_path / "tune.wav"
    audio.write_bytes(b"audio")

    with pytest.raises(beat_detection.DetectionFailedError, match="cannot decode the file"):
        beat_detection.detect_file(audio, cache=tmp_path / "cache")


def test_detect_file_with_an_answer_that_is_not_beats_is_refused(detector, tmp_path):
    (detector.home / "answer.json").write_text("nonsense")
    audio = tmp_path / "tune.wav"
    audio.write_bytes(b"audio")

    with pytest.raises(beat_detection.DetectionFailedError, match="not beats"):
        beat_detection.detect_file(audio, cache=tmp_path / "cache")


# @openspec bar-detection#again
def test_detect_file_twice_runs_the_detector_once(detector, tmp_path):
    audio = tmp_path / "tune.wav"
    audio.write_bytes(b"audio")

    beat_detection.detect_file(audio, cache=tmp_path / "cache")
    again = beat_detection.detect_file(audio, cache=tmp_path / "cache")

    assert detector.runs == 1
    assert again.downbeats_ms == [1000, 3000]


# @openspec bar-detection#muted-track-left-out
def test_heard_leaves_a_muted_track_out(conn, stems, tmp_path):
    from pydub import AudioSegment

    loud = beat_detection.heard(conn, group_id=stems, cache=tmp_path / "cache")
    bass, _ = repo.media_sources_in_group(conn, group_id=stems)
    media.describe(conn, source_id=bass.id, muted=True, now=DRILL_NOW)
    quiet = beat_detection.heard(conn, group_id=stems, cache=tmp_path / "cache")

    assert AudioSegment.from_file(loud).max > 0
    assert AudioSegment.from_file(quiet).max == 0  # only the silent drums are left


# @openspec bar-detection#track-changed
def test_detect_after_a_track_is_muted_runs_the_detector_again(conn, stems, detector, tmp_path):
    beat_detection.detect(conn, group_id=stems, cache=tmp_path / "cache")
    beat_detection.detect(conn, group_id=stems, cache=tmp_path / "cache")
    bass, _ = repo.media_sources_in_group(conn, group_id=stems)
    media.describe(conn, source_id=bass.id, muted=True, now=DRILL_NOW)
    beat_detection.detect(conn, group_id=stems, cache=tmp_path / "cache")

    assert detector.runs == 2


def test_the_cached_answer_is_json(detector, tmp_path):
    audio = tmp_path / "tune.wav"
    audio.write_bytes(b"audio")
    beat_detection.detect_file(audio, cache=tmp_path / "cache")

    (entry,) = (tmp_path / "cache").glob("*.json")
    assert json.loads(entry.read_text())["downbeats_ms"] == [1000, 3000]
