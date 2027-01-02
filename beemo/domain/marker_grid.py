"""Which markers a detection lays between two times.

Pure: no I/O. A bar on each downbeat; if asked, a beat on each other beat and
an off beat halfway between each two beats; and, if asked, every
`phrase_every`-th bar a phrase, counted from the first bar laid. Only what lies
from `from_ms` to `to_ms`, both included, is laid.
"""

from itertools import pairwise


def detected(
    *,
    beats_ms: list[int],
    downbeats_ms: list[int],
    from_ms: int,
    to_ms: int,
    beats: bool,
    offbeats: bool,
    phrase_every: int,
) -> list[tuple[str, int]]:
    """Each `(kind, at_ms)` to lay, in time order."""

    def inside(at: int) -> bool:
        return from_ms <= at <= to_ms

    downs = sorted(at for at in set(downbeats_ms) if inside(at))
    points: list[tuple[str, int]] = [
        ("phrase" if phrase_every and index % phrase_every == 0 else "bar", at)
        for index, at in enumerate(downs)
    ]
    if beats:
        every = sorted(set(beats_ms) | set(downbeats_ms))
        points += [("beat", at) for at in every if inside(at) and at not in downs]
        if offbeats:
            halves = (round((one + two) / 2) for one, two in pairwise(every))
            points += [("offbeat", at) for at in halves if inside(at)]
    return sorted(points, key=lambda point: point[1])
