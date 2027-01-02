# Spec Delta

## ADDED Requirements

### Requirement: Running card readout
Above the running card's fields, a readout SHALL show the time since the line started, the speed and the BPM it works out to. The time SHALL count on while the page is open; without JavaScript it SHALL show the time when the page was drawn.

#### Scenario: Readout
- **WHEN** a line for an exercise at 66% of 133 BPM started 12 minutes before the page is drawn
- **THEN** the card's readout shows 12:00 elapsed, 66% and 87.8 BPM
