-- A track can sit a little early or late against the others: stems bounced
-- with different latencies, a click that was never quite on. The shift is a
-- property of the recording, not of any loop built from it, so it lives on the
-- member beside its gain. Positive is later.

ALTER TABLE media_source ADD COLUMN offset_ms INTEGER NOT NULL DEFAULT 0;
