-- The undo journal: one row per step, and the rows each step touched, as they
-- were before it. Not practice history: only the current practice day's steps
-- are kept (domain/undo.py prunes the rest). `kind` says which stack a step is
-- on: `undo`, or `redo` once it has been undone.
CREATE TABLE undo_step (
    id INTEGER PRIMARY KEY,
    label TEXT NOT NULL,
    day TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('undo', 'redo')),
    created_at TEXT NOT NULL
);

CREATE TABLE undo_row (
    id INTEGER PRIMARY KEY,
    step_id INTEGER NOT NULL REFERENCES undo_step (id) ON DELETE CASCADE,
    tbl TEXT NOT NULL,
    row_id INTEGER NOT NULL,
    -- the row as JSON, or NULL for a row the step added
    before TEXT,
    UNIQUE (step_id, tbl, row_id)
);
