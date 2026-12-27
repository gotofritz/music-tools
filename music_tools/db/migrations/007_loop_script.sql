-- A loop is a script, stored as the text it was written as, against one media
-- group: its markers and its tracks. It resolves against marker names when it
-- is rendered, never against seconds, so a script survives its markers being
-- moved — and is saved even when it does not compile, so the page can open to
-- fix it. docs/plans/11-loop-script.md.
--
-- Until Phase 6 stores markers, a loop names the Transcribe! export it reads
-- them from; `marker_path` goes when the group has markers of its own.

CREATE TABLE loop_script (
  id INTEGER PRIMARY KEY,
  group_id INTEGER NOT NULL REFERENCES media_group(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT '',
  marker_path TEXT NOT NULL,     -- absolute, inside the media roots
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE INDEX loop_script_group ON loop_script(group_id, name);
