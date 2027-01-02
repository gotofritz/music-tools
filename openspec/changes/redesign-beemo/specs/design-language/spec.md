# Spec Delta

## Purpose

The one look every page of beemo shares: its colours, type and spacing, the fonts it ships, the contrast it keeps, and the header that names the app and the screen.

## ADDED Requirements

### Requirement: One set of tokens
Every colour, font, size and space that the pages use SHALL come from one stylesheet of named custom properties, which every page loads. No other stylesheet or component SHALL write a colour out in full.

#### Scenario: Loaded everywhere
- **WHEN** today, the catalogue or a studio is opened
- **THEN** the page loads the tokens stylesheet

#### Scenario: No stray colours
- **WHEN** the stylesheets and the studio's components are read
- **THEN** only the tokens stylesheet writes a colour as a hex, rgb or hsl value

### Requirement: Fonts shipped with the app
The pages SHALL use Chakra Petch for labels and JetBrains Mono for data, served by the app with their licences beside them. No page SHALL load a font, a stylesheet or a script from another host.

#### Scenario: Served locally
- **WHEN** a page is opened
- **THEN** its fonts come from the app, and each font's licence is in the same folder

#### Scenario: Nothing from elsewhere
- **WHEN** a page is read
- **THEN** it refers to no stylesheet, font or script on another host

### Requirement: Readable contrast
Every text colour token SHALL have a contrast of at least 4.5:1 against each ground token it is drawn on, and the signal colours (selection, playhead, running, loops) SHALL also differ in lightness, not only in hue.

#### Scenario: Text on its grounds
- **WHEN** the tokens are read
- **THEN** each text and ground pair the stylesheet names has a contrast of at least 4.5:1

### Requirement: The header
Every page SHALL have one header that names the app beemo, links to today and to the catalogue, and marks the screen that is open. On a studio, the header SHALL also show the studio as the open screen. The undo and redo buttons SHALL stay at its right.

#### Scenario: Screen marked
- **WHEN** the catalogue is opened
- **THEN** the header names beemo, links to today and the catalogue, and marks the catalogue as current

#### Scenario: Studio shown
- **WHEN** a studio is opened
- **THEN** the header also shows the studio, marked as current
