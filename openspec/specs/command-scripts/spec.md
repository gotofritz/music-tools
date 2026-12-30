# command-scripts Specification

## Purpose

A console in the studio that runs a short script once, to edit the set's markers, loops and drills in one undoable step, using the names and ranges drill scripts use.

## Requirements

### Requirement: The console
The studio SHALL have a console under the markers, loops and drills: a text box and a **run** button. Run SHALL apply the script to the set once and SHALL not save its text. The studio SHALL be drawn again with the result, the console empty; an error SHALL leave the text in the box.

#### Scenario: Run
- **WHEN** `M3 += 1s` is run
- **THEN** M3 is a second later, and the markers list shows it

#### Scenario: Not saved
- **WHEN** a script is run and the studio is opened again
- **THEN** the console is empty, and no drill holds the script

### Requirement: Marker commands
`X += t` and `X -= t` SHALL move a marker by an offset, and `X = t` to a time in the tune, where `X` is any name the markers list gives it and `t` a time in `s` or `ms`. `name X "text"` SHALL give it a custom name, and an empty text take it away. `del X` SHALL delete it. A range in place of `X` SHALL do the same to every marker it holds. A move onto another marker's moment SHALL be refused.

#### Scenario: Nudged
- **WHEN** `M3 -= 120ms` is run
- **THEN** M3 is 120 ms earlier

#### Scenario: Moved to a time
- **WHEN** `M3 = 62.5s` is run
- **THEN** M3 is at 62.5 seconds

#### Scenario: Range nudged
- **WHEN** `[M5..M9] += 40ms` is run
- **THEN** every marker from M5 up to the start of M9 is 40 ms later

#### Scenario: Named
- **WHEN** `name M3 "chorus"` is run
- **THEN** M3 is listed as chorus

#### Scenario: Deleted
- **WHEN** `del M3` is run
- **THEN** that marker is gone

#### Scenario: Onto another marker
- **WHEN** a command would move a marker onto another's moment
- **THEN** the run is refused with that line, and nothing changes

### Requirement: Loop and drill commands
`loop [X:Y]` SHALL make the loop on those two markers, and `del loop [X:Y]` delete it. `drill "name" = """text"""` SHALL make the drill with that script, or replace the script of the drill with that name. `del drill "name"` SHALL delete it.

#### Scenario: Loop made
- **WHEN** `loop [M5:M9]` is run
- **THEN** the set has the loop M5 – M9

#### Scenario: Loop deleted
- **WHEN** `del loop [M5:M9]` is run
- **THEN** that loop is gone

#### Scenario: Drill written
- **WHEN** `drill "verse" = """[M1:M4] * 2"""` is run and there is no drill called verse
- **THEN** the set has a drill called verse with that script

#### Scenario: Drill replaced
- **WHEN** the same is run and verse exists
- **THEN** verse's script is replaced

### Requirement: A run is one step
A run SHALL apply its lines in order, each seeing what the lines before it did, and SHALL be one undo step. An error on any line SHALL change nothing, and SHALL say its line, its column and what was wrong.

#### Scenario: Later lines see earlier ones
- **WHEN** `del M3` is run twice in one script
- **THEN** two markers are gone: the first M3, then the one that became M3

#### Scenario: Undone at once
- **WHEN** a run of five lines is undone
- **THEN** all five are taken back in one undo

#### Scenario: Error rolls back
- **WHEN** the third line names a marker that does not exist
- **THEN** the error names line 3 and that name, and the first two lines changed nothing

### Requirement: Drill scripts do not write
A drill script SHALL never change data. A command in a drill script SHALL be an error with its line.

#### Scenario: Command in a drill
- **WHEN** a drill's script holds `M3 += 1s`
- **THEN** the check reports an error on that line and the render changes nothing
