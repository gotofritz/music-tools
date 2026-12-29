"""Media attached to an exercise: rows in, files left where they are.

The storage half is two tables; the
decisions — which kind carries which column, what a path is allowed to be, and
what makes several files one thing to play — live in `domain/media.py`, the way
`domain/catalogue.py` holds the decisions about the catalogue.
"""

from datetime import datetime
from pathlib import Path

import pytest

from music_tools.db import repository as repo
from music_tools.domain import media

NOW = datetime(2026, 8, 17, 21, 5)


@pytest.fixture
def songs(db):
    return repo.create_module(db, name="SONGS", log_group="REPERTOIRE")


@pytest.fixture
def le_freak(db, songs):
    return repo.create_exercise(db, module_id=songs.id, name="le freak")


@pytest.fixture
def roots(tmp_path, monkeypatch):
    """A scores directory of our own, named the way a real one would be."""
    root = tmp_path / "TUNES"
    root.mkdir()
    monkeypatch.setenv("MUSIC_TOOLS_MEDIA_ROOTS", str(root))
    return root


@pytest.fixture
def audio_file(roots):
    def write(name: str, *, seconds: float = 4.0) -> Path:
        from pydub import AudioSegment

        path = roots / name
        path.parent.mkdir(parents=True, exist_ok=True)
        AudioSegment.silent(duration=int(seconds * 1000)).export(path, format="wav")
        return path

    return write


# --- the roots guard --------------------------------------------------------


def test_the_configured_roots_come_from_the_environment(roots):
    assert media.media_roots() == (roots,)


def test_a_path_inside_the_roots_resolves_to_itself(audio_file):
    path = audio_file("S/Stomp/loop.wav")

    assert media.resolve_within_roots(str(path)) == path


# @openspec media#pasted-with-quotes
@pytest.mark.parametrize("quote", ["'", '"'])
def test_a_quoted_path_resolves_like_the_bare_one(audio_file, quote):
    """Finder's copy-as-pathname hands over the path in single quotes."""
    path = audio_file("S/Stomp/loop.wav")

    assert media.resolve_within_roots(f"{quote}{path}{quote}") == path
    assert media.resolve_within_roots(f"  {quote}{path}{quote}\n") == path


# @openspec media#pasted-with-quotes
def test_only_a_matching_pair_of_quotes_is_trimmed(roots):
    with pytest.raises(media.OutsideRoots):
        media.resolve_within_roots(f"'{roots}/loop.wav\"")  # mismatched
    # a quote that does not wrap the whole path is part of a file's name
    assert media.resolve_within_roots(f"{roots}/it's.wav'") == roots / "it's.wav'"


# @openspec media#outside
def test_a_path_outside_the_roots_is_refused(roots, tmp_path):
    outside = tmp_path / "elsewhere.wav"
    outside.write_bytes(b"")

    with pytest.raises(media.OutsideRoots):
        media.resolve_within_roots(str(outside))


# @openspec media#outside
def test_climbing_out_of_a_root_is_refused(roots):
    with pytest.raises(media.OutsideRoots):
        media.resolve_within_roots(str(roots / ".." / "etc" / "passwd"))


# @openspec media#relative
def test_a_relative_path_is_refused_rather_than_guessed_at(roots):
    with pytest.raises(media.OutsideRoots):
        media.resolve_within_roots("loop.wav")


# --- attaching one thing at a time ------------------------------------------


# @openspec media#each-kind
def test_an_audio_file_is_attached_by_path_and_gets_a_group_of_its_own(
    db, le_freak, audio_file
):
    path = audio_file("S/Stomp/loop.wav")

    source = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW
    )

    assert source.kind == "file"
    assert source.path == str(path)
    assert source.group_id is not None  # a set of one, so there is one shape
    assert source.gain == 1.0 and source.pan == 0.0 and source.muted is False
    assert Path(source.path).exists()  # referenced, never copied


# @openspec media#outside
def test_a_file_outside_the_roots_is_not_attached(db, le_freak, roots, tmp_path):
    outside = tmp_path / "elsewhere.wav"
    outside.write_bytes(b"")

    with pytest.raises(media.OutsideRoots):
        media.attach(
            db, exercise_id=le_freak.id, kind="file", path=str(outside), now=NOW
        )

    assert media.exercise_media(db, exercise_id=le_freak.id) == []


# @openspec media#same-file-again
def test_the_same_file_is_not_attached_twice_to_one_exercise(db, le_freak, audio_file):
    path = audio_file("S/le freak/loop.wav")
    media.attach(db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW)

    with pytest.raises(media.DuplicateMedia) as refused:
        media.attach(db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW)

    assert "loop.wav" in str(refused.value)
    assert len(media.exercise_media(db, exercise_id=le_freak.id)) == 1


# @openspec media#same-file-again
def test_a_quoted_or_dotted_spelling_of_the_same_file_is_still_the_same_file(
    db, le_freak, audio_file, roots
):
    path = audio_file("S/le freak/loop.wav")
    media.attach(db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW)

    for spelling in (f"'{path}'", str(roots / "S" / "." / "le freak" / "loop.wav")):
        with pytest.raises(media.DuplicateMedia):
            media.attach(
                db, exercise_id=le_freak.id, kind="file", path=spelling, now=NOW
            )


# @openspec media#same-file-again
def test_the_same_file_cannot_join_its_own_track_set_either(db, le_freak, audio_file):
    path = audio_file("S/le freak/loop.wav")
    first = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW
    )

    with pytest.raises(media.DuplicateMedia):
        media.attach(
            db,
            exercise_id=le_freak.id,
            kind="file",
            path=str(path),
            group_id=first.group_id,
            now=NOW,
        )


# @openspec media#same-file-again
def test_a_score_is_not_attached_twice_either(db, le_freak, roots):
    score = roots / "le freak.pdf"
    score.write_bytes(b"%PDF")
    media.attach(db, exercise_id=le_freak.id, kind="score", path=str(score), now=NOW)

    with pytest.raises(media.DuplicateMedia):
        media.attach(
            db, exercise_id=le_freak.id, kind="score", path=str(score), now=NOW
        )


# @openspec media#another-exercise
def test_another_exercise_may_use_the_same_file(db, songs, le_freak, audio_file):
    other = repo.create_exercise(db, module_id=songs.id, name="espresso")
    path = audio_file("S/shared/loop.wav")
    media.attach(db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW)

    media.attach(db, exercise_id=other.id, kind="file", path=str(path), now=NOW)

    assert len(media.exercise_media(db, exercise_id=other.id)) == 1


# @openspec media#after-removal
def test_a_removed_file_can_be_attached_again(db, le_freak, audio_file):
    path = audio_file("S/le freak/loop.wav")
    source = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW
    )
    media.detach(db, now=NOW, source_id=source.id)

    media.attach(db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW)

    assert len(media.exercise_media(db, exercise_id=le_freak.id)) == 1


# @openspec media#nothing-there
def test_a_file_that_is_not_there_is_refused(db, le_freak, roots):
    with pytest.raises(media.MissingFile):
        media.attach(
            db,
            exercise_id=le_freak.id,
            kind="file",
            path=str(roots / "nothing.wav"),
            now=NOW,
        )


# @openspec media#each-kind
def test_a_youtube_url_is_attached_as_a_url_and_has_no_group(db, le_freak):
    source = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="youtube",
        url="https://www.youtube.com/watch?v=abc123",
        now=NOW,
    )

    assert source.url == "https://www.youtube.com/watch?v=abc123"
    assert source.group_id is None  # an embed cannot be sample-locked to anything


# @openspec media#each-kind
def test_a_score_file_is_attached_by_path_without_a_group(db, le_freak, audio_file):
    path = audio_file("S/Stomp/stomp.mscz")

    source = media.attach(
        db, exercise_id=le_freak.id, kind="score", path=str(path), now=NOW
    )

    assert source.kind == "score"
    assert source.group_id is None


# @openspec media#each-kind
def test_text_is_attached_as_text(db, le_freak):
    source = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="text",
        body="Bb minor pentatonic, two octaves",
        label="fingering",
        now=NOW,
    )

    assert source.body == "Bb minor pentatonic, two octaves"
    assert source.label == "fingering"
    assert source.group_id is None


# @openspec media#unknown-or-incomplete
def test_a_kind_nobody_knows_is_refused(db, le_freak):
    with pytest.raises(media.BadMedia):
        media.attach(db, exercise_id=le_freak.id, kind="hologram", body="x", now=NOW)


# @openspec media#unknown-or-incomplete
@pytest.mark.parametrize(
    "kind,fields",
    [
        ("file", {"url": "https://example.com/x.wav"}),
        ("youtube", {"path": "/tmp/x.wav"}),
        ("text", {}),
        ("score", {"body": "notes"}),
    ],
)
def test_a_kind_without_what_it_needs_is_refused(db, le_freak, roots, kind, fields):
    with pytest.raises(media.BadMedia):
        media.attach(db, exercise_id=le_freak.id, kind=kind, now=NOW, **fields)


def test_media_cannot_be_attached_to_an_exercise_that_is_not_there(db, roots):
    with pytest.raises(media.NotFound):
        media.attach(db, exercise_id=404, kind="text", body="nothing", now=NOW)


# --- what the page reads ----------------------------------------------------


# @openspec media#moved-up
def test_attachments_come_back_in_the_order_they_were_added(db, le_freak, audio_file):
    media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("loop.wav")),
        now=NOW,
    )
    media.attach(
        db, exercise_id=le_freak.id, kind="youtube", url="https://youtu.be/abc", now=NOW
    )
    media.attach(db, exercise_id=le_freak.id, kind="text", body="notes", now=NOW)

    cards = media.exercise_media(db, exercise_id=le_freak.id)

    assert [card.kind for card in cards] == ["file", "youtube", "text"]
    assert [card.is_set for card in cards] == [False, False, False]


def test_a_file_card_carries_its_group_and_its_one_track(db, le_freak, audio_file):
    source = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("loop.wav")),
        now=NOW,
    )

    card = media.exercise_media(db, exercise_id=le_freak.id)[0]

    assert card.group is not None
    assert [track.id for track in card.sources] == [source.id]


# --- removing and reordering ------------------------------------------------


# @openspec media#removed
def test_detaching_a_source_leaves_the_file_alone(db, le_freak, audio_file):
    path = audio_file("loop.wav")
    source = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW
    )

    media.detach(db, now=NOW, source_id=source.id)

    assert media.exercise_media(db, exercise_id=le_freak.id) == []
    assert path.exists()


# @openspec media#last-track-removed
def test_detaching_the_last_track_takes_the_empty_group_with_it(
    db, le_freak, audio_file
):
    source = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("loop.wav")),
        now=NOW,
    )

    media.detach(db, now=NOW, source_id=source.id)

    assert repo.media_groups_for_exercise(db, exercise_id=le_freak.id) == []


def test_detaching_something_that_is_not_there_is_an_error(db):
    with pytest.raises(media.UnknownMedia):
        media.detach(db, now=NOW, source_id=404)


# @openspec media#moved-up
def test_a_card_can_be_moved_up_and_down_the_exercise(db, le_freak, audio_file):
    first = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("loop.wav")),
        now=NOW,
    )
    media.attach(
        db, exercise_id=le_freak.id, kind="youtube", url="https://youtu.be/abc", now=NOW
    )

    media.move(db, now=NOW, source_id=first.id, direction="down")

    assert [
        card.kind for card in media.exercise_media(db, exercise_id=le_freak.id)
    ] == [
        "youtube",
        "file",
    ]

    media.move(db, now=NOW, source_id=first.id, direction="up")

    assert [
        card.kind for card in media.exercise_media(db, exercise_id=le_freak.id)
    ] == [
        "file",
        "youtube",
    ]


# @openspec media#already-first
def test_moving_the_end_of_the_list_further_is_a_no_op(db, le_freak, audio_file):
    only = media.attach(db, exercise_id=le_freak.id, kind="text", body="x", now=NOW)

    media.move(db, now=NOW, source_id=only.id, direction="up")

    assert [
        card.kind for card in media.exercise_media(db, exercise_id=le_freak.id)
    ] == ["text"]


def test_a_direction_nobody_knows_is_refused(db, le_freak):
    only = media.attach(db, exercise_id=le_freak.id, kind="text", body="x", now=NOW)

    with pytest.raises(ValueError):
        media.move(db, now=NOW, source_id=only.id, direction="sideways")


# --- media goes when the exercise goes --------------------------------------


# @openspec exercise-catalogue#never-practised
def test_deleting_an_exercise_takes_its_media_with_it(db, le_freak, audio_file):
    source = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("loop.wav")),
        now=NOW,
    )

    repo.delete_exercise(db, le_freak.id)

    assert repo.get_media_source(db, source.id) is None
    assert repo.media_groups_for_exercise(db, exercise_id=le_freak.id) == []


# --- track sets: several files that are one thing to play -------------------


# @openspec media#second-track
def test_a_second_file_added_to_a_group_makes_a_track_set(db, le_freak, audio_file):
    bass = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        label="bass",
        now=NOW,
    )
    assert bass.group_id is not None

    drums = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("drums.wav")),
        label="drums",
        group_id=bass.group_id,
        now=NOW,
    )

    cards = media.exercise_media(db, exercise_id=le_freak.id)
    assert len(cards) == 1  # one player, not two cards in a row
    assert cards[0].is_set
    assert [track.label for track in cards[0].sources] == ["bass", "drums"]
    assert drums.position == 1  # order down the mixer strip


# @openspec media#full
def test_a_set_is_at_most_eight_members(db, le_freak, audio_file):
    first = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("track0.wav")),
        now=NOW,
    )
    for number in range(1, 8):
        media.attach(
            db,
            exercise_id=le_freak.id,
            kind="file",
            path=str(audio_file(f"track{number}.wav")),
            group_id=first.group_id,
            now=NOW,
        )

    with pytest.raises(media.SetTooBig):
        media.attach(
            db,
            exercise_id=le_freak.id,
            kind="file",
            path=str(audio_file("track8.wav")),
            group_id=first.group_id,
            now=NOW,
        )

    card = media.exercise_media(db, exercise_id=le_freak.id)[0]
    assert len(card.sources) == 8


# @openspec media#another-length
def test_a_member_that_disagrees_on_length_is_named_and_refused(
    db, le_freak, audio_file
):
    first = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav", seconds=4.0)),
        now=NOW,
    )
    odd = audio_file("half.wav", seconds=2.0)

    with pytest.raises(media.MembersDisagree) as refused:
        media.attach(
            db,
            exercise_id=le_freak.id,
            kind="file",
            path=str(odd),
            group_id=first.group_id,
            now=NOW,
        )

    assert "half.wav" in str(refused.value)
    assert len(media.exercise_media(db, exercise_id=le_freak.id)[0].sources) == 1


# @openspec media#another-length
def test_a_member_within_the_tolerance_is_allowed(db, le_freak, audio_file):
    first = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav", seconds=4.0)),
        now=NOW,
    )

    media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("drums.wav", seconds=4.1)),
        group_id=first.group_id,
        now=NOW,
    )

    assert len(media.exercise_media(db, exercise_id=le_freak.id)[0].sources) == 2


# @openspec media#length-unreadable
def test_a_file_whose_length_cannot_be_read_is_not_added_to_a_set(
    db, le_freak, audio_file, roots
):
    first = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        now=NOW,
    )
    nonsense = roots / "notes.txt"
    nonsense.write_text("this is not audio")

    with pytest.raises(media.UnreadableAudio):
        media.attach(
            db,
            exercise_id=le_freak.id,
            kind="file",
            path=str(nonsense),
            group_id=first.group_id,
            now=NOW,
        )


def test_a_group_that_is_not_there_cannot_be_added_to(db, le_freak, audio_file):
    with pytest.raises(media.UnknownMedia):
        media.attach(
            db,
            exercise_id=le_freak.id,
            kind="file",
            path=str(audio_file("bass.wav")),
            group_id=404,
            now=NOW,
        )


# @openspec media#named-and-mixed
def test_a_track_can_be_named_and_mixed(db, le_freak, audio_file):
    track = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        now=NOW,
    )

    updated = media.describe(
        db, now=NOW, source_id=track.id, label="bass DI", gain=0.5, pan=-0.4, muted=True
    )

    assert (updated.label, updated.gain, updated.pan, updated.muted) == (
        "bass DI",
        0.5,
        -0.4,
        True,
    )


# @openspec media#gain-out-of-range
def test_the_mix_stays_inside_what_a_mixer_can_mean(db, le_freak, audio_file):
    track = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        now=NOW,
    )

    with pytest.raises(media.BadMedia):
        media.describe(db, now=NOW, source_id=track.id, pan=2.0)
    with pytest.raises(media.BadMedia):
        media.describe(db, now=NOW, source_id=track.id, gain=-1.0)


# @openspec media#shifted
def test_a_track_can_be_shifted_against_the_others(db, le_freak, audio_file):
    track = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        now=NOW,
    )

    assert track.offset_ms == 0
    later = media.describe(db, now=NOW, source_id=track.id, offset_ms=20)
    earlier = media.describe(db, now=NOW, source_id=track.id, offset_ms=-35)

    assert (later.offset_ms, earlier.offset_ms) == (20, -35)


# @openspec media#shifted
def test_a_shift_stays_within_a_few_seconds(db, le_freak, audio_file):
    track = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        now=NOW,
    )

    with pytest.raises(media.BadMedia, match="shift"):
        media.describe(
            db, now=NOW, source_id=track.id, offset_ms=media.MAX_OFFSET_MS + 1
        )
    with pytest.raises(media.BadMedia, match="shift"):
        media.describe(
            db, now=NOW, source_id=track.id, offset_ms=-media.MAX_OFFSET_MS - 1
        )


# @openspec media#named-and-mixed
def test_a_set_can_be_labelled_as_a_whole(db, le_freak, audio_file):
    track = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        now=NOW,
    )

    media.label_set(db, now=NOW, group_id=track.group_id or 0, label="stems")

    assert media.exercise_media(db, exercise_id=le_freak.id)[0].label == "stems"


# @openspec media#last-track-removed
def test_detaching_one_member_leaves_the_set_behind(db, le_freak, audio_file):
    bass = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        now=NOW,
    )
    drums = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("drums.wav")),
        group_id=bass.group_id,
        now=NOW,
    )

    media.detach(db, now=NOW, source_id=drums.id)

    card = media.exercise_media(db, exercise_id=le_freak.id)[0]
    assert [track.id for track in card.sources] == [bass.id]
    assert not card.is_set


# --- reading a YouTube link -------------------------------------------------


# @openspec media#embedded
@pytest.mark.parametrize(
    "url,embed",
    [
        ("https://www.youtube.com/watch?v=Kt2GdFbdVxo", "Kt2GdFbdVxo"),
        ("https://youtube.com/watch?v=Kt2GdFbdVxo&t=90s", "Kt2GdFbdVxo"),
        ("https://youtu.be/Kt2GdFbdVxo", "Kt2GdFbdVxo"),
        ("https://www.youtube.com/shorts/Kt2GdFbdVxo", "Kt2GdFbdVxo"),
        ("https://www.youtube.com/embed/Kt2GdFbdVxo", "Kt2GdFbdVxo"),
    ],
)
def test_the_shapes_youtube_hands_out_all_resolve_to_an_embed(url, embed):
    assert media.youtube_embed(url) == f"https://www.youtube.com/embed/{embed}"


# @openspec media#another-site
@pytest.mark.parametrize(
    "url",
    [
        None,
        "",
        "https://example.com/not-a-video",
        "https://www.youtube.com/",
        "https://www.youtube.com/watch?list=PL123",
    ],
)
def test_anything_else_is_left_as_a_plain_link(url):
    assert media.youtube_embed(url) is None


# @openspec media#default-folders
def test_the_default_roots_are_the_home_and_app_data_directories(monkeypatch):
    monkeypatch.delenv("MUSIC_TOOLS_MEDIA_ROOTS", raising=False)

    roots = media.media_roots()

    # the player's own files, wherever they keep them; the roots are about
    # /etc and /var, not about how a music folder is arranged
    assert Path.home() in roots
    assert any(root.name == "music-tools" for root in roots)


# @openspec media#default-folders
def test_a_path_outside_the_home_is_still_refused_by_default(monkeypatch):
    monkeypatch.delenv("MUSIC_TOOLS_MEDIA_ROOTS", raising=False)

    with pytest.raises(media.OutsideRoots):
        media.resolve_within_roots("/etc/passwd")


# @openspec media#not-a-file
def test_a_kind_that_carries_no_group_cannot_be_given_one(db, le_freak):
    with pytest.raises(media.BadMedia):
        media.attach(
            db,
            exercise_id=le_freak.id,
            kind="text",
            body="notes",
            group_id=1,
            now=NOW,
        )


def test_describing_nothing_leaves_the_track_as_it_was(db, le_freak, audio_file):
    track = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("bass.wav")),
        now=NOW,
    )

    assert media.describe(db, now=NOW, source_id=track.id) == track


def test_a_set_that_is_not_there_cannot_be_labelled(db):
    with pytest.raises(media.UnknownMedia):
        media.label_set(db, now=NOW, group_id=404, label="stems")


# --- replacing what an attachment points at ---------------------------------


# @openspec media#new-file-for-a-track
def test_a_file_is_replaced_in_place_keeping_its_label_and_mix(
    db, le_freak, audio_file
):
    old = audio_file("S/old.wav")
    new = audio_file("S/new.wav")
    source = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(old), label="bass", now=NOW
    )
    media.describe(db, now=NOW, source_id=source.id, gain=0.5)

    replaced = media.replace(db, now=NOW, source_id=source.id, path=f"'{new}'")

    assert replaced.id == source.id
    assert replaced.path == str(new)
    assert (replaced.label, replaced.gain, replaced.group_id) == (
        "bass",
        0.5,
        source.group_id,
    )


# @openspec media#refused
def test_a_replacement_is_held_to_the_roots_and_must_exist(
    db, le_freak, audio_file, roots
):
    source = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("S/a.wav")),
        now=NOW,
    )

    with pytest.raises(media.OutsideRoots):
        media.replace(db, now=NOW, source_id=source.id, path="/etc/passwd")
    with pytest.raises(media.MissingFile):
        media.replace(db, now=NOW, source_id=source.id, path=str(roots / "nope.wav"))


# @openspec media#refused
def test_a_replacement_cannot_be_a_file_already_on_the_exercise(
    db, le_freak, audio_file
):
    first = audio_file("S/a.wav")
    second = audio_file("S/b.wav")
    source = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(first), now=NOW
    )
    media.attach(db, exercise_id=le_freak.id, kind="file", path=str(second), now=NOW)

    with pytest.raises(media.DuplicateMedia):
        media.replace(db, now=NOW, source_id=source.id, path=str(second))
    # pointing it at itself again is no change, not a clash
    assert media.replace(db, now=NOW, source_id=source.id, path=str(first)).path == str(
        first
    )


# @openspec media#refused
def test_a_set_members_replacement_must_still_match_the_set(db, le_freak, audio_file):
    first = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("S/a.wav")),
        now=NOW,
    )
    drums = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="file",
        path=str(audio_file("S/b.wav")),
        group_id=first.group_id,
        now=NOW,
    )

    with pytest.raises(media.MembersDisagree):
        media.replace(
            db, now=NOW, source_id=drums.id, path=str(audio_file("S/c.wav", seconds=9))
        )
    same = audio_file("S/d.wav")
    assert media.replace(db, now=NOW, source_id=drums.id, path=str(same)).path == str(
        same
    )


# @openspec media#new-file-for-a-track
def test_a_url_or_a_text_is_replaced_by_its_own_kind_of_value(db, le_freak):
    video = media.attach(
        db,
        exercise_id=le_freak.id,
        kind="youtube",
        url="https://youtu.be/Kt2GdFbdVxo",
        now=NOW,
    )
    note = media.attach(db, exercise_id=le_freak.id, kind="text", body="a", now=NOW)

    assert (
        media.replace(
            db, now=NOW, source_id=video.id, url="https://youtu.be/abcdefgh"
        ).url
        == "https://youtu.be/abcdefgh"
    )
    assert media.replace(db, now=NOW, source_id=note.id, body="b").body == "b"
    with pytest.raises(media.BadMedia):
        media.replace(db, now=NOW, source_id=note.id, path="/x.wav")
    with pytest.raises(media.BadMedia):
        media.replace(db, now=NOW, source_id=note.id, body="")


def test_replacing_media_that_is_not_there_is_unknown(db):
    with pytest.raises(media.UnknownMedia):
        media.replace(db, now=NOW, source_id=404, body="x")


# @openspec media#kind-worked-out
@pytest.mark.parametrize(
    ("value", "kind"),
    [
        ("/music/loop.wav", "file"),
        ("~/music/take.mp4", "file"),
        ("'/music/with space.wav'", "file"),
        ("/scores/tune.pdf", "score"),
        ("/scores/tune.MSCZ", "score"),
        ("https://www.youtube.com/watch?v=Kt2GdFbdVxo", "youtube"),
        ("http://youtu.be/Kt2GdFbdVxo", "youtube"),
        ("two octaves, thumb on the E", "text"),
    ],
)
def test_one_box_is_enough_to_tell_what_was_typed(value, kind):
    assert media.classify(value) == kind


# --- which exercises have a studio ------------------------------------------


def test_studio_groups_maps_an_exercise_to_its_first_track_set(
    db, songs, le_freak, audio_file, roots
):
    first = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(audio_file("a.wav")), now=NOW
    )
    media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(audio_file("b.wav")), now=NOW
    )
    other = repo.create_exercise(db, module_id=songs.id, name="good times")
    media.attach(
        db, exercise_id=other.id, kind="youtube", url="https://youtu.be/abc", now=NOW
    )
    score = roots / "good times.pdf"
    score.write_bytes(b"%PDF")
    media.attach(db, exercise_id=other.id, kind="score", path=str(score), now=NOW)
    media.attach(db, exercise_id=other.id, kind="text", body="slow", now=NOW)

    assert repo.studio_groups(db) == {le_freak.id: first.group_id}


def test_studio_groups_follows_the_order_the_card_shows(db, le_freak, audio_file):
    first = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(audio_file("a.wav")), now=NOW
    )
    second = media.attach(
        db, exercise_id=le_freak.id, kind="file", path=str(audio_file("b.wav")), now=NOW
    )
    media.move(db, source_id=second.id, direction="up", now=NOW)

    cards = media.exercise_media(db, exercise_id=le_freak.id)
    assert cards[0].group is not None and cards[0].group.id == second.group_id
    assert repo.studio_groups(db) == {le_freak.id: second.group_id}
    assert repo.studio_groups(db, exercise_id=le_freak.id) == {
        le_freak.id: second.group_id
    }
    assert first.group_id != second.group_id
