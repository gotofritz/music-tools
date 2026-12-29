"""A grid of markers worked out from two bar times and a meter.

Pure: no I/O. Beats lie at equal steps from the first bar, both ways, over the
tune `[0, length)`; every `beats`-th is a bar, and every `phrase_every`-th bar
a phrase, counted from the first pick. Off beats lie halfway between beats.
Times are worked out from the first pick each time and rounded only at the
end, so a long tune does not drift.
"""

import math

#: The shortest bar a grid lays, in milliseconds.
SHORTEST_BAR_MS = 200


class BadGrid(ValueError):
    """A grid that cannot be laid as asked."""


def lay(
    *,
    first_ms: int,
    second_ms: int,
    bars: int,
    beats: int,
    offbeats: bool,
    phrase_every: int,
    length_ms: int,
) -> list[tuple[str, int]]:
    """Each `(kind, at_ms)` of the grid, in time order."""
    if bars < 1:
        raise BadGrid("bars between the two picks is a whole number from 1")
    if beats < 1:
        raise BadGrid("beats in a bar is a whole number from 1")
    first, second = sorted((first_ms, second_ms))
    bar = (second - first) / bars
    if bar < SHORTEST_BAR_MS:
        raise BadGrid(
            f"a bar that short is not a bar: keep it {SHORTEST_BAR_MS} ms or more"
        )
    beat = bar / beats
    grid: list[tuple[str, float]] = []
    for i in range(math.ceil(-first / beat), math.ceil((length_ms - first) / beat)):
        at = first + i * beat
        if i % beats:
            grid.append(("beat", at))
        elif phrase_every and (i // beats) % phrase_every == 0:
            grid.append(("phrase", at))
        else:
            grid.append(("bar", at))
        if offbeats and 0 <= at + beat / 2 < length_ms:
            grid.append(("offbeat", at + beat / 2))
    if offbeats and grid and grid[0][1] - beat / 2 >= 0:
        grid.insert(0, ("offbeat", grid[0][1] - beat / 2))  # before the first beat
    return [(kind, round(at)) for kind, at in grid]
