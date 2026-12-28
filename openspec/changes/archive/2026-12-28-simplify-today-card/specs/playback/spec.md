## REMOVED Requirements

### Requirement: Player
**Reason**: Today's card no longer plays anything. The player comes back with the studio.
**Migration**: None for now. The served sound, the waveform's peaks and the cache stay, ready for the studio.

### Requirement: Mixer strip
**Reason**: The mixer is part of the player, which leaves today's card until the studio.
**Migration**: None for now. Each track's saved gain, mute and shift stay on the track.

### Requirement: The speed slider is the exercise's speed
**Reason**: The slider is part of the player, which leaves today's card until the studio.
**Migration**: Type the speed on the card. `POST /exercises/{id}/speed` stays for the studio.
