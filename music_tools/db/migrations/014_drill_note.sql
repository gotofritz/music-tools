-- A note on a drill when its set's markers are renumbered, renamed, retyped or
-- deleted: one line per change, so the player checks the script still plays
-- what they meant. Cleared when the drill is saved or the note dismissed.

ALTER TABLE drill ADD COLUMN note TEXT;
