"""Characterisation tests for marker parsing and the score built from it.

The behaviour already exists; these pin it so that a later refactor which
changes it says so.
"""

import click
import pytest

from music_tools.loop import (
    Bar,
    Beat,
    Score,
    modal_beats,
    parse_markers,
)


def bar_named(score, name):
    return next(bar for bar in score.bars if bar.name == name)


# @openspec markers#four-bars-of-four
def test_d51_reads_as_four_bars_of_four_beats(build_score):
    score = build_score("d51")

    assert [bar.name for bar in score.bars] == ["D51", "D52", "D53", "D54"]
    assert [len(bar.beats) for bar in score.bars] == [4, 4, 4, 4]


# @openspec markers#four-bars-of-four
def test_a_bars_own_marker_is_also_its_first_beat(build_score):
    score = build_score("d51")

    first = score.bars[0]
    assert first.beats[0].start == first.start


def test_beats_labelled_in_their_own_right_keep_their_labels(build_score):
    score = build_score("d51")

    assert [beat.label for beat in score.bars[0].beats] == ["D51", "b1", "b2", ""]
    assert score.address("b1") == pytest.approx(0.5)
    assert score.address("b2") == pytest.approx(1.0)


# @openspec markers#named
def test_a_text_block_is_named_by_its_text(build_score):
    score = build_score("d51")

    assert [block.name for block in score.textblocks] == ["JOHN"]
    assert score.address("JOHN") == pytest.approx(2.5)


# @openspec markers#first-marker
def test_the_first_marker_is_shifted_to_the_top_of_the_snippet(build_score):
    score = build_score("d51")

    assert score.bars[0].start == 0.0
    assert score.bars[0].beats[0].raw == pytest.approx(12.0)


# @openspec markers#last-bar
def test_the_last_bar_ends_at_the_snippet_duration(build_score):
    score = build_score("d51")

    assert score.bars[-1].end == pytest.approx(8.0)
    assert score.duration == pytest.approx(8.0)


# @openspec markers#no-gaps
def test_bars_tile_the_snippet_with_no_gaps_or_overlaps(build_score):
    score = build_score("d51")

    slices = score.bar_slices()
    assert slices[0][0] == 0.0
    assert slices[-1][1] == pytest.approx(score.duration)
    for (_, end), (start, _) in zip(slices, slices[1:]):
        assert end == pytest.approx(start)


# @openspec markers#no-gaps
def test_beats_tile_the_snippet_too(build_score):
    score = build_score("d51")

    slices = score.beat_slices()
    assert len(slices) == 16
    assert slices[0][0] == 0.0
    assert slices[-1][1] == pytest.approx(score.duration)
    for (_, end), (start, _) in zip(slices, slices[1:]):
        assert end == pytest.approx(start)


# @openspec markers#closing-barline
def test_a_bar_marker_with_no_beats_closes_the_last_bar(build_score):
    """twoway.txt was marked up by dropping a marker on every barline.

    The final one is a barline to end a span on, not a bar to play.
    """
    score = build_score("twoway")

    assert [bar.name for bar in score.bars] == ["90", "91", "92"]
    assert score.end_marker.name == "93"
    assert score.address("93") == pytest.approx(6.0)


# @openspec markers#closing-barline
def test_the_last_barline_does_not_shorten_the_snippet(build_score):
    """A marker is dropped by hand, so the audio runs a little past it.

    Cutting the score there chops that tail off the loop, which is heard.
    """
    score = build_score("twoway")

    assert score.duration == pytest.approx(7.0)
    assert score.address("END") == pytest.approx(7.0)
    assert bar_named(score, "92").end == pytest.approx(7.0)


# @openspec markers#end-marker
def test_a_marker_labelled_end_truncates_the_score(build_score):
    """Undocumented, and the reason nothing can shadow the reserved END."""
    score = build_score("endmarker")

    assert [bar.name for bar in score.bars] == ["E1", "E2"]
    assert score.duration == pytest.approx(4.0)
    assert score.address("E3") is None


# @openspec markers#past-the-end
def test_a_text_block_past_the_end_is_named_but_still_addressable(build_score):
    """The bare A21 closes the score at 4.0s, and M7 is written after it.

    The snippet stops before the marker does, which is what an export cut
    on a barline does to the hit after it. The block is still a point in
    time a span can end on, so it is kept, and named as being out there.
    """
    score = build_score("pastend")

    assert [block.name for block in score.textblocks] == ["M4", "M7"]
    assert [block.name for block in score.past_the_end] == ["M7"]
    assert score.address("M7") == pytest.approx(5.0)


def test_a_text_block_on_the_end_of_the_score_is_kept(write_markers):
    """It names the same point as END, which a span may still end on."""
    path = write_markers("""
0:00:10.000000 Marker (measure): "A1"
0:00:10.500000 Marker (beat): ""
0:00:11.000000 Marker (beat): ""
0:00:11.500000 Marker (beat): ""
0:00:12.000000 Marker (measure): "A2"
0:00:12.000000 Textblock (yellow):
STOP
""")
    score = Score.build(parse_markers(path), 3.0)

    assert [block.name for block in score.textblocks] == ["STOP"]
    assert score.past_the_end == []
    assert score.address("STOP") == pytest.approx(2.0)


# @openspec markers#uneven-bar
def test_jackson5_has_five_beats_in_a3(build_score):
    score = build_score("jackson5")

    assert [bar.name for bar in score.bars] == ["A1", "A2", "A3", "A4"]
    assert [len(bar.beats) for bar in score.bars] == [4, 4, 5, 4]


# @openspec markers#auto-markers
def test_auto_markers_count_as_beats(write_markers):
    """Transcribe! writes "auto" for beats it worked out rather than tapped."""
    path = write_markers("""
0:00:01.000000 Marker (section): "A1"
0:00:01.500000 Marker (auto): ""
0:00:02.000000 Marker (beat): ""
0:00:02.500000 Marker (auto): ""
0:00:03.000000 Marker (section): "A2"
0:00:03.500000 Marker (beat): ""
0:00:04.000000 Marker (auto): ""
0:00:04.500000 Marker (beat): ""
""")
    score = Score.build(parse_markers(path), 4.0)

    assert [len(bar.beats) for bar in score.bars] == [4, 4]
    assert score.ignored == {}


# @openspec markers#pickup
def test_a_short_first_bar_is_a_pickup_numbered_from_zero(build_score):
    score = build_score("pickup")

    assert score.pickup is True
    assert score.numbered_from == 0
    assert score.address("0") == pytest.approx(0.0)
    assert score.address("1") == pytest.approx(1.0)
    assert score.address("1") == bar_named(score, "A1").start


# @openspec markers#no-pickup
def test_a_loop_with_square_edges_keeps_one_based_numbering(build_score):
    score = build_score("d51")

    assert score.pickup is False
    assert score.numbered_from == 1
    assert score.address("0") is None
    assert score.address("1") == bar_named(score, "D51").start


# @openspec markers#tie
def test_modal_beats_breaks_a_tie_towards_the_longer_count():
    """2+4+4+2 is two full bars between two partial ones, not the other way."""
    bars = [
        Bar(name=str(n), start=0.0, beats=[Beat("", 0.0)] * count)
        for n, count in enumerate([2, 4, 4, 2])
    ]

    assert modal_beats(bars) == 4


def test_modal_beats_on_a_one_plus_four_file_blames_the_short_bar():
    bars = [
        Bar(name=str(n), start=0.0, beats=[Beat("", 0.0)] * count)
        for n, count in enumerate([1, 4])
    ]

    assert modal_beats(bars) == 4


# @openspec markers#another-tune-s-markers
def test_markers_running_past_the_snippet_raise(build_score):
    with pytest.raises(click.ClickException) as error:
        build_score("d51", duration=3.0)

    assert "belong to this snippet" in error.value.message


# @openspec markers#empty-file
def test_an_empty_marker_file_raises(write_markers):
    with pytest.raises(click.ClickException) as error:
        Score.build(parse_markers(write_markers("\n")), 4.0)

    assert "No markers found" in error.value.message


# @openspec markers#beats-only
def test_a_file_with_no_bar_markers_raises(write_markers):
    path = write_markers("""
0:00:01.000000 Marker (beat): ""
0:00:01.500000 Marker (beat): ""
""")

    with pytest.raises(click.ClickException) as error:
        Score.build(parse_markers(path), 4.0)

    assert "No section or measure markers" in error.value.message


# @openspec markers#loose-beats
def test_beats_before_the_first_bar_marker_open_a_pickup(write_markers):
    """A snippet cut mid-bar has its upbeat marked as beats, with no barline."""
    path = write_markers("""
0:00:10.500000 Marker (beat): ""
0:00:11.000000 Marker (measure): "A1"
0:00:11.500000 Marker (beat): ""
0:00:12.000000 Marker (beat): ""
0:00:12.500000 Marker (beat): ""
0:00:13.000000 Marker (measure): "A2"
0:00:13.500000 Marker (beat): ""
0:00:14.000000 Marker (beat): ""
0:00:14.500000 Marker (beat): ""
""")
    score = Score.build(parse_markers(path), 5.0)

    assert [len(bar.beats) for bar in score.bars] == [1, 4, 4]
    assert score.pickup is True
    assert score.numbered_from == 0
    assert score.address("0") == pytest.approx(0.0)
    assert score.address("1") == bar_named(score, "A1").start
    assert score.bars[0].end == pytest.approx(0.5)


# @openspec markers#loose-beats
def test_an_unnamed_bar_after_a_loose_pickup_is_numbered_from_one(write_markers):
    """The implicit pickup is [0], so the bar after it is still [1]."""
    path = write_markers("""
0:00:10.500000 Marker (beat): ""
0:00:11.000000 Marker (measure): ""
0:00:11.500000 Marker (beat): ""
0:00:12.000000 Marker (beat): ""
0:00:12.500000 Marker (beat): ""
0:00:13.000000 Marker (measure): ""
0:00:13.500000 Marker (beat): ""
0:00:14.000000 Marker (beat): ""
0:00:14.500000 Marker (beat): ""
""")
    score = Score.build(parse_markers(path), 5.0)

    assert [bar.name for bar in score.bars] == ["0", "1", "2"]


# @openspec markers#beats-only
def test_a_marker_file_of_beats_alone_is_still_an_error(write_markers):
    path = write_markers("""
0:00:10.500000 Marker (beat): ""
0:00:11.000000 Marker (beat): ""
""")
    with pytest.raises(click.ClickException, match="No section or measure"):
        Score.build(parse_markers(path), 5.0)
