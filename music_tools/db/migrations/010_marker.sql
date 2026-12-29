-- A marker is a point in a track set: a section, phrase, bar, beat or off
-- beat, at a time in whole milliseconds. Its counted name (M3, B9) is worked
-- out from the others each time, so only a custom name is kept.

CREATE TABLE marker (
    id INTEGER PRIMARY KEY,
    group_id INTEGER NOT NULL REFERENCES media_group(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('section', 'phrase', 'bar', 'beat', 'offbeat')),
    at_ms INTEGER NOT NULL CHECK (at_ms >= 0),
    name TEXT
);
CREATE INDEX marker_group ON marker(group_id, at_ms);
