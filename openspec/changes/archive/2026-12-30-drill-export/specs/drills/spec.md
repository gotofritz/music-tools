## ADDED Requirements

### Requirement: Downloaded drill
A rendered drill SHALL be served as a download named after the drill, as `<name>.wav`, from the render cache when it is there. Characters a file system refuses SHALL be made hyphens in the file name.

#### Scenario: Named after the drill
- **WHEN** the drill verse is downloaded
- **THEN** the file is verse.wav

#### Scenario: Name a file system refuses
- **WHEN** the drill A/B: slow is downloaded
- **THEN** the file is A-B- slow.wav

#### Scenario: No second render
- **WHEN** a drill that was just rendered is downloaded
- **THEN** it comes from the render cache, with nothing rendered again
