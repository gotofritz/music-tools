# Tasks

Tests first in each: a failing route or domain test, then the code. Each test names its scenario
with `# @openspec`.

## 1. Domain

- [ ] 1.1 `session.switch_exercise` (finish or discard, then start, in one transaction); domain tests in `tests/test_session.py` for a stop, for discard, and that a refused start leaves the running line as it was
- [ ] 1.2 The finder read: live exercises matching `q` (3+ characters, case aside), in a module or not, due first; tests for `today-page#empty-until-asked`, `#typed`, `#module-chosen` and `#both`

## 2. The finder

- [ ] 2.1 `GET /picker?q=&module=` answers the finder list; the finder (box, menu, list) under the date, at reading width; route tests, `#picked`, and a page test that the card has no full-width rule
- [ ] 2.2 Remove START (`POST /entries`), `/picker/{slug}`, the module buttons and the `picker_open` state, and their tests

## 3. The running card and switching

- [ ] 3.1 The running card under the finder, without the player; remove the playback tests for `#one-file`, `#track-set`, `#no-javascript`, `#saved-mix`, `#shift`, `#starts-at-the-ratio`, `#moved` and `#no-target` that draw the player, keeping the route tests; migrate the tests for `#five-stops`, `#discard`, `#text-edited`, `#media-edited`, `#drills` and `today-page#end#brought-back`
- [ ] 3.2 `POST /entries/{id}/switch` and the switch dialog; route tests for `#switched-with-a-stop`, `#switched-with-discard` and `#switch-cancelled` (the dialog's cancel posts nothing)

## 4. Docs and checks

- [ ] 4.1 `docs/user-guide.md`: today's card, the finder and switching; README if it mentions START
- [ ] 4.2 Check by hand in a browser: type, choose a module, pick, switch with each kind of ending, cancel, END and back

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, so `make scenarios` passes, then mark the PR ready for review.
