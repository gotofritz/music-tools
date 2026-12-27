## ADDED Requirements

### Requirement: Phrases and off beats
A script SHALL name a phrase as `PH3` and an off beat as `BAR2.B3&`, wherever it can name a bar or a beat. `each phrase` and `each beat` SHALL work like `each bar`.

#### Scenario: Phrase
- **WHEN** a script says `[PH3]`
- **THEN** it plays the third phrase

#### Scenario: Off beat
- **WHEN** a range starts at `BAR2.B3&`
- **THEN** it starts half way through beat 3 of bar 2
