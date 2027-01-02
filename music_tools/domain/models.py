"""The models that cross the storage boundary.

Pydantic on the boundary, plain SQL behind it. Vocabulary, once, because the
sheet used one word for three things: a **module** is a practice area (SLAP,
SONGS); a **log group** is the coarser bucket the day log subtotals by
(TECHNIQUE, REPERTOIRE); a **style** is the per-row tag (NEOSOUL, RNB), which
is a label and nothing reads it.
"""

import json
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, field_validator


class Module(BaseModel):
    """A practice area — one sheet, back when it was a spreadsheet."""

    id: int
    name: str
    slug: str
    log_group: str
    position: int = 0
    archived_at: datetime | None = None


class Exercise(BaseModel):
    """One row of a module: what to practise, how fast, and when next."""

    id: int
    module_id: int
    name: str
    style: str | None = None
    speed: str | None = None  # verbatim, as typed
    target_bpm: float | None = None
    practiced_count: int = 0
    last_practiced: date | None = None
    next_due: date | None = None
    notes: str | None = None
    recorded: str | None = None
    last_recorded: str | None = None
    extra: dict[str, Any] | None = None
    archived_at: datetime | None = None

    @field_validator("extra", mode="before")
    @classmethod
    def _load_json(cls, value: Any) -> Any:
        return json.loads(value) if isinstance(value, str) else value


class MediaGroup(BaseModel):
    """One player over several files: a track set.

    A single attached file gets a group of its own, so a set of one and a set
    of eight are the same shape to everything downstream.
    """

    id: int
    exercise_id: int
    label: str | None = None  # "stems", "with click"
    position: int = 0
    added_at: datetime


class MediaSource(BaseModel):
    """One attachment: a file, a YouTube URL, a score, or a line of text.

    `kind` says which of `path`, `url` and `body` is the one that means
    anything. `gain`, `pan`, `muted` and `offset_ms` are the mix state of a
    track within its set, which the player and the drills read.
    """

    id: int
    exercise_id: int
    group_id: int | None = None  # 'file' only: the set it plays in
    kind: str  # 'file' | 'youtube' | 'score' | 'text'
    path: str | None = None  # absolute; 'file' and 'score'
    url: str | None = None  # 'youtube'
    body: str | None = None  # 'text'
    label: str | None = None  # also the track name in a set: "bass", "drums"
    position: int = 0  # order in the exercise, or in the set
    gain: float = 1.0
    pan: float = 0.0  # -1 left … +1 right
    muted: bool = False
    offset_ms: int = 0  # positive plays later than the rest of the set
    added_at: datetime


class Marker(BaseModel):
    """A point in a track set. Its counted names are worked out, not kept."""

    id: int
    group_id: int
    kind: str  # section, phrase, bar, beat, offbeat or cue
    at_ms: int
    name: str | None = None  # a custom name, which sticks through renumbering
    laid: bool = False  # laid by a detection (or an old grid) and touched by nobody since


class Loop(BaseModel):
    """A span of a track set between two of its markers: None is START or END."""

    id: int
    group_id: int
    start_marker_id: int | None = None
    end_marker_id: int | None = None
    created_at: datetime


class Drill(BaseModel):
    """A practice drill, written as a script over one group's markers and tracks.

    `source` is the text exactly as typed; it may not compile, and is kept
    anyway.
    """

    id: int
    group_id: int
    name: str
    source: str = ""
    #: What changed in the set's markers since the script was last saved.
    note: str | None = None
    created_at: datetime
    updated_at: datetime


class PracticeDay(BaseModel):
    """A day of practice, bounded at 4am rather than midnight."""

    id: int
    day: date
    notes: str | None = None
    #: When the player said they were done for the day; null while it is open.
    ended_at: datetime | None = None


class PracticeEntry(BaseModel):
    """One line of the day log.

    `description`, `speed`, `bpm` and `log_group` are snapshots: the log is a
    record, and renaming an exercise must not rewrite it.
    """

    id: int
    day_id: int
    exercise_id: int | None = None  # null = ad-hoc entry
    started_at: datetime
    ended_at: datetime | None = None  # null = running right now
    speed: str | None = None
    bpm: float | None = None
    description: str = ""
    log_group: str | None = None
    notes: str | None = None


class StartResult(BaseModel):
    """What starting something did: a line in the log, and maybe one closed.

    `closed` is whatever was running when this started — one entry runs at a
    time — and is `None` when nothing was.
    """

    entry: PracticeEntry
    closed: PracticeEntry | None = None


class DoneResult(BaseModel):
    """What `done` did: a line closed, and the schedule moved if there was one.

    `exercise` is `None` for an ad-hoc entry: there is nothing to schedule.
    """

    exercise: Exercise | None = None
    closed: PracticeEntry


class GroupTotal(BaseModel):
    """A log group's subtotal within a day."""

    log_group: str
    seconds: int


class DaySummary(BaseModel):
    """A day block: its entries, its subtotals and its total."""

    day: date
    entries: list[PracticeEntry] = []
    groups: list[GroupTotal] = []
    total_seconds: int = 0
