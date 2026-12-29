-- A loop is a span of a track set between two of its markers. A missing start
-- is the set's START and a missing end its END. Its name and times are worked
-- out from the markers each time, so it follows them; it goes with either.

CREATE TABLE loop (
    id INTEGER PRIMARY KEY,
    group_id INTEGER NOT NULL REFERENCES media_group(id) ON DELETE CASCADE,
    start_marker_id INTEGER REFERENCES marker(id) ON DELETE CASCADE,
    end_marker_id INTEGER REFERENCES marker(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL
);
CREATE UNIQUE INDEX loop_ends
    ON loop(group_id, ifnull(start_marker_id, 0), ifnull(end_marker_id, 0));
