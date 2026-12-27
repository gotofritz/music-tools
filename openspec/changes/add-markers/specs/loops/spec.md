## REMOVED Requirements

### Requirement: Markers of a loop
**Reason**: Markers belong to the track set, not to each loop.
**Migration**: The export that a stored loop names is imported into its track set.

## ADDED Requirements

### Requirement: Loops read the markers of their track set
A loop SHALL read its bars, beats and cues from the markers of its track set, whose times are the tune's own. A loop on a set without markers SHALL be shown as a problem that says how to add them.

#### Scenario: No markers yet
- **WHEN** a loop is opened on a set that has no markers
- **THEN** the editor says so and links to where they are made

#### Scenario: Tune with an intro
- **WHEN** the first marker is one second into the tune
- **THEN** bar 1 plays from there

#### Scenario: Loop from before
- **WHEN** a stored loop names an export and its set has no markers
- **THEN** the export is imported into the set and the loop plays as it did
