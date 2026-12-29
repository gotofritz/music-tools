# Proposal

## Why

Every speed, pitch, loop and waveform ever rendered stays in the `cache` folder beside the database, so it only grows (#61). `render.evict()` already drops the least recently used files until the folder fits a size, and has tests, but nothing calls it.

## What Changes

- When the app is served (`make serve`), the render cache is trimmed once, before the first request, to 2 GB: the least recently used files go first.
- A render that is used again counts as recently used, as it already does (a hit touches the file's time).
- Nothing else changes: a trimmed file is rendered again the next time it is asked for, as a deleted one already is.

## Capabilities

### New Capabilities

### Modified Capabilities
- `playback`: the "Disposable cache" requirement gains a size limit, enforced when the app starts.

## Impact

- `music_tools/web/app.py` (`serve`) calls `render.evict(render.cache_dir(), max_bytes=…)`; `music_tools/domain/render.py` gets the limit as a constant.
- `tests/test_web_main.py` or `tests/test_render.py` for the new behaviour.
- `docs/user-guide.md`: a line on the cache folder, that it is safe to delete, and its limit.
- No migration, no new dependency. The limit is a constant, not a setting: one player, one machine.
