-- foreign keys: off
-- A cue is a point in the tune that is not part of the meter; an off beat is
-- only halfway between two beats. Every off beat placed by hand was a cue, so
-- it becomes one; laid off beats stay. SQLite cannot change a CHECK in place,
-- so the table is rebuilt, with foreign keys off (see migrate.py): `loop`
-- refers to `marker` with ON DELETE CASCADE.

-- The drills of a set whose names change are told, once. A migration cannot
-- work the names out, so the note says what it can.
UPDATE drill SET note = CASE
        WHEN note IS NULL OR note = '' THEN ''
        ELSE note || char(10)
    END || 'off beats placed by hand are now cues: O names are now C names'
WHERE group_id IN (SELECT group_id FROM marker WHERE kind = 'offbeat' AND laid = 0);

CREATE TABLE marker_new (
    id INTEGER PRIMARY KEY,
    group_id INTEGER NOT NULL REFERENCES media_group(id) ON DELETE CASCADE,
    kind TEXT NOT NULL
        CHECK (kind IN ('section', 'phrase', 'bar', 'beat', 'offbeat', 'cue')),
    at_ms INTEGER NOT NULL CHECK (at_ms >= 0),
    name TEXT,
    laid INTEGER NOT NULL DEFAULT 0 CHECK (laid IN (0, 1))
);
INSERT INTO marker_new (id, group_id, kind, at_ms, name, laid)
SELECT id, group_id, CASE WHEN kind = 'offbeat' AND laid = 0 THEN 'cue' ELSE kind END,
    at_ms, name, laid
FROM marker;
DROP TABLE marker;
ALTER TABLE marker_new RENAME TO marker;
CREATE INDEX marker_group ON marker(group_id, at_ms);

-- A step from before holds rows with the old kind: undoing it would bring it
-- back. With foreign keys off nothing cascades, so both tables are emptied.
DELETE FROM undo_row;
DELETE FROM undo_step;
