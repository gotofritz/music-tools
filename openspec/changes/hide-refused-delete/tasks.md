# Tasks

## 1. The card offers delete only when it works

- [ ] 1.1 Failing test in `tests/test_catalogue_page.py` for `catalogue#no-delete-on-the-card`: an exercise with a log line, and its module, are shown with no delete form and with archive; a never-practised exercise and an empty module still have delete (`make test ARGS="-k delete"` red, then green)
- [ ] 1.2 `web/views.py`: say in the catalogue context whether the chosen exercise and the chosen module can be deleted, from `repo.count_entries_for_exercise` (archived rows of the module counted); verified by 1.1
- [ ] 1.3 `_catalogue_card.html` and `_catalogue_exercises.html`: draw the delete form only when it can be; verified by 1.1
- [ ] 1.4 Keep `test_catalogue_nothing_in_the_log_is_deleted` as the `catalogue#in-the-log` test, so the refusal stays guarded (`make test ARGS="-k in_the_log"` green)

## 2. Docs and checks

- [ ] 2.1 `docs/user-guide.md`: the delete paragraph says the button is not there for anything the day log has a line for
- [ ] 2.2 Check by hand in the browser: a practised exercise's card has archive and no delete; a new one has both
- [ ] 2.3 `make qa` green

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
