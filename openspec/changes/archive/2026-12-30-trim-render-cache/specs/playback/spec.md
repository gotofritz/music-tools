## ADDED Requirements

### Requirement: The cache is trimmed when the app starts
When the app is served, the render cache SHALL be trimmed to 1 GB before the first request, deleting the least recently used files first. A render that is read again SHALL count as used then. Nothing outside the cache folder SHALL be touched.

#### Scenario: Over the limit
- **WHEN** the app is served and the cache holds more than 1 GB
- **THEN** the least recently used files are deleted until it holds 1 GB or less

#### Scenario: Under the limit
- **WHEN** the app is served and the cache holds 1 GB or less
- **THEN** nothing is deleted

#### Scenario: Used again
- **WHEN** an old render was played again since it was made
- **THEN** it is kept ahead of renders that were not
