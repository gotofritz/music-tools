# Proposal

## Why

Fixing a set's markers, loops and drills is all clicks and drags today: nudging fifteen markers by the same offset, or making the eight loops of a verse, is fifteen or eight separate edits (#68). A short script run once, like a console, does it in one go and can be undone in one go. Drill scripts stay what they are, a description of sound, so rendering never changes data.

## What Changes

- A **console** in the studio, under the markers, loops and drills: a text box and a **run** button. What is typed is run once against the set and is not saved.
- Commands, one per line, using the names and ranges drill scripts already use:
  - `M3 += 2.933s`, `M3 -= 120ms`: move a marker by an offset. `M3 = 62.5s`: move it to a time in the tune.
  - `name M3 "chorus"`: give a marker a custom name; `name M3 ""` takes it away.
  - `del M3`: delete a marker.
  - `loop [M5:M9]`: make the loop on those two markers. `del loop [M5:M9]` deletes it.
  - `drill "verse" = """…"""`: make the drill, or replace its script. `del drill "verse"`.
  - `[M5..M9] += 40ms` and `del [B9:B12]`: the same for every marker a range holds.
- A run is all or nothing, and one undo step labelled with what it did. Any error, with its line and column, changes nothing.
- Each line sees what the lines before it did: after `del M3`, the bar that was M4 is M3.
- A drill script that holds a command is an error, as it is today for anything it cannot read.

## Capabilities

### New Capabilities
- `command-scripts`: the studio console, its commands, and how a run is checked, applied and undone.

### Modified Capabilities

## Impact

- `music_tools/domain/loopscript/`: `tokens.py` gains `+=`, `-=` and triple-quoted strings; a new `commands.py` parses a command script into a list of commands, reusing the range parser and the score's names.
- `music_tools/domain/console.py` (new): runs the commands through `markers`, `loops` and `drills`, inside one `undo.step`.
- `music_tools/web/routes/studio.py` and a `_console.html` template: the box and **run**. A run reloads the studio (`HX-Refresh`), as undo does, since it can touch every list and the open drill; an error goes to the problem slot.
- `docs/user-guide.md`: a "Console" section under the studio.
- No migration: every command is an existing write.
