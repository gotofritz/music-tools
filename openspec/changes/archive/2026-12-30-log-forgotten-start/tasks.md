# Tasks

## 1. Route

- [x] 1.1 Failing tests in `tests/test_web.py`: `POST /exercises/{id}/done` with an algorithm and nothing running writes the backward line and answers with the day log; with nothing logged today it writes nothing (`make test ARGS="-k done"`)
- [x] 1.2 Add the route over `session.stop_exercise` until they pass
- [x] 1.3 Failing test, then the page: `GET /exercises/{id}/done` shows the five stops and cancel (the no-JavaScript dialog)

## 2. Finder

- [x] 2.1 Failing tests that the finder offers **done** only with nothing running and a line logged today; then the link in `_finder_list.html`
- [x] 2.2 The dialog and its `data-done` handler in `app.js`, checked by hand in the browser: done, a stop, the log shows the line; cancel changes nothing

## 3. Docs and check

- [x] 3.1 A paragraph in `docs/user-guide.md`, "A practice session"
- [x] 3.2 `make qa` passes, with every new scenario referenced by a test

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
