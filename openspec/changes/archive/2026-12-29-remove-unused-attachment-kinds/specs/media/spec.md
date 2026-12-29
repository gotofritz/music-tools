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

## ADDED Requirements

### Requirement: One box for a sound file
What is typed in the add box SHALL be a path to a sound file. A web address, a sentence, or a path ending in a score's suffix (`.pdf`, `.mscz`) or a video's (`.mp4`, `.m4v`, `.mov`, `.mkv`, `.webm`, `.avi`) SHALL be refused with a message that only sound files are attached.

#### Scenario: Sound file typed
- **WHEN** a `.wav` path is typed
- **THEN** it is attached as a sound file

#### Scenario: Something else typed
- **WHEN** a link, a sentence, a `.pdf` path or a `.mp4` path is typed
- **THEN** it is refused, and the message says only sound files are attached

### Requirement: Retired kinds are deleted
Videos, links, scores and texts attached before this change SHALL be deleted from the database once, when it is upgraded, with any set left with no file and that set's drills and markers. The files on disk SHALL be left alone, and every other row SHALL be kept.

#### Scenario: Stored link, score and text
- **WHEN** the database is upgraded with a link, a score and a text attached
- **THEN** they are gone, and the exercise and its sound files are as they were

#### Scenario: Stored video
- **WHEN** the database is upgraded with a video alone in its set, and another in a set with a sound file
- **THEN** both videos are gone, the first set with its drills and markers, and the second set keeps its sound file

#### Scenario: Files on disk
- **WHEN** the database is upgraded
- **THEN** the deleted attachments' files are still on disk

## REMOVED Requirements

### Requirement: One box for every kind
**Reason**: There is one kind left, so nothing is worked out from what is typed.
**Migration**: Replaced by "One box for a sound file".

### Requirement: YouTube links
**Reason**: Links are no longer attached.
**Migration**: None. A stored link is deleted (see "Retired kinds are deleted").
