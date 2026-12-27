"""A loop script's `Timeline`, mixed from a set's files into one wav.

Step 4 of docs/plans/11-loop-script.md. Each member is fetched at the loop's
speed and pitch through the render cache (`render.playable_audio`, the same
renders the player uses), cut into the timeline's clips at its own level and
shift, and the tracks are summed. The result is itself a cache entry, keyed by
every member's content, its mix, and the timeline, so the same script over
the same files is rendered once.

Everything is counted in sample frames, not milliseconds: a loop is hundreds
of clips end to end, and rounding each one to a millisecond would let the
pulse drift.
"""

import hashlib
import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pydub import AudioSegment

from music_tools.domain import render
from music_tools.domain.loopscript import Clip, Timeline

#: Every cut in and out is faded over this long, so it does not click. A cut
#: where the audio simply carries on at the same level is left alone.
FADE_MS = 5

#: Bumped when the rendering itself changes, so old entries stop matching.
_VERSION = 1


@dataclass(frozen=True)
class Member:
    """One track of the set, with the mix the strip has saved for it."""

    path: Path
    gain: float = 1.0
    muted: bool = False
    offset_ms: int = 0  # positive plays later


def render_timeline(
    timeline: Timeline,
    *,
    members: Sequence[Member],
    cache: Path,
    origin: float = 0.0,
) -> Path:
    """The loop as one cached wav.

    `members` are the set's tracks in the timeline's order. `origin` is where
    score time 0.0 falls in the files: the first marker's own timestamp when
    the score was built from a file that starts before it. A timeline's speed
    of None is taken as full speed; the caller decides what the exercise's own
    speed is and puts it on the timeline first.
    """
    if len(members) != len(timeline.tracks):
        raise ValueError(
            f"the timeline has {len(timeline.tracks)} tracks, but"
            f" {len(members)} files were given"
        )
    if not timeline.clips:
        raise ValueError("the timeline plays nothing, so there is nothing to render")
    speed = timeline.speed or 1.0
    key = _key(timeline, members, speed=speed, origin=origin)

    def produce(out: Path) -> None:
        sources = [
            AudioSegment.from_file(
                render.playable_audio(
                    member.path, speed=speed, semitones=timeline.pitch, cache=cache
                )
            )
            for member in members
        ]
        rate = sources[0].frame_rate
        channels = max(source.channels for source in sources)
        sources = [
            source.set_frame_rate(rate).set_channels(channels).set_sample_width(2)
            for source in sources
        ]
        tracks = [
            _track(timeline.clips, index, source, member, speed=speed, origin=origin)
            for index, (source, member) in enumerate(zip(sources, members, strict=True))
        ]
        mixed = tracks[0]
        for track in tracks[1:]:
            mixed = mixed.overlay(track)
        mixed.export(out, format="wav")

    return render.cached(key, cache=cache, suffix=".wav", produce=produce)


def _track(
    clips: list[Clip],
    index: int,
    source: AudioSegment,
    member: Member,
    *,
    speed: float,
    origin: float,
) -> AudioSegment:
    """One member's part of the loop: every clip, cut from its file, in order."""
    rate = source.frame_rate
    shift = member.offset_ms / 1000
    factors = [_factor(clip.levels[index], member) for clip in clips]
    pieces: list[bytes] = []
    elapsed = 0.0  # score seconds of output so far
    for position, (clip, factor) in enumerate(zip(clips, factors, strict=True)):
        first = round(elapsed / speed * rate)
        elapsed += clip.length
        frames = round(elapsed / speed * rate) - first
        if factor <= 0:
            pieces.append(_silence(source, frames).raw_data)
            continue
        start = round((origin + clip.start - shift) / speed * rate)
        piece = _frames(source, start, frames).apply_gain(20 * math.log10(factor))
        fade = min(FADE_MS, int(len(piece) / 2))
        before = clips[position - 1] if position else None
        after = clips[position + 1] if position + 1 < len(clips) else None
        if not _carries_on(before, clip, factors, position - 1, position):
            piece = piece.fade_in(fade)
        if not _carries_on(clip, after, factors, position, position + 1):
            piece = piece.fade_out(fade)
        pieces.append(piece.raw_data)
    return source._spawn(b"".join(pieces))


def _carries_on(
    first: Clip | None, second: Clip | None, factors: list[float], i: int, j: int
) -> bool:
    """Whether the audio runs straight from one clip into the next, unchanged."""
    if first is None or second is None:
        return False
    return math.isclose(first.end, second.start) and factors[i] == factors[j]


def _factor(level: float | None, member: Member) -> float:
    """The gain one clip plays a track at: None leaves the strip's mute in charge."""
    if level is None:
        return 0.0 if member.muted else member.gain
    return member.gain * level


def _frames(source: AudioSegment, start: int, count: int) -> AudioSegment:
    """`count` frames of `source` from `start`, silence wherever that is outside it."""
    total = int(source.frame_count())
    lead = max(0, -start)
    begin = max(0, start)
    end = min(total, start + count)
    middle = source.get_sample_slice(begin, end).raw_data if end > begin else b""
    tail = max(0, count - lead - len(middle) // source.frame_width)
    width = source.frame_width
    return source._spawn(b"\0" * (lead * width) + middle + b"\0" * (tail * width))


def _silence(source: AudioSegment, frames: int) -> AudioSegment:
    return source._spawn(b"\0" * (frames * source.frame_width))


def _key(
    timeline: Timeline, members: Sequence[Member], *, speed: float, origin: float
) -> str:
    """Every member's content and mix, and every clip: one name for the result."""
    wanted = {
        "version": _VERSION,
        "members": [
            render.cache_key(
                member.path,
                gain=member.gain,
                muted=member.muted,
                offset_ms=member.offset_ms,
            )
            for member in members
        ],
        "clips": [[clip.start, clip.end, list(clip.levels)] for clip in timeline.clips],
        "speed": speed,
        "pitch": timeline.pitch,
        "origin": origin,
        "engine": "rubberband" if render.has_rubberband() else "atempo",
    }
    return hashlib.sha256(json.dumps(wanted, sort_keys=True).encode()).hexdigest()
