# Spec Delta

## MODIFIED Requirements

### Requirement: Kinds of attachment
An attachment SHALL be a sound file, carried by its path. A video file, a link, a score or a text SHALL be refused, and so SHALL a missing path.

#### Scenario: Each kind
- **WHEN** a sound file is attached
- **THEN** it holds its path

#### Scenario: Unknown or incomplete
- **WHEN** the kind is not a sound file, or its path is missing
- **THEN** it is refused

### Requirement: A file once per exercise
A file SHALL be attached to an exercise only once, however its path is spelled. Another exercise MAY use it.

#### Scenario: Same file again
- **WHEN** a file is attached again, with another spelling of its path or into a set
- **THEN** it is refused

#### Scenario: Another exercise
- **WHEN** another exercise attaches the same file
- **THEN** it is accepted

#### Scenario: After removal
- **WHEN** the file was removed from the exercise
- **THEN** it can be attached again

### Requirement: Track sets
Every file SHALL be in a set, alone at first. A set SHALL hold at most eight files whose lengths differ by no more than 0.25 seconds. A set with nothing left in it SHALL be removed.

#### Scenario: Second track
- **WHEN** a file is added to another's set
- **THEN** the two are one set, in the order they were added

#### Scenario: Full
- **WHEN** a ninth file is added
- **THEN** it is refused

#### Scenario: Another length
- **WHEN** a file of another length is added
- **THEN** it is refused and the message names it

#### Scenario: Length unreadable
- **WHEN** the length of a file cannot be read
- **THEN** it does not join the set

#### Scenario: Not a file
- **WHEN** a link or a text is added to a set
- **THEN** it is refused

#### Scenario: Last track removed
- **WHEN** the last file of a set is removed
- **THEN** the set is gone

### Requirement: Order
An exercise's attachments SHALL be shown in the order they were added, a set as one, and each SHALL be movable one place up or down among those shown.

#### Scenario: Moved up
- **WHEN** an attachment is moved up
- **THEN** it changes places with the one shown before it

#### Scenario: Already first
- **WHEN** the first is moved up
- **THEN** nothing changes

## ADDED Requirements

### Requirement: One box for a sound file
What is typed in the add box SHALL be a path to a sound file. A web address, a sentence, or a path ending in a score's suffix (`.pdf`, `.mscz`) or a video's (`.mp4`, `.m4v`, `.mov`, `.mkv`, `.webm`, `.avi`) SHALL be refused with a message that only sound files are attached.

#### Scenario: Sound file typed
- **WHEN** a `.wav` path is typed
- **THEN** it is attached as a sound file

#### Scenario: Something else typed
- **WHEN** a link, a sentence, a `.pdf` path or a `.mp4` path is typed
- **THEN** it is refused, and the message says only sound files are attached

### Requirement: Retired kinds stay stored
Videos, links, scores and texts attached before this change SHALL stay in the database untouched, and SHALL not be shown, played or offered for editing. A set holding a video SHALL be hidden whole, with its drills and markers.

#### Scenario: Stored link
- **WHEN** an exercise has a link attached from before
- **THEN** its card and the today page do not show it, and the row is still in the database

#### Scenario: Stored video
- **WHEN** an exercise has a video attached from before
- **THEN** neither it nor its set is shown, and its studio is not found

## REMOVED Requirements

### Requirement: One box for every kind
**Reason**: There is one kind left, so nothing is worked out from what is typed.
**Migration**: Replaced by "One box for a sound file".

### Requirement: YouTube links
**Reason**: Links are no longer attached.
**Migration**: None. A stored link is kept in the database and not shown.
