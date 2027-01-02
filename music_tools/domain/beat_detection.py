"""A set's beats and downbeats, found in its audio by beat-this.

beat-this is the Rust port of the Beat This! model, installed beside the app by
`make beat-this`, the way ffmpeg is: a binary and its model in one folder. The
app runs it on the set as the player hears it and reads the JSON it prints.
Both the mix and the answer are render cache entries, keyed by content, so the
same set is detected once; the database never refers to either.

Nothing here writes a marker: `markers.detect` lays what this finds.
"""

import json
import os
import sqlite3
import subprocess
from pathlib import Path

from pydantic import BaseModel

from music_tools.db import repository as repo
from music_tools.domain import media, render
from music_tools.domain.drill_render import Member, render_timeline
from music_tools.domain.loopscript import Clip, Timeline

#: Bumped when reading the answer changes, so old cache entries stop matching.
_VERSION = 1


class DetectorMissingError(RuntimeError):
    """beat-this is not installed where the app looks for it."""


class DetectionFailedError(RuntimeError):
    """beat-this ran and failed, or answered with something that is not beats."""


class Detection(BaseModel):
    """Every beat's time, and which of them are downbeats, in ms from the start."""

    beats_ms: list[int]
    downbeats_ms: list[int]


def home() -> Path:
    """Where beat-this is: `MUSIC_TOOLS_BEAT_THIS`, or beside the app's data."""
    written = os.environ.get("MUSIC_TOOLS_BEAT_THIS")
    if written:
        return Path(written).expanduser()
    return Path.home() / ".local" / "share" / "music-tools" / "beat-this"


def _files() -> tuple[Path, Path, Path]:
    folder = home()
    models = folder / "models"
    return (
        folder / "target" / "release" / "beat-this",
        models / "beat_this.onnx",
        models / "mel_spectrogram.onnx",
    )


def available() -> bool:
    """Whether the binary and both models are there."""
    return all(path.is_file() for path in _files())


def check() -> None:
    """Raise `DetectorMissingError`, saying how to install it, unless it is there."""
    if not available():
        raise DetectorMissingError(
            f"beat-this is not installed in {home()}: run make beat-this (it needs Rust)"
        )


def heard(conn: sqlite3.Connection, *, group_id: int, cache: Path) -> Path:
    """The set as the player hears it, mixed to one cached wav.

    Every track that is not muted, at its gain and offset: a drill of one clip
    over the whole tune, which is exactly what the drill renderer mixes.
    """
    sources = repo.media_sources_in_group(conn, group_id=group_id)
    if not sources:
        raise DetectionFailedError("this set has no track to detect bars in")
    members = [
        Member(
            media.resolve_within_roots(source.path or ""),
            gain=source.gain,
            muted=source.muted,
            offset_ms=source.offset_ms,
        )
        for source in sources
    ]
    length = max(
        render.duration_seconds(member.path) + max(member.offset_ms, 0) / 1000 for member in members
    )
    timeline = Timeline(
        clips=[Clip(start=0.0, end=length, levels=(None,) * len(members))],
        tracks=tuple(str(index) for index in range(len(members))),
        speed=1.0,
    )
    return render_timeline(timeline, members=members, cache=cache)


def detect(conn: sqlite3.Connection, *, group_id: int, cache: Path | None = None) -> Detection:
    """The beats and downbeats of the set as heard."""
    check()
    folder = cache or render.cache_dir()
    return detect_file(heard(conn, group_id=group_id, cache=folder), cache=folder)


def detect_file(audio: Path, *, cache: Path) -> Detection:
    """The beats and downbeats in one file, from the cache if it was detected before."""
    check()
    binary, model, mel = _files()
    stamp = model.stat()
    key = render.cache_key(
        audio, op="beats", version=_VERSION, model=f"{stamp.st_size}:{stamp.st_mtime_ns}"
    )

    def produce(out: Path) -> None:
        try:
            answer = subprocess.run(
                [str(binary), str(audio), "--model", str(model), "--mel-model", str(mel)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        except subprocess.CalledProcessError as failed:
            lines = [line for line in (failed.stderr or "").splitlines() if line.strip()]
            raise DetectionFailedError(
                f"beat-this failed: {lines[-1] if lines else f'exit {failed.returncode}'}"
            ) from None
        out.write_text(_read(answer).model_dump_json())

    entry = render.cached(key, cache=cache, suffix=".json", produce=produce)
    return Detection.model_validate_json(entry.read_text())


def _read(answer: str) -> Detection:
    """beat-this's JSON: lists of seconds (1.0), or an object per beat (1.1)."""
    try:
        start = 0 if answer.startswith("{") else answer.index("\n{") + 1  # after the chatter
        parsed = json.loads(answer[start:])
        beats = parsed["beats"]
        if beats and isinstance(beats[0], dict):
            times = [float(beat["time"]) for beat in beats]
            downs = [float(beat["time"]) for beat in beats if beat.get("downbeat")]
        else:
            times = [float(beat) for beat in beats]
            downs = [float(beat) for beat in parsed.get("downbeats", [])]
    except ValueError, KeyError, TypeError, IndexError:
        raise DetectionFailedError("beat-this answered with something that is not beats") from None
    return Detection(
        beats_ms=[round(time * 1000) for time in times],
        downbeats_ms=[round(time * 1000) for time in downs],
    )
