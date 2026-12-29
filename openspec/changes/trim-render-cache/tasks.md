# Tasks

## 1. Trim on serve

- [ ] 1.1 Add the 2 GB limit to `music_tools/domain/render.py` and a failing test that `serve` trims an over-full cache, least recently used first, before uvicorn runs (`make test ARGS=tests/test_web_main.py`)
- [ ] 1.2 Call `render.evict` from `serve` so that test passes; a test that an under-limit cache is left alone
- [ ] 1.3 Test that a cache hit refreshes a file's time, so it is kept ahead of older ones (`tests/test_render.py`)
- [ ] 1.4 Say in `docs/user-guide.md` where the cache folder is, that it is safe to delete, and that it is trimmed to 2 GB on start

## 2. Check

- [ ] 2.1 `make qa` passes, including `make scenarios` for the three new scenarios

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
