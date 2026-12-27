# Phase 11 — Loop scripts

**Supersedes Phase 7 (`../archive/2026-12-27-0237-ff506ae-07-segments.md`) and
the parked Phase 8 (`../archive/2026-12-27-0237-ff506ae-08-loop-editor.md`).** Depends on Phase 5b (one transport, a mixer,
sample-locked tracks) and on the first three steps of Phase 6 (markers as rows,
editable). Wishlist stage: direction now, red/green detail when each step
starts. Not everything here is meant to be built at once; the steps are
ordered so that each one is worth stopping at.

## Goal

Build practice loops in the web page by **writing a short script** against the
tune's markers and tracks, instead of picking a named recipe (`widen`, `solo`,
`build`…) or filling in YAML. The script says what plays, in what order, how
many times, and how loud each track is while it does; the page checks it as it
is typed, draws what it resolves to under the waveform, and plays it.

Eventually this replaces the `loop` CLI command: the same scripts, run from a
file, are its new config format, and the YAML and the drill vocabulary retire.

**Done when** every loop the CLI builds today from a `*.loop.yml` can be written
as a script, rendered from the page, and comes out the same length with the
same silences; and a script no recipe could express — the shrinking-beat
example below — can be written in a few lines.

## Why a language, not more recipes

The CLI's drills compose named steps over a cycle. They are compact, but
nobody remembers exactly what `widen` does on its third pass, and nothing about
a recipe can be tweaked without a new recipe. A small language that is parsed
fixes both: what it does is written down in front of you, and changing it is
editing a line. It also gives one thing three uses — the page, the CLI and the
stored loop are all the same text.

## The model

Everything a script can talk about:

- **Tracks.** A loop is built from one media group (Phase 4): one file, or a
  track set of stems. A script addresses **at most four tracks**. A set of up
  to four is used whole; a bigger set (sets may hold `media.MAX_TRACKS`, eight)
  must name its four in the script's header, and the rest stay silent. Tracks
  are called by their member label, or `t1`…`t4` in set order.
- **Per track:** a **shift** (move it left or right against the others), a
  **level**, **mute** and **solo**. Level, mute and solo can change from one
  passage to the next — that is most of what a script is for.
- **For the whole:** **speed** and **pitch**. One value each for the whole
  loop; they cannot change part-way through and cannot differ between tracks.
- **Markers, across all tracks.** One marker set per group (Phase 6 already
  says markers hang off the group, never a member), of six kinds: **section**,
  **phrase**, **bar**, **beat**, **off beat**, **ad hoc**.

## Decisions

- **Shift is a property of the track, not of the script.** A stem that is 20 ms
  late is late in every loop built from it; correcting it per script would mean
  correcting it in every script. It is stored beside `gain` and `muted` on
  `media_source` as `offset_ms`, set in the mixer strip (drag the lane, or
  nudge ±1 ms / ±10 ms), and applied by both the transport and the renderer.
  Positive means later. Markers stay on the group's timeline; a shifted track
  simply has its audio read `offset_ms` earlier or later at every point, with
  silence where that runs off either end. A per-script override (`shift bass
  +40ms` in the header, for deliberately displaced practice) is cheap to add
  later if it is ever wanted.
- **The base mix is the mixer; a script changes it per passage.** Whatever the
  strip says — gains, mutes — is the starting state. A passage that names no
  track plays the base mix; a passage that names a track sets that track for
  that passage only. So `[BAR2:BAR8]` on its own just plays the tune, and a
  script never has to list every track to change one.
- **Level is a percentage of the mixer's gain**, 0–100, linear. `100` is the
  strip's level, `0` is silent. `-6dB` is accepted too, for anyone who thinks
  that way. Every level change gets a 5 ms ramp, and every pass boundary a
  5 ms fade, so cuts do not click — the CLI's hard silences click on loud
  material, and nobody wants that preserved.
- **Ranges are inclusive of their end unit.** `[BAR2:BAR6]` is from the start
  of bar 2 to the *end* of bar 6; `[BAR2.B1:BAR2.B4]` ends at the end of beat 4.
  That is how a player says it. It is the opposite of the CLI's `[2-6]`, which
  stops where bar 6 begins — so the new language uses `:` and the CLI keeps
  `-`, and nobody can read one as the other. A marker that is a point rather
  than a span (an ad hoc marker, `START`, `END`) names that point at either
  end. An empty range — end before start, which loop arithmetic produces on
  purpose — plays nothing and is not an error.
- **Scripts resolve against marker names at render, never against seconds.**
  The Phase 7 decision, kept: drag a bar line and every script built on it
  follows.
- **One intermediate form: the timeline.** A script compiles, against a score
  and a track list, to a flat list of clips — source start and end, where it
  lands in the output, and a level curve per track. Everything downstream
  reads only that: the server renderer, the drawing under the waveform, the
  duration readout, and (later) live preview in the browser. The parser and
  compiler know nothing about audio; the renderer knows nothing about syntax.
- **A hand-written parser, not a parser library.** The grammar is small and
  indentation-based, and what decides whether the language is pleasant is its
  error messages — line, column, the token, and what was expected, in the
  CLI's voice (`line 3: no bar called BAR19; the score has BAR0–BAR16`). A
  recursive-descent parser over a tokenizer gives full control of that and
  adds no dependency. `lark` is the fallback if the grammar grows past what
  that comfortably holds.
- **Marker generation writes ordinary rows.** Whatever the app derives or
  guesses is draggable and deletable like a tapped marker (the Phase 6 rule),
  and marked as `derived` so regenerating replaces it without touching what
  was placed by hand.
- **Phase 7's segment tables are not built.** A sequence of `(from, to,
  repeat, silent)` rows is the first two lines of a script; storing the script
  as text replaces the table, the click-to-add UI becomes "click a span to
  insert its range at the cursor", and the render-through-the-cache half of
  Phase 7 is kept unchanged.

## The language

A draft. The grammar below is what step 3 starts from and is expected to bend.

### Addresses

| Writes | Means |
| --- | --- |
| `BAR2` | bar 2 (MuseScore numbering: a pickup is `BAR0`) |
| `BAR2.B3` | beat 3 of bar 2 |
| `BAR2.B3&` | the off beat after beat 3 of bar 2 ("three *and*") |
| `PH3` | phrase 3 |
| `A`, `VERSE`, `UP1` | a section or ad hoc marker, by its label |
| `START`, `END` | the start and end of the score (reserved) |
| `[x:y]` | from the start of `x` to the end of `y` |
| `[x]` | the same as `[x:x]` |

Inside a block that iterates bars (`each bar`, below), `B1`…`B4` are relative to
the current bar.

### Statements

```
[BAR2:BAR6] * 8                 # bars 2–6, eight times
[BAR2:BAR8] * 2m                # bars 2–8, for two minutes
[BAR3] silent                   # bar 3's length of silence, all tracks
[BAR2:BAR8] bass=0              # one pass with the bass out
[BAR2:BAR8] solo drums          # one pass with only the drums
let verse = [BAR2:BAR8]         # name a range
verse * 4
```

- `* N` repeats N times; `* 2m` / `* 90s` repeats whole passes until the
  total reaches at least that long (never stops mid-pass — the pulse is the
  point).
- `name=level` sets a track for that passage; `all=level` sets every track.
  `mute x`, `solo x` and `silent` are the same thing in words.
- Statements play top to bottom; a script is a sequence.

### Blocks

```
repeat 8:
    [BAR2:BAR8]  t1=100 t2=100
    [BAR2:BAR8]  t1=0   t2=100
```

A sequence of two passes — both tracks, then the second alone — eight times.

```
repeat n in 1..4:
    [BAR2:BAR8]  t2=100
        t1 each bar: [B1:B{5-n}]=100  [B{6-n}:B4]=0
```

Bars 2–8 four times. Track 2 plays throughout. Track 1 plays a shrinking part
of every bar: all four beats on the first pass, beats 1–3 on the second, 1–2
on the third, beat 1 alone on the fourth, silent for the rest of each bar.

- `repeat N:` repeats a block; `repeat n in a..b:` binds `n` for each pass.
- An indented line under a passage is a **level lane** for one track over that
  passage. `each bar:` makes its ranges relative to every bar of the passage
  (`each beat:` and `each phrase:` likewise); without it, its ranges are
  absolute and must lie inside the passage.
- `{…}` is integer arithmetic on loop variables (`+ - *`, nothing else). There
  are no conditionals and no user functions; if a script wants them, that is
  a sign it should be two scripts.

### Header

```
tracks bass, drums, keys, click   # which four, for a set of more than four
speed 80%                         # default: the exercise's own speed
pitch -2                          # semitones, ±12; default 0
```

Speed accepts the exercise's own tempo dialects (`80%`, `88` as BPM against
`target_bpm`), through `tempo.py`, so a script and the row's slider never
disagree about what a number means.

## Markers

Phase 6 stores Transcribe!'s four kinds. This plan needs six:

| Kind | Phase 6 `kind` | Transcribe! export |
| --- | --- | --- |
| section | `section` | `section` |
| phrase | **new** `phrase` | `section`, label prefixed `ph:` (re-import recognises it) |
| bar | `measure` | `measure` |
| beat | `beat` | `beat` |
| off beat | **new** `offbeat` | not exported when derived; `beat` labelled `&` when placed by hand |
| ad hoc | `textblock` | `textblock` |

`Score.build` grows phrases (spans of bars, closed by the next phrase or the
end) and off beats (points inside a beat). Nothing that already reads a score
has to change: they are new attributes, not new meanings for old ones.

**Generation**, cheapest first, each one a draft to drag straight:

1. **From seeds, no audio analysis.** Two bar markers and a meter give a
   constant-tempo grid: bars across the whole file, beats inside them, off
   beats halfway between beats, a phrase every four bars from the first
   phrase marker. Pure arithmetic, testable to the sample, no dependency —
   and for most studio recordings close enough that dragging a handful of
   bars fixes the rest.
2. **From seeds, refined.** Each derived bar line snapped to the nearest onset
   within a small window, for tunes that drift. Needs an onset picker; this
   is where the Phase 6 spike (`librosa` vs `aubio` vs hand-rolled) decides.
3. **Fully automatic.** A beat tracker places beats and bars from nothing.
   Phase 6's guessing step; nothing here depends on it.

## Schema sketch

```sql
ALTER TABLE media_source ADD COLUMN offset_ms INTEGER NOT NULL DEFAULT 0;

CREATE TABLE loop_script (
  id INTEGER PRIMARY KEY,
  media_group_id INTEGER NOT NULL REFERENCES media_group(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  source TEXT NOT NULL,          -- the script, verbatim
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

Plus Phase 6's `marker.kind` accepting `phrase` and `offbeat`, and a
`derived` flag on `marker`. A script that no longer compiles is still saved —
markers move under it, and the page must open so it can be fixed — with the
error shown instead of the timeline.

## Shape

```
music_tools/domain/loopscript/
    tokens.py      # text → tokens, with line and column
    parse.py       # tokens → AST (dataclasses)
    compile.py     # AST + Score + tracks → Timeline
    timeline.py    # Clip, LevelCurve, Timeline; duration, hashing
music_tools/domain/loop_render.py    # Timeline + member files → wav, via the render cache
music_tools/web/routes/loops.py
music_tools/web/templates/loops/…
```

`mixer.js` grows the offset drag and the timeline drawing; the script editor
itself is a `<textarea>` with a line-number gutter and errors underneath,
posted on a debounce. No editor library.

## Steps

Each is red/green with the Python side tested and the JavaScript checked by
hand, as Phase 5 does. Fixtures are a marker `.txt` and
`AudioSegment.silent` / generated tones; no binary files.

1. **Track offset** *(done)*. `offset_ms` on the member, written through
   `PATCH /media/{id}` like gain; the transport starts each track's source at
   `offset + offset_ms`; the mixer strip shows and edits it. Useful on its
   own — aligning stems by ear — before any script exists.
2. **The new marker kinds and seeded generation.** `phrase` and `offbeat` in
   the schema, in `Score.build` and in the export mapping above; then
   `derive_grid(two bars, meter)` and its route and button. Pinned by a
   round-trip test and by a grid compared against hand-placed markers in a
   fixture.
3. **The language core, pure Python** *(done)*. Tokenizer, parser and compiler for the
   first subset: addresses, ranges, `* N`, `* 2m`, `silent`, `let`, `repeat
   N:`, per-passage `track=level`, `mute`, `solo`, the header. The timeline
   for every example above asserted clip by clip. Error messages asserted
   verbatim, since they are the interface. No database, no audio.
4. **Render** *(done)*. `render_timeline` mixes the members' audio through the
   timeline — offsets, level curves with their ramps, speed and pitch through
   the existing cache renders of each member — into one wav in the render
   cache, keyed by the timeline's hash and the members' content hashes. A
   group of one is the first case; a set of two with one track at 0 the
   second.
5. **Stored scripts and the editor** *(done, first cut)*. `loop_script`, its routes, and the page:
   a script list per group, reached from the card; the editor beside the
   mixer lanes; validate-as-you-type returning the error or the timeline,
   drawn as passes under the waveform with the total duration; **render**
   and the player switches to the result, downloadable. Clicking a marked
   span inserts its range at the cursor.

   *As built:* the editor is a page of its own (`/loops/{id}`), reached from
   a **loops** link on the card, not a panel beside the mixer lanes, and the
   strip of passes is drawn under the script rather than under the waveform.
   Markers are read from a Transcribe! `.txt` named on the loop
   (`loop_script.marker_path`) until Phase 6 stores them on the group.
   Clicking a span to insert it waits for markers on the waveform.
6. **Loop variables and level lanes** *(done; `each bar` only)*. `repeat n in a..b:`, `{…}`, `each
   bar|beat|phrase:` lanes, empty ranges. The shrinking-beat example as the
   acceptance test.

   *As built:* a passage with lanes is split into contiguous clips wherever a
   level changes, the first marked `opens_pass`, so the renderer's 5 ms ramps
   fall exactly on the level changes and the page still counts passes.
   `each beat` and `each phrase` wait for off beats and phrases (step 2); in
   `each bar`, `[B5:B4]` is empty before it is checked for a fifth beat, so
   arithmetic can run a range off the end on purpose.
7. **Parity with the CLI, then its retirement** *(done)*. Every pattern kind and drill
   step the CLI has (`bars`, `beats`, `markers`, `each`, `head`, `tail`,
   `build`, `widen`, `solo`) rewritten as a script, and each pair asserted to
   produce the same spans. The real `loop.yml` configs translated and
   rendered both ways. Then `practice loop FILE.loop --audio … --markers …`
   runs a script from the command line, `uv run loop` prints a pointer to it
   for a release, and `loop.py`'s YAML reader, `expand_drill` and its CLI go.
   `Score` stays — it is the addressing the language compiles against.

   *As built:* the parity is held to spans the old CLI produced, recorded in
   `tests/fixtures/cli_parity.json` before it went: every pattern kind, a
   chained and a silent section, each drill with and without `keep`,
   `reference` and `repeat`, and the repository's `loop.yml` (156 spans),
   which is now `config/example.loop`. Comparing spans after merging
   contiguous runs, rather than rendering both, is what makes a drill's lane
   splits and the CLI's separate sections the same thing. To write the drills
   at all, a `repeat` bound may be a `{…}` sum over an outer variable
   (`repeat s in 2..{5-w}:`). `practice loop` reads snippet markers by
   default, as the CLI did; `--whole` reads them against the whole file, as
   the page does. `Score`'s `report`, `describe` and `resolve` went with the
   CLI; `address` stays, because the score's own tests pin `build` through
   it.
8. **Live preview, optional.** The transport plays a timeline directly —
   scheduling one buffer source per clip per track with gain automation on
   the same `AudioContext` — so editing a level does not wait for a render.
   Only worth it if rendering turns out to be slow on real tunes; step 4's
   render stays the source of truth for the downloadable file.

## Verification

Mark a four-stem tune from two seeded bars and drag the crooked ones straight.
Shift the bass stem until it sits. Write the shrinking-beat script against it,
watch the timeline redraw as `1..4` becomes `1..3`, render it, and play along.
Then translate one real `*.loop.yml` and compare its render with the CLI's.

## Open questions

Each has a default above; all are cheap to flip before step 3.

- **Inclusive ends.** The default follows how a player counts; it does mean
  `[BAR2:BAR6]` and the CLI's `[2-6]` differ by a bar.
- **Duration repeats round up** to the next whole pass. Rounding to nearest is
  the alternative.
- **Level as percent of the mixer** versus an absolute level that ignores the
  strip.
- **Four tracks** as a cap on scripts, while sets stay at eight.
- **Shift per track** only, with no per-script override until one is wanted.

## Out of scope

- `rearrange` and its DSL, as ever — though step 7 makes folding it in
  plausible, since its nested steps are a subset of what scripts express.
- Changing speed or pitch part-way through a loop, or per track.
- Conditionals, functions, or anything else that makes a script a program.
- Any JavaScript framework or editor library.
