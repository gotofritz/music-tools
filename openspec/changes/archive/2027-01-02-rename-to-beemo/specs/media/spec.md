## MODIFIED Requirements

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
