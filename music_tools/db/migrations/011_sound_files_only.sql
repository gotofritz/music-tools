-- Only sound files are attached now. Videos, YouTube links, scores and notes
-- went from the app, and the player chose to delete what was stored of them
-- rather than keep rows no page shows. The files on disk are not touched.
--
-- A set left with no file goes with its drills and markers, as a set does when
-- its last track is removed. They are deleted by hand rather than left to the
-- foreign keys, which a connection may have off.
--
-- The undo journal is cleared: a step from before this could put a deleted row
-- back. It only ever holds the current practice day.

DELETE FROM media_source
WHERE kind != 'file'
   OR lower(path) LIKE '%.mp4'
   OR lower(path) LIKE '%.m4v'
   OR lower(path) LIKE '%.mov'
   OR lower(path) LIKE '%.mkv'
   OR lower(path) LIKE '%.webm'
   OR lower(path) LIKE '%.avi';

DELETE FROM drill
WHERE group_id NOT IN (SELECT group_id FROM media_source WHERE group_id IS NOT NULL);
DELETE FROM marker
WHERE group_id NOT IN (SELECT group_id FROM media_source WHERE group_id IS NOT NULL);
DELETE FROM media_group
WHERE id NOT IN (SELECT group_id FROM media_source WHERE group_id IS NOT NULL);

DELETE FROM undo_row;
DELETE FROM undo_step;
