# bar-detection Specification

## Purpose

Finds a track set's beats and downbeats in its audio, with a detector the player installed
once, so that markers can be laid from them.

## Requirements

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

### Requirement: What is detected
Detection SHALL run on the set as the player hears it: every track that is not muted, at its offset and gain, mixed to one file. It SHALL give the times of the beats and which of them are downbeats, in milliseconds from the start of the tune.

#### Scenario: Muted track left out
- **WHEN** a set has a muted track
- **THEN** the audio detected is the other tracks mixed

#### Scenario: Beats and downbeats
- **WHEN** the detector answers with beats, some marked as downbeats
- **THEN** detection gives each beat's time, and the downbeats among them

### Requirement: Detection is cached
A detection SHALL be kept in the render cache, keyed by the audio it ran on and the detector's model, so detecting the same set again SHALL not run the detector again. Changing a track, its offset, its gain or its mute SHALL detect anew.

#### Scenario: Again
- **WHEN** a set is detected twice with nothing changed
- **THEN** the detector runs once

#### Scenario: Track changed
- **WHEN** a track is muted between two detections
- **THEN** the detector runs again

### Requirement: Detection that fails
A detector that fails, or answers with something that is not beats, SHALL be refused with a message that says what went wrong. Nothing SHALL be written.

#### Scenario: Detector fails
- **WHEN** the detector exits with an error
- **THEN** detection is refused, naming the error, and the markers are as they were
