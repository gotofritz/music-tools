-- A marker laid by the grid, and touched by nobody since. Laying the grid again
-- replaces these alone; moving, renaming or retyping one makes it the player's.

ALTER TABLE marker ADD COLUMN laid INTEGER NOT NULL DEFAULT 0 CHECK (laid IN (0, 1));
