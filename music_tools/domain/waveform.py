"""Waveform peaks: what the player draws, computed once and cached.

A waveform is a few thousand min/max pairs, bucketed over the length of the
file, so the cost of drawing does not grow with the length of the tune and
the browser never decodes a file just to paint it. The reduction is plain
Python over pydub's raw samples: a 2000-bucket pass over a snippet does not
earn numpy.
"""

import json
from pathlib import Path

from pydub import AudioSegment
from pydub.exceptions import CouldntDecodeError

from music_tools.domain import render

Peak = tuple[float, float]

# How far past the decoded end a part may run: a header's length and the
# decoded frames can differ by a few milliseconds.
SLACK_S = 0.05


class BadPart(ValueError):
    """A part of a file that is empty, or not inside it."""


def peaks(
    path: Path,
    /,
    *,
    buckets: int,
    cache: Path,
    start: float | None = None,
    end: float | None = None,
) -> list[Peak]:
    """`buckets` (min, max) pairs in -1..1 over the whole file, or over the
    part from `start` to `end`, in seconds, when both are given.

    Mono and stereo give the same shape: a bucket spans a range of frames and
    takes the extremes of every channel in it. A bucket with no frames in it
    (a clip shorter than the bucket count) is flat.
    """
    part = None
    if start is not None or end is not None:
        if start is None or end is None or not 0 <= start < end:
            raise BadPart(f"{start} to {end} s is not a part of the file")
        part = (start, end)

    def produce(source: Path, out: Path) -> None:
        out.write_text(json.dumps(_reduce(source, buckets=buckets, part=part)))

    cached = render.render_or_hit(
        path,
        cache=cache,
        suffix=".json",
        produce=produce,
        op="peaks",
        buckets=buckets,
        **({} if part is None else {"start": part[0], "end": part[1]}),
    )
    return [(low, high) for low, high in json.loads(cached.read_text())]


def _reduce(
    path: Path, *, buckets: int, part: tuple[float, float] | None
) -> list[Peak]:
    try:
        audio = AudioSegment.from_file(path)
    except CouldntDecodeError:
        raise render.RenderError(f"{path}: could not be decoded") from None

    samples = audio.get_array_of_samples()
    channels = audio.channels
    frames = len(samples) // channels
    scale = float(1 << (8 * audio.sample_width - 1))
    first, count = 0, frames
    if part is not None:
        rate = audio.frame_rate
        if part[1] > frames / rate + SLACK_S:
            raise BadPart(
                f"{path}: {part[1]} s is past its end at {frames / rate:.3f} s"
            )
        first = round(part[0] * rate)
        count = max(0, min(frames, round(part[1] * rate)) - first)

    result: list[Peak] = []
    for bucket in range(buckets):
        start = (first + bucket * count // buckets) * channels
        end = (first + (bucket + 1) * count // buckets) * channels
        window = samples[start:end]
        if len(window) == 0:
            result.append((0.0, 0.0))
        else:
            result.append((min(window) / scale, max(window) / scale))
    return result
