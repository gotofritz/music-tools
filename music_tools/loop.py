"""Transcribe! markers read into a `Score`: bars, beats and cues, in seconds.

This was the `loop` command, which built rhythm-training tracks from a YAML
file of patterns and drills. Loop scripts replaced it
(docs/plans/11-loop-script.md): `practice loop` and the loops page compile a
script against the `Score` read here. What remains is the reading, which
`domain/loopscript` and `domain/loops` build on, and a stub that points
anyone still typing `uv run loop` at the new command.
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import click

MARKER_PATTERN = re.compile(r'^(\d{1,2}:\d{2}:\d{2}\.\d+) Marker \((.*?)\): "(.*?)"')
# the word in brackets is the colour of the block, its text is on the
# lines that follow, up to a blank line or the next timestamp
TEXTBLOCK_PATTERN = re.compile(r"^(\d{1,2}:\d{2}:\d{2}\.\d+) Textblock \((.*?)\):")
TIMESTAMPED = re.compile(r"^\d{1,2}:\d{2}:\d{2}\.\d+ ")

# the one reserved name, so that a span can always reach the end of the score
SCORE_END = "end"

# the marker types Transcribe! uses to open a new bar
BAR_TYPES = {"section", "measure"}

# and the ones that subdivide the bar they are in. "auto" is what Transcribe!
# writes for beats it worked out itself rather than ones tapped in by hand,
# and anything containing "beat" covers plain "beat" as well as "t beat"
BEAT_TYPES = {"beat", "auto"}

BAR_INDEX = re.compile(r"^(\d+)$")
BEAT_INDEX = re.compile(r"^(\d+)\.(\d+)$")

EPSILON = 1e-6


@dataclass
class Beat:
    """One beat, in seconds from the start of the audio."""

    label: str
    start: float
    end: float = 0.0
    raw: float = 0.0  # timestamp as written in the marker file


@dataclass
class Bar:
    """One bar of the snippet. Its own marker is also its first beat."""

    name: str
    start: float
    end: float = 0.0
    beats: list[Beat] = field(default_factory=list)


@dataclass
class TextBlock:
    """A free floating label. It has a start but no end of its own."""

    name: str
    start: float
    raw: float = 0.0


def modal_beats(bars: "list[Bar]") -> int:
    """The beats-per-bar to judge the other bars by.

    A tie goes to the longer count, because the bars that differ are the
    ones cut short: a loop of 2+4+4+2 is two full bars between two partial
    ones, not two odd bars between two right ones.
    """
    counts = Counter(len(bar.beats) for bar in bars)
    return max(counts, key=lambda beats: (counts[beats], beats))


def first_wins(pairs) -> dict:
    """Build a dict in which the earliest of any repeated key survives."""
    names: dict = {}
    for key, value in pairs:
        names.setdefault(key, value)
    return names


def parse_timestamp(timestamp: str) -> float:
    """Convert a 0:00:01.396236 marker timestamp to seconds."""
    time = datetime.strptime(timestamp, "%H:%M:%S.%f")
    return time.hour * 3600 + time.minute * 60 + time.second + time.microsecond / 1e6


def parse_markers(path: Path) -> list[tuple[float, str, str]]:
    """Read a Transcribe! export into (seconds, kind, label) tuples.

    Kind is the marker type as written, or "textblock", in which case the
    label is the text of the block rather than its colour.
    """
    entries: list[tuple[float, str, str]] = []
    pending: list[str] = []
    pending_at = 0.0

    def flush() -> None:
        if pending:
            entries.append((pending_at, "textblock", " ".join(pending).strip()))
        pending.clear()

    for line in path.read_text().splitlines():
        stripped = line.strip()

        if match := MARKER_PATTERN.match(stripped):
            flush()
            timestamp, kind, label = match.groups()
            entries.append((parse_timestamp(timestamp), kind.lower(), label.strip()))
            continue

        if match := TEXTBLOCK_PATTERN.match(stripped):
            flush()
            pending_at = parse_timestamp(match.group(1))
            continue

        # a blank line, or anything timestamped, closes the block
        if not stripped or TIMESTAMPED.match(stripped):
            flush()
            continue

        pending.append(stripped)

    flush()
    return entries


class Score:
    """The bars, beats and text blocks of one snippet, in playing order."""

    def __init__(
        self,
        bars: list[Bar],
        textblocks: list[TextBlock],
        duration: float,
        end_marker: "Bar | None" = None,
        ignored: "Counter[str] | None" = None,
    ):
        self.bars = bars
        self.textblocks = textblocks
        self.duration = duration  # of the score, which may stop short of the audio
        self.end_marker = end_marker
        self.ignored = ignored if ignored is not None else Counter()

        # A snippet cut from a recording usually starts on an upbeat, giving a
        # short first bar. That is an anacrusis, not a bar of its own, so it is
        # numbered 0 the way MuseScore numbers a pickup measure, and [1] stays
        # the first full bar. Its length is judged against the bars after it,
        # since the last bar is just as likely to be partial
        self.pickup = len(bars) > 1 and len(bars[0].beats) < modal_beats(bars[1:])
        self.numbered_from = 0 if self.pickup else 1

        self.beats = [beat for bar in bars for beat in bar.beats]

        # every name is one point in time. The end marker is the weakest, then
        # text blocks, then beats, then bars, and within a kind the earliest
        # wins. So a bar called "3" is bar 3, not the third bar
        named = {
            **({end_marker.name.lower(): end_marker.start} if end_marker else {}),
            **first_wins((block.name.lower(), block.start) for block in textblocks),
            **first_wins(
                (beat.label.lower(), beat.start) for beat in self.beats if beat.label
            ),
            **first_wins((bar.name.lower(), bar.start) for bar in bars),
        }

        # END is reserved, so that a span can reach the end of any score. No
        # marker can shadow it: one labelled "end" is consumed by build, which
        # truncates the score there, and so names this very point anyway
        self.by_name: dict[str, float] = {**named, SCORE_END: duration}

    @classmethod
    def build(cls, entries: list[tuple[float, str, str]], duration: float) -> "Score":
        """Turn marker entries into a score, first marker at the top of the audio.

        Transcribe! writes the timestamps of the original track, so the first
        marker lands some way in. That lead is an artefact of the export:
        every timestamp is shifted back by it, which puts the first bar at
        the start of the snippet.
        """
        if not entries:
            raise click.ClickException("No markers found in the marker file.")

        offset = entries[0][0]
        bars: list[Bar] = []
        # a snippet cut mid-bar opens on loose beats, with no barline before
        # them. They are an upbeat, so they open a bar of their own
        implicit_pickup = False
        textblocks: list[TextBlock] = []
        ignored: Counter[str] = Counter()
        end = duration

        for timestamp, kind, label in entries:
            start = timestamp - offset

            if label.lower() == "end":
                end = start
                break

            if kind == "textblock":
                if label:
                    textblocks.append(TextBlock(label, start, timestamp))
                continue

            if kind in BEAT_TYPES or "beat" in kind:
                if not bars:
                    # the beats before the first barline are the tail of a bar
                    # the cut fell inside, so they are the pickup, [0]
                    implicit_pickup = True
                    bars.append(Bar(name="0", start=start))
                bars[-1].beats.append(Beat(label, start, raw=timestamp))
                continue

            if kind not in BAR_TYPES:
                ignored[kind] += 1
                continue

            # a bar opens on its own first beat. An unnamed bar is named
            # for its number, and an implicit pickup took the number 0
            bars.append(
                Bar(
                    name=label or str(len(bars) + (0 if implicit_pickup else 1)),
                    start=start,
                    beats=[Beat(label, start, raw=timestamp)],
                )
            )

        if not bars or (implicit_pickup and len(bars) == 1):
            raise click.ClickException(
                "No section or measure markers found in the marker file."
            )

        # A bar marker with no beats under it closes the bar before it rather
        # than opening one of its own: the passage was marked up by dropping a
        # marker at each barline, including the one the passage ends on. That
        # last one is a barline to end a span on, never a bar to play.
        #
        # It does not shorten the snippet, though. A marker is dropped by hand
        # and the audio usually runs a little past it; that tail is the end of
        # the last bar, and throwing it away chops the loop
        end_marker = None
        if len(bars) > 1 and len(bars[-1].beats) == 1:
            end_marker = bars.pop()

        if bars[-1].start >= duration:
            raise click.ClickException(
                f"Markers run past the end of the snippet: bar {bars[-1].name} starts "
                f"at {bars[-1].start:.2f} s but the snippet is only {duration:.2f} s "
                "long. Do the markers belong to this snippet?"
            )

        end = min(end, duration)

        for i, bar in enumerate(bars):
            bar.end = bars[i + 1].start if i + 1 < len(bars) else end
            for j, beat in enumerate(bar.beats):
                beat.end = bar.beats[j + 1].start if j + 1 < len(bar.beats) else bar.end

        return cls(bars, textblocks, end, end_marker, ignored)

    @property
    def past_the_end(self) -> list[TextBlock]:
        """Text blocks written past the end of the score.

        They are still addressable, because a span may end on one, but a
        span opening there has no audio in front of it.
        """
        return [
            block for block in self.textblocks if block.start > self.duration + EPSILON
        ]

    def bar_slices(self) -> list[tuple[float, float]]:
        """Start and end of every bar."""
        return [(bar.start, bar.end) for bar in self.bars]

    def beat_slices(self) -> list[tuple[float, float]]:
        """Start and end of every beat, across all bars."""
        return [(beat.start, beat.end) for bar in self.bars for beat in bar.beats]

    def address(self, text: str) -> float | None:
        """Resolve 4, D51, 1.4, b2 or JOHN to one point in the score."""
        key = text.strip().lower()

        if key in self.by_name:
            return self.by_name[key]

        if match := BAR_INDEX.match(key):
            index = int(match.group(1)) - self.numbered_from
            if 0 <= index < len(self.bars):
                return self.bars[index].start
            return None

        if match := BEAT_INDEX.match(key):
            bar_index = int(match.group(1)) - self.numbered_from
            beat_index = int(match.group(2)) - 1
            if 0 <= bar_index < len(self.bars):
                beats = self.bars[bar_index].beats
                if 0 <= beat_index < len(beats):
                    return beats[beat_index].start
        return None


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("anything", nargs=-1)
def retired(anything: tuple[str, ...]) -> None:
    """`loop` is retired: loop scripts replaced its YAML and drills."""
    raise click.ClickException(
        "`loop` and its YAML are retired. Write the loop as a script and run"
        " `practice loop SCRIPT --audio FILE --markers FILE`, or use the loops"
        " page; docs/user-guide.md has the language, including every drill."
    )
