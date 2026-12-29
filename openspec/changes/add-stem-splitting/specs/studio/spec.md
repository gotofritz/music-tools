# Spec Delta

## ADDED Requirements

### Requirement: A split in the studio
A set with a split that is queued, running, failed or waiting for a pick SHALL say so above the player, with the separators and how long it has run, or with the reason it failed and a button to split again. It SHALL follow the split without the page being reloaded. The player, the markers and the drills SHALL work as usual meanwhile.

#### Scenario: Running
- **WHEN** the studio of a set whose split is running is opened
- **THEN** it says which separators are running and for how long, and has the player with the single track

#### Scenario: Failed
- **WHEN** the studio of a set whose split failed is opened
- **THEN** it gives the reason and a button to split again

#### Scenario: Followed
- **WHEN** the split's status is asked for while it runs, and again after it ends
- **THEN** the first answer asks to be asked again, and the second does not

### Requirement: Listening before picking
A set whose split waits for a pick SHALL offer each separator's stems to listen to: loading one SHALL put its four stems in the player in place of the track, with the markers still drawn, without saving anything. Each separator SHALL have a button to pick it.

#### Scenario: Waiting for a pick
- **WHEN** the studio of a set whose split waits for a pick is opened
- **THEN** it offers BS-RoFormer and htdemucs_ft, each with a way to listen and a button to pick it

#### Scenario: Listened to
- **WHEN** a separator's stems are loaded to listen to
- **THEN** the player has its four lanes, and the set still has its single track

### Requirement: Stems arrive while open
When stems go in while the studio is open, the player SHALL NOT be reloaded while it plays. The studio SHALL say the stems are in and offer to load them.

#### Scenario: Stems in while open
- **WHEN** the split's status is asked for after its stems went in
- **THEN** the answer says the stems are in, and offers to load them
