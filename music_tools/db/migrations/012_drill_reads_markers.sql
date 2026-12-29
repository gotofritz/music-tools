-- A drill reads its set's markers, so it no longer names a Transcribe! export.
-- The drills and their scripts stay; only the path goes, and with it from any
-- journalled image of a drill, so that undoing an older step still fits the table.

ALTER TABLE drill DROP COLUMN marker_path;

UPDATE undo_row SET before = json_remove(before, '$.marker_path')
WHERE tbl = 'drill' AND before IS NOT NULL;
