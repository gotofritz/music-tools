# Spec Delta

## MODIFIED Requirements

### Requirement: Allowed folders
A path SHALL be absolute, exist, and be inside the allowed folders after `..` and links are resolved. They are those in `MUSIC_TOOLS_MEDIA_ROOTS`, or else the home folder and the database's, and always the stems folder beside the database. One pair of quotes around a path SHALL be dropped. The check SHALL run again when a file is served.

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
- **WHEN** `MUSIC_TOOLS_MEDIA_ROOTS` is not set
- **THEN** the home folder and the database's folder are allowed, and nothing else

#### Scenario: Nothing there
- **WHEN** there is no file at the path
- **THEN** it is refused

#### Scenario: Folders narrowed later
- **WHEN** a stored path is no longer in an allowed folder
- **THEN** the file is not served

#### Scenario: Stems folder always allowed
- **WHEN** `MUSIC_TOOLS_MEDIA_ROOTS` names a folder that does not hold the database
- **THEN** a stem in the stems folder is still served

### Requirement: Files are never copied or deleted
An attachment SHALL refer to its file by path. Removing it SHALL leave the file alone. The only files the app SHALL write are the stems it splits, in its stems folder, and it SHALL NOT delete them.

#### Scenario: Removed
- **WHEN** an attachment is removed
- **THEN** the file is still on disk

#### Scenario: Stem removed
- **WHEN** a stem the app wrote is removed from its set
- **THEN** its file is still in the stems folder

## ADDED Requirements

### Requirement: Split from the box
The box that adds a sound file, and the box that edits one, SHALL offer to split it into stems, with an option to compare the separators once one has been picked, while there is more than one. They SHALL offer it only for a file alone in its set, and only where splitting is available. The file SHALL be saved first, and the split asked for after.

#### Scenario: Added and split
- **WHEN** a sound file is added with split ticked
- **THEN** it is attached, and a split of its set is queued

#### Scenario: Refused file is not split
- **WHEN** a file outside the allowed folders is added with split ticked
- **THEN** it is refused, and nothing is queued

#### Scenario: No compare with one separator
- **WHEN** the list holds one separator, and the add box is opened
- **THEN** it offers to split, with no option to compare

#### Scenario: Not offered
- **WHEN** the edit box of a track in a set of two is opened, or splitting is not available
- **THEN** it has no split option
