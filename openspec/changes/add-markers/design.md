# Design: markers in the app

## Context

A loop names a Transcribe! export, and `parse_markers` and `Score.build` (`music_tools/loop.py`)
turn it into bars, beats and cues. The player has one position shared by every track of a set,
draws a waveform for each, and plays at half speed.

## Decisions

- **Markers belong to the track set.** Eight stems of one tune share one bar line. Markers for each
  file would mean marking the tune eight times. A lone file is a set of one. A tap lands on the
  position the tracks share, so tapping does not need to know how many are playing.
- **They become rows, and the file becomes an import format.** Rows and `parse_markers` give the same
  `(seconds, kind, label)` entries to `Score.build`, so nothing after it changes. `build` shifts every
  time back by the first marker's, which is right for a snippet and wrong for a tap: it gets a
  `shift` argument, 0 for markers made in the app.
- **`kind` keeps Transcribe!'s words** where it has one (`section`, `measure`, `beat`, `textblock`), so
  the export is a straight mapping. The two new kinds:

  | Kind | Export |
  | --- | --- |
  | `phrase` | a `section` whose label starts with `ph:`, recognised on import |
  | `offbeat` | not exported when the grid laid it; a `beat` labelled `&` when placed by hand |

- **The grid writes ordinary rows**, marked `derived`, so that laying it again replaces only those.
  It is arithmetic: constant tempo, off beats half way between beats. That is close enough for most
  studio recordings, and dragging a few bars fixes the rest.
- **Taps are sent in batches.** Four bars is four events in two seconds.
- **A tap is stored a little earlier than it arrives**, by a delay that can be adjusted.

## Schema sketch

```sql
CREATE TABLE marker_source (
  id INTEGER PRIMARY KEY,
  media_group_id INTEGER NOT NULL REFERENCES media_group(id) ON DELETE CASCADE,
  origin TEXT NOT NULL,             -- 'transcribe' | 'app'
  imported_from TEXT,               -- the .txt it came from, if any
  offset_seconds REAL NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE marker (
  id INTEGER PRIMARY KEY,
  source_id INTEGER NOT NULL REFERENCES marker_source(id) ON DELETE CASCADE,
  at_seconds REAL NOT NULL,
  kind TEXT NOT NULL,
  label TEXT NOT NULL DEFAULT '',
  derived INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX marker_order ON marker(source_id, at_seconds);
```

## Open questions

- Guessing beats and bars from the sound is a timeboxed spike of its own: `librosa` is accurate and
  heavy (numpy, scipy, numba), against `aubio` or a simple onset picker, which could also snap the grid
  to tunes that drift. If none places bars well enough on real tunes, tapping stays the way in.
- A stored loop whose export is gone when the migration runs: its set stays without markers, and the
  loop says so.

## Out of scope

Chord and key detection, and aligning a tune to a click.
