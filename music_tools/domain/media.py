"""The material an exercise is practised from.

An exercise used to be a name and a schedule; the tune itself lived in
Transcribe!, in a folder of scores, on YouTube. Here it is attached: a local
audio or video file, a YouTube URL, a score, plain text — or several
at once, since one tune can be audio downloaded from a URL with the score kept
in a file beside it.

This module is to media what `domain/catalogue.py` is to the catalogue: the
decisions live here and the SQL lives in `db/repository.py`. Three of them are
load-bearing.

- **Files stay on disk.** A source row holds an absolute path and nothing is
  ever copied.
- **Every path in from the browser is confined to configured roots.** The home
  directory and the app data directory, unless `MUSIC_TOOLS_MEDIA_ROOTS` says
  otherwise. The server binds `127.0.0.1` and this is one user's machine, so
  the line is drawn between the player's own files and the machine's:
  `?path=/etc/passwd` is still a mistake worth not making, and how someone
  arranges their music is not this module's business.
- **Every audio file is in a group, and most groups have one member.** A
  single file gets a group made for it, so a set of one and a set of stems are
  the same shape downstream: the player plays a set, and drills hang
  off the group. Adding a file to an existing group is what makes a track set,
  and it is the only way to make one.
"""

import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from pydantic import BaseModel

from music_tools.db import repository as repo
from music_tools.db.connection import default_db_path
from music_tools.domain import undo
from music_tools.domain.models import MediaGroup, MediaSource

#: What an attachment can be. `file` is audio or video and is the only kind
#: that plays, which is why it is the only one with a group. A `score` is
#: whatever opens as one — a MuseScore file, a PDF — and nothing reads it.
KINDS = ("file", "youtube", "score", "text")

#: The kinds that name something on disk.
PATH_KINDS = ("file", "score")

#: Where a path is allowed to point unless the environment says otherwise: the
#: player's own home directory, and wherever the database lives. It started as
#: the scores folder, which turned out to be a guess about how one person
#: files their music — and being wrong about that refuses a real tune. The
#: line worth holding is between the player's files and the machine's: `/etc`
#: and `/var` are still refused, and `MUSIC_TOOLS_MEDIA_ROOTS` narrows this to
#: anything tighter.
DEFAULT_ROOTS = (Path("~"),)

#: How many tracks one set may hold. The player holds every member decoded in
#: memory at once, and eight four-minute stems is already a few hundred
#: megabytes.
MAX_TRACKS = 8

#: How far a track may be shifted against the rest of its set, either way.
#: Enough for a beat or two of deliberate displacement, not for a typo.
MAX_OFFSET_MS = 5000

#: How far apart two members of a set may be, in seconds. Stems exported from
#: one session differ by a frame or two; anything more is a different take.
DURATION_TOLERANCE = 0.25


class NotFound(LookupError):
    """No exercise with that id."""


class UnknownMedia(LookupError):
    """No media source or group with that id."""


class BadMedia(ValueError):
    """The attachment does not say what it is, or says two things at once."""


class OutsideRoots(ValueError):
    """The path resolves outside the configured roots."""


class MissingFile(ValueError):
    """The path is inside the roots, and there is nothing there."""


class DuplicateMedia(ValueError):
    """That file is already attached to this exercise."""


class SetTooBig(ValueError):
    """A track set holds at most `MAX_TRACKS`."""


class MembersDisagree(ValueError):
    """The file is not the same length as the set it would join."""


class UnreadableAudio(BadMedia):
    """The length of the file cannot be read, so a set cannot be checked."""


class MediaCard(BaseModel):
    """One thing on the page: a track set, or a single non-playing source.

    A set of one and a set of eight are one card either way — that is what the
    group is for. `sources` is never empty.
    """

    group: MediaGroup | None = None
    sources: list[MediaSource]

    @property
    def kind(self) -> str:
        return self.sources[0].kind

    @property
    def is_set(self) -> bool:
        return len(self.sources) > 1

    @property
    def label(self) -> str | None:
        if self.group is not None and self.group.label:
            return self.group.label
        return self.sources[0].label

    @property
    def position(self) -> int:
        """Where this card sits in the exercise, whichever row carries it."""
        return self.group.position if self.group else self.sources[0].position


#: What a typed path ends in when it is a score rather than something to hear.
SCORE_SUFFIXES = (".pdf", ".mscz")


def classify(value: str) -> str:
    """The kind of thing one typed box holds, so the form needs only the one.

    A link is YouTube (the only link there is), a path — absolute or from
    home, quoted or not — is a score by its suffix and a file otherwise, and
    anything else is a note.
    """
    typed = value.strip().strip("'\"")
    if typed.startswith(("http://", "https://")):
        return "youtube"
    if typed.startswith(("/", "~")):
        return "score" if typed.lower().endswith(SCORE_SUFFIXES) else "file"
    return "text"


def youtube_embed(url: str | None) -> str | None:
    """The embed URL for a YouTube link, or `None` if it is not one.

    Downloading is another app's job, so a YouTube attachment is a URL
    rendered as the embedded player. Anything this cannot read is shown as a
    plain link instead — which is also what the page falls back to with the
    network off.
    """
    if not url:
        return None
    parts = urlsplit(url)
    host = parts.netloc.lower().removeprefix("www.")
    video = ""
    if host in ("youtube.com", "m.youtube.com", "youtube-nocookie.com"):
        if parts.path == "/watch":
            video = parse_qs(parts.query).get("v", [""])[0]
        elif parts.path.startswith(("/embed/", "/shorts/", "/live/")):
            video = parts.path.split("/")[2]
    elif host == "youtu.be":
        video = parts.path.lstrip("/")
    if not re.fullmatch(r"[\w-]{6,20}", video):
        return None
    return f"https://www.youtube.com/embed/{video}"


def media_roots() -> tuple[Path, ...]:
    """The directories a path may point into.

    `MUSIC_TOOLS_MEDIA_ROOTS` is a `:`-separated list, the way `PATH` is. The
    default is the scores directory plus the app data directory, which is where
    the render cache lives.
    """
    written = os.environ.get("MUSIC_TOOLS_MEDIA_ROOTS")
    if written:
        return tuple(
            Path(part).expanduser() for part in written.split(os.pathsep) if part
        )
    return tuple(root.expanduser() for root in DEFAULT_ROOTS) + (
        default_db_path().parent,
    )


def unquote_path(path: str) -> str:
    """The path as typed, without the quotes a file manager wraps it in.

    Finder's "copy as pathname" (⌥⌘C) gives `'/Users/me/a tune.wav'`. One
    matching pair around the whole thing is dropped, with the whitespace
    around it; a quote anywhere else is part of the file's name.
    """
    path = path.strip()
    if len(path) >= 2 and path[0] == path[-1] and path[0] in "'\"":
        path = path[1:-1].strip()
    return path


def resolve_within_roots(path: str, *, roots: tuple[Path, ...] | None = None) -> Path:
    """An absolute path inside the roots, or `OutsideRoots`.

    A pair of quotes around it is dropped first (`unquote_path`).

    Resolved before it is compared, so `..` and a symlink out of a root are
    both refused rather than followed. A relative path is refused too: an
    attachment is stored absolute, and there is no sensible directory to read
    one against — the browser's idea of "here" is not the server's.
    """
    path = unquote_path(path)
    written = Path(path).expanduser()
    if not written.is_absolute():
        raise OutsideRoots(f"{path} is not an absolute path")
    resolved = written.resolve()
    for root in roots if roots is not None else media_roots():
        if resolved.is_relative_to(root.expanduser().resolve()):
            return resolved
    raise OutsideRoots(f"{path} is outside the configured roots")


def attach(
    conn: sqlite3.Connection,
    *,
    exercise_id: int,
    kind: str,
    now: datetime,
    path: str | None = None,
    url: str | None = None,
    body: str | None = None,
    label: str | None = None,
    group_id: int | None = None,
    roots: tuple[Path, ...] | None = None,
) -> MediaSource:
    """Attach one thing to an exercise, and say what it is.

    A `file` with no `group_id` gets a group of its own; passing one adds a
    track to that set, which is checked by `add_to_set`. Nothing else may
    carry a group: a YouTube embed cannot be sample-locked to anything, and
    text has no timeline.
    """
    if kind not in KINDS:
        raise BadMedia(f"no such kind of media: {kind}")
    if repo.get_exercise(conn, exercise_id) is None:
        raise NotFound(exercise_id)

    given = {"path": path, "url": url, "body": body}
    wanted = {"file": "path", "score": "path", "youtube": "url", "text": "body"}[kind]
    for name, value in given.items():
        if name != wanted and value:
            raise BadMedia(f"a {kind} attachment has no {name}")
    if not given[wanted]:
        raise BadMedia(f"a {kind} attachment needs a {wanted}")
    if group_id is not None and kind != "file":
        raise BadMedia(f"a {kind} attachment cannot be part of a track set")

    if kind in PATH_KINDS:
        assert path is not None  # the check above; this is for the type checker
        resolved = resolve_within_roots(path, roots=roots)
        if not resolved.is_file():
            raise MissingFile(f"there is nothing at {resolved}")
        path = str(resolved)
        if any(
            source.path == path
            for source in repo.media_sources_for_exercise(conn, exercise_id=exercise_id)
        ):
            raise DuplicateMedia(f"{resolved.name} is already attached to this one")

    if kind == "file" and group_id is not None:
        return add_to_set(
            conn, group_id=group_id, path=str(path), label=label, now=now, roots=roots
        )

    what = label or (Path(path).name if path else url) or kind
    with undo.step(conn, label=f"attach {what}", now=now):
        if kind != "file":
            return repo.create_media_source(
                conn,
                exercise_id=exercise_id,
                kind=kind,
                position=repo.next_media_position(conn, exercise_id=exercise_id),
                added_at=now,
                path=path,
                url=url,
                body=body,
                label=label,
            )
        group = repo.create_media_group(
            conn,
            exercise_id=exercise_id,
            position=repo.next_media_position(conn, exercise_id=exercise_id),
            added_at=now,
        )
        return repo.create_media_source(
            conn,
            exercise_id=exercise_id,
            group_id=group.id,
            kind=kind,
            position=0,
            added_at=now,
            path=path,
            label=label,
        )


def detach(conn: sqlite3.Connection, *, source_id: int, now: datetime) -> None:
    """Take an attachment off an exercise. The file itself is left alone.

    A group with nothing left in it goes too: an empty set is not a card, and
    keeping one would put a hole in the exercise's ordering.
    """
    source = _source(conn, source_id)
    with undo.step(conn, label=f"remove {called(source)}", now=now):
        repo.delete_media_source(conn, source.id)
        if source.group_id is not None and not repo.media_sources_in_group(
            conn, group_id=source.group_id
        ):
            repo.delete_media_group(conn, source.group_id)


def move(
    conn: sqlite3.Connection, *, source_id: int, direction: str, now: datetime
) -> None:
    """Move a card one place up or down the exercise.

    Positions are swapped rather than renumbered, so a move is one write per
    card and the numbers stay small. Moving the top card up, or the bottom one
    down, does nothing — there is nowhere for it to go.
    """
    if direction not in ("up", "down"):
        raise ValueError(f"a card moves up or down, not {direction}")
    source = _source(conn, source_id)
    cards = exercise_media(conn, exercise_id=source.exercise_id)
    index = next(
        position
        for position, card in enumerate(cards)
        if any(track.id == source.id for track in card.sources)
    )
    other = index - 1 if direction == "up" else index + 1
    if other < 0 or other >= len(cards):
        return
    with undo.step(conn, label=f"move {called(source)} {direction}", now=now):
        _place(conn, cards[index], position=cards[other].position)
        _place(conn, cards[other], position=cards[index].position)


def exercise_media(conn: sqlite3.Connection, *, exercise_id: int) -> list[MediaCard]:
    """What the page shows for an exercise, in the order it shows it.

    One card per group and one per ungrouped source, ordered by the position
    each carries. Reading both sequences here is what lets a track set and a
    YouTube embed sit in one list.
    """
    cards = [
        MediaCard(
            group=group, sources=repo.media_sources_in_group(conn, group_id=group.id)
        )
        for group in repo.media_groups_for_exercise(conn, exercise_id=exercise_id)
    ]
    cards += [
        MediaCard(sources=[source])
        for source in repo.media_sources_for_exercise(conn, exercise_id=exercise_id)
        if source.group_id is None
    ]
    return sorted(cards, key=lambda card: (card.position, card.sources[0].id))


def add_to_set(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    path: str,
    now: datetime,
    label: str | None = None,
    roots: tuple[Path, ...] | None = None,
) -> MediaSource:
    """Add a file to an existing group: the only way to make a track set.

    Members have to agree, and there are at most eight of them. Both are
    checked here rather than in the browser, because here the message can name
    the file that disagrees; there it is a stall or a crash.
    """
    group = repo.get_media_group(conn, group_id)
    if group is None:
        raise UnknownMedia(group_id)
    resolved = resolve_within_roots(path, roots=roots)
    if not resolved.is_file():
        raise MissingFile(f"there is nothing at {resolved}")

    members = repo.media_sources_in_group(conn, group_id=group.id)
    if len(members) >= MAX_TRACKS:
        raise SetTooBig(f"a track set holds {MAX_TRACKS} at most, and this one is full")
    _check_agrees(resolved, members)

    with undo.step(conn, label=f"attach {label or resolved.name}", now=now):
        return repo.create_media_source(
            conn,
            exercise_id=group.exercise_id,
            group_id=group.id,
            kind="file",
            position=repo.next_track_position(conn, group_id=group.id),
            added_at=now,
            path=str(resolved),
            label=label,
        )


def _check_agrees(joining: Path, members: list[MediaSource]) -> None:
    """`MembersDisagree` unless `joining` is as long as every member of a set."""
    length = probe_duration(joining)
    for member in members:
        if member.path is None:  # pragma: no cover - a file always has a path
            continue
        theirs = probe_duration(Path(member.path))
        if abs(theirs - length) > DURATION_TOLERANCE:
            raise MembersDisagree(
                f"{joining.name} is {length:.2f}s and"
                f" {Path(member.path).name} is {theirs:.2f}s;"
                " a set plays as one thing, so its members have to match"
            )


def replace(
    conn: sqlite3.Connection,
    *,
    source_id: int,
    now: datetime,
    path: str | None = None,
    url: str | None = None,
    body: str | None = None,
    roots: tuple[Path, ...] | None = None,
) -> MediaSource:
    """Point an attachment at something else, keeping its place and its name.

    The new value is the one its kind carries — a path for a file or a score,
    a URL for YouTube, the text for text — and is held to the same rules as an
    attach: inside the roots, there on disk, not already on this exercise, and
    for a member of a set, as long as the others. The label, the mix and the
    position stay, so a re-exported stem drops into the set it was in.
    """
    source = _source(conn, source_id)
    wanted = {"file": "path", "score": "path", "youtube": "url", "text": "body"}[
        source.kind
    ]
    given = {"path": path, "url": url, "body": body}
    for name, value in given.items():
        if name != wanted and value:
            raise BadMedia(f"a {source.kind} attachment has no {name}")
    if not given[wanted]:
        raise BadMedia(f"a {source.kind} attachment needs a {wanted}")

    if source.kind not in PATH_KINDS:
        with undo.step(conn, label=f"replace {called(source)}", now=now):
            return repo.update_media_source(conn, source.id, **{wanted: given[wanted]})

    assert path is not None  # the check above; this is for the type checker
    resolved = resolve_within_roots(path, roots=roots)
    if not resolved.is_file():
        raise MissingFile(f"there is nothing at {resolved}")
    if any(
        other.path == str(resolved) and other.id != source.id
        for other in repo.media_sources_for_exercise(
            conn, exercise_id=source.exercise_id
        )
    ):
        raise DuplicateMedia(f"{resolved.name} is already attached to this one")
    if source.group_id is not None:
        others = [
            member
            for member in repo.media_sources_in_group(conn, group_id=source.group_id)
            if member.id != source.id
        ]
        if others:
            _check_agrees(resolved, others)
    with undo.step(conn, label=f"replace {called(source)}", now=now):
        return repo.update_media_source(conn, source.id, path=str(resolved))


def edit(
    conn: sqlite3.Connection,
    *,
    source_id: int,
    value: str | None,
    label: str | None,
    now: datetime,
    roots: tuple[Path, ...] | None = None,
) -> MediaSource:
    """The row's edit box: what an attachment points at, and its name, as one step.

    The value is held to an attach's rules (`replace`) only when it changed,
    and is checked before the label is written, so a refused path leaves the
    name as it was.
    """
    source = _source(conn, source_id)
    current = source.path or source.url or source.body
    with undo.step(conn, label=f"edit {called(source)}", now=now):
        if value and value != current:
            path, url, body = columns(source.kind, value)
            replace(
                conn,
                source_id=source.id,
                now=now,
                path=path,
                url=url,
                body=body,
                roots=roots,
            )
        return repo.update_media_source(conn, source.id, label=label or None)


def columns(kind: str, value: str) -> tuple[str | None, str | None, str | None]:
    """One typed value as the (path, url, body) its kind carries it in."""
    if kind in PATH_KINDS:
        return value, None, None
    if kind == "youtube":
        return None, value, None
    return None, None, value


def probe_duration(path: Path) -> float:
    """How long a file is, in seconds, read through pydub.

    Only a set needs this, which is why a single attachment never pays for it:
    a lone `.mp4` attaches without ffmpeg being asked anything.
    """
    from pydub import AudioSegment

    try:
        return AudioSegment.from_file(path).duration_seconds
    except Exception as unreadable:  # pydub raises whatever ffmpeg gave it
        raise UnreadableAudio(
            f"cannot read the length of {path.name}: {unreadable}"
        ) from None


def describe(
    conn: sqlite3.Connection,
    *,
    source_id: int,
    now: datetime,
    label: str | None = None,
    gain: float | None = None,
    pan: float | None = None,
    muted: bool | None = None,
    offset_ms: int | None = None,
) -> MediaSource:
    """Name a track, and set where it sits in the mix and in time.

    The mix state lives on the member because that is what the player reads.
    Solo is not here: it is a view over the mute state, and which track is
    soloed does not deserve to outlive the page.
    """
    source = _source(conn, source_id)
    if gain is not None and not 0.0 <= gain <= 2.0:
        raise BadMedia(f"a gain runs from 0 to 2, not {gain}")
    if pan is not None and not -1.0 <= pan <= 1.0:
        raise BadMedia(f"a pan runs from -1 (left) to +1 (right), not {pan}")
    if offset_ms is not None and abs(offset_ms) > MAX_OFFSET_MS:
        raise BadMedia(
            f"a shift runs from -{MAX_OFFSET_MS} to +{MAX_OFFSET_MS} ms,"
            f" not {offset_ms}"
        )
    fields = {
        "label": label,
        "gain": gain,
        "pan": pan,
        "muted": muted,
        "offset_ms": offset_ms,
    }
    given = {name: value for name, value in fields.items() if value is not None}
    if not given:
        return source
    with undo.step(conn, label=f"edit {called(source)}", now=now):
        return repo.update_media_source(conn, source.id, **given)


def label_set(
    conn: sqlite3.Connection, *, group_id: int, label: str | None, now: datetime
) -> MediaGroup:
    """Name a set as a whole: "stems", "with click"."""
    if repo.get_media_group(conn, group_id) is None:
        raise UnknownMedia(group_id)
    with undo.step(conn, label=f"name the set {label or ''}".strip(), now=now):
        return repo.update_media_group(conn, group_id, label=label)


def called(source: MediaSource) -> str:
    """What the undo button calls an attachment: its label, or its file's name."""
    if source.label:
        return source.label
    if source.path:
        return Path(source.path).name
    return source.url or source.kind


def _place(conn: sqlite3.Connection, card: MediaCard, *, position: int) -> None:
    """Write a card's exercise-level position, wherever that position lives."""
    if card.group is not None:
        repo.update_media_group(conn, card.group.id, position=position)
    else:
        repo.update_media_source(conn, card.sources[0].id, position=position)


def _source(conn: sqlite3.Connection, source_id: int) -> MediaSource:
    source = repo.get_media_source(conn, source_id)
    if source is None:
        raise UnknownMedia(source_id)
    return source
