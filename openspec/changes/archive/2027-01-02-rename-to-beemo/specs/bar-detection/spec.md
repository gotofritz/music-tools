## MODIFIED Requirements

### Requirement: The detector
The app SHALL find beat-this in the folder named by `BEEMO_BEAT_THIS`, or else by `MUSIC_TOOLS_BEAT_THIS`, or else in `~/.local/share/beemo/beat-this`: its binary and its model. `make beat-this` SHALL install it there, once. The app SHALL fetch nothing from the network to detect.

#### Scenario: Installed
- **WHEN** the folder holds the binary and the model
- **THEN** detection is available

#### Scenario: Not installed
- **WHEN** the folder or either file is missing
- **THEN** detection is unavailable, and the message names `make beat-this`

#### Scenario: Old setting
- **WHEN** only `MUSIC_TOOLS_BEAT_THIS` is set
- **THEN** beat-this is looked for in the folder it names
