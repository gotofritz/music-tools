# Spec Delta

## Purpose

Splits a sound file into bass, drums, vocals and other in the background, lets the player choose between separators, and puts the stems in the track's place in its set.

## ADDED Requirements

### Requirement: Asking for a split
A split SHALL be asked for on a file that is alone in its set. A file in a set with others, a set that already has a split running or waiting, and a machine where splitting is not available SHALL be refused with a message that says why.

#### Scenario: Lone file
- **WHEN** a split is asked for on a file alone in its set
- **THEN** the split is queued and the answer comes back at once

#### Scenario: File in a set with others
- **WHEN** a split is asked for on a file in a set of two
- **THEN** it is refused, and the message says only a file alone can be split

#### Scenario: Already splitting
- **WHEN** a split is asked for on a set whose split is running or waiting for a pick
- **THEN** it is refused, and nothing new is queued

#### Scenario: Not available
- **WHEN** a split is asked for where no separator is installed, or a model has not been downloaded
- **THEN** it is refused, and the message names what is missing and the command that gets it

### Requirement: One split at a time
Splits SHALL run in the background, one at a time across the app, in the order they were asked for. The app SHALL go on answering while one runs.

#### Scenario: Two asked for
- **WHEN** two files are split one after the other
- **THEN** the second starts when the first has ended

### Requirement: The stems
A separator SHALL give four stems, named bass, drums, vocals and other, in that order, each as long as the file. They SHALL be written to the stems folder beside the database, and SHALL never be deleted by the app.

#### Scenario: Four stems
- **WHEN** a split by one separator ends
- **THEN** the stems folder has bass, drums, vocals and other for that file and that separator, each as long as the file

#### Scenario: Same file split again
- **WHEN** a file whose content was split before by a separator is split by it again
- **THEN** the stems already written are used, and the separator does not run

### Requirement: Which separators
The separators SHALL be a fixed list, BS-RoFormer and htdemucs_ft to begin with. With two or more, until the player has picked one, a split SHALL run them all; after a pick it SHALL run the picked one alone, unless the player asks to compare. With one, a split SHALL run it alone.

#### Scenario: First split
- **WHEN** a file is split and no separator has been picked before
- **THEN** both separators run

#### Scenario: After a pick
- **WHEN** a file is split after htdemucs_ft was picked
- **THEN** only htdemucs_ft runs

#### Scenario: Compare again
- **WHEN** a file is split after a pick, with compare both asked for
- **THEN** both separators run

#### Scenario: One left
- **WHEN** the list holds htdemucs_ft alone, and a file is split
- **THEN** only htdemucs_ft runs, and its stems go in without waiting for a pick

#### Scenario: Picked one taken out
- **WHEN** the remembered pick is no longer in the list
- **THEN** a split runs every separator in the list, as before any pick

### Requirement: Stems take the track's place
When a split by one separator ends, its stems SHALL replace the track in its set, as one undo step: four tracks, each with gain 1, not muted, and the track's shift. The set, its label, its markers and its drills SHALL stay as they were, and the track's file SHALL be left on disk.

#### Scenario: Stems in
- **WHEN** a split by one separator ends on a set with markers and a drill
- **THEN** the set has the four stems in place of the track, and the same markers and drill

#### Scenario: Undone
- **WHEN** the stems were put in, and the step is undone
- **THEN** the set has the single track again, as it was, and the stems are still on disk

### Requirement: Picking between two
When a split by two separators ends, it SHALL wait for the player to pick one. Picking SHALL put that separator's stems in, as when one separator ends, and SHALL remember it as the separator to use. The other separator's stems SHALL be left on disk.

#### Scenario: Waiting
- **WHEN** a split by both separators ends
- **THEN** the set still has its single track, and the split waits for a pick

#### Scenario: Picked
- **WHEN** BS-RoFormer is picked
- **THEN** its stems are in the set, the split is over, and the next split runs BS-RoFormer alone

### Requirement: A split that fails
A split that fails SHALL leave the set as it was, and SHALL keep the reason. A split running when the app stops SHALL be failed as interrupted when it starts again. A failed split SHALL be able to be asked for again.

#### Scenario: Separator fails
- **WHEN** the separator stops with an error
- **THEN** the set is as it was, and the split is failed with the reason

#### Scenario: Interrupted
- **WHEN** the app is stopped while a split runs, and started again
- **THEN** the split is failed as interrupted, and can be asked for again

### Requirement: The track changed meanwhile
If the track was replaced or removed, or the set gained a track, before the stems would go in, they SHALL NOT go in, and the split SHALL end saying the track changed.

#### Scenario: Replaced while splitting
- **WHEN** the track's file is replaced while its split runs
- **THEN** the stems are not put in, and the split ends saying the track changed

### Requirement: Splitting from the command line
A file SHALL be split from the command line into a folder, by one separator from the list or by each of them, without the app running and without the database. It SHALL follow the same rules for stems and models as a split in the app, and SHALL exit with an error that says why when it fails.

#### Scenario: Split by hand
- **WHEN** a file is split from the command line by htdemucs_ft into a folder
- **THEN** the folder has bass, drums, vocals and other, each as long as the file, and the database is unchanged

#### Scenario: Every separator
- **WHEN** a file is split from the command line with no separator named
- **THEN** the folder has the four stems of each separator in the list, each in a folder of its own

#### Scenario: Unknown separator
- **WHEN** a separator not in the list is named
- **THEN** it exits with an error that names the separators in the list

### Requirement: Nothing fetched while serving
The app SHALL NOT download a model while it serves. The models SHALL be downloaded by a command run beforehand.

#### Scenario: Model missing
- **WHEN** a model is not on disk
- **THEN** a split that needs it is refused, and nothing is downloaded
