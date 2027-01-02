# media Specification

## Purpose

Attaches to an exercise the sound files it is practised from, with several able to form one track set.

## Requirements

### Requirement: Kinds of attachment
An attachment SHALL be a sound file, carried by its path. A video file, a link, a score or a text SHALL be refused, and so SHALL a missing path.

#### Scenario: Each kind
- **WHEN** a sound file is attached
- **THEN** it holds its path

#### Scenario: Unknown or incomplete
- **WHEN** the kind is not a sound file, or its path is missing
- **THEN** it is refused

### Requirement: Allowed folders
A path SHALL be absolute, exist, and be inside the allowed folders after `..` and links are resolved. They are those in `BEEMO_MEDIA_ROOTS`, or else in `MUSIC_TOOLS_MEDIA_ROOTS`, or else the home folder and the database's. One pair of quotes around a path SHALL be dropped. The check SHALL run again when a file is served.

#### Scenario: Outside
- **WHEN** a path is outside the folders, or leaves them through `..`
- **THEN** it is refused

#### Scenario: Relative
- **WHEN** a path is relative
- **THEN** it is refused

#### Scenario: Pasted with quotes
- **WHEN** a path is in a matching pair of quotes
- **THEN** it is read without them

#### Scenario: Default folders
- **WHEN** neither `BEEMO_MEDIA_ROOTS` nor `MUSIC_TOOLS_MEDIA_ROOTS` is set
- **THEN** the home folder and the database's folder are allowed, and nothing else

#### Scenario: Nothing there
- **WHEN** there is no file at the path
- **THEN** it is refused

#### Scenario: Folders narrowed later
- **WHEN** a stored path is no longer in an allowed folder
- **THEN** the file is not served

#### Scenario: Old setting
- **WHEN** only `MUSIC_TOOLS_MEDIA_ROOTS` is set
- **THEN** the folders it names are allowed, and nothing else

### Requirement: Files are never copied or deleted
An attachment SHALL refer to its file by path. Removing it SHALL leave the file alone.

#### Scenario: Removed
- **WHEN** an attachment is removed
- **THEN** the file is still on disk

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

### Requirement: Names and mix
An attachment and a set SHALL each take a label. A track SHALL keep its gain (0 to 2), whether it is muted, and its shift against the set (up to 5 seconds either way, positive being later). Values outside SHALL be refused.

#### Scenario: Named and mixed
- **WHEN** a track gets a label, a gain and a mute
- **THEN** they are kept

#### Scenario: Gain out of range
- **WHEN** a gain is above 2 or below 0
- **THEN** it is refused

#### Scenario: Shifted
- **WHEN** a track is shifted by up to 5 seconds
- **THEN** the shift is kept, and a bigger one is refused

### Requirement: Order
An exercise's attachments SHALL be shown in the order they were added, a set as one, and each SHALL be movable one place up or down.

#### Scenario: Moved up
- **WHEN** an attachment is moved up
- **THEN** it changes places with the one before it

#### Scenario: Already first
- **WHEN** the first is moved up
- **THEN** nothing changes

### Requirement: Replace
An attachment SHALL be able to point at another value of its own kind, keeping its label, mix and place, under the same rules as a new one.

#### Scenario: New file for a track
- **WHEN** a track's path is changed
- **THEN** it plays the new file with the same label and mix

#### Scenario: Refused
- **WHEN** the new file is outside the folders, missing, already on the exercise or not as long as its set
- **THEN** the attachment stays as it was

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
