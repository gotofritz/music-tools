-- A stored script is a drill: "loop" is to name a span between two markers on
-- the track set. Renamed in place, so every script written before stays.

ALTER TABLE loop_script RENAME TO drill;
DROP INDEX loop_script_group;
CREATE INDEX drill_group ON drill(group_id, name);
