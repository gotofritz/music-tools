# Tasks

Tests first in each: a failing route or domain test, then the code. `make qa` at the end of each
group. Each test names its scenario with `# @openspec`.

## 1. Modules page

- [ ] 1.1 `catalogue.add_module` with a test that a taken name raises `InUse` and the position defaults to last; verify with `make test ARGS=tests/test_catalogue.py`
- [ ] 1.2 `GET /modules` listing live modules with counts and the archived apart, and a nav link, with route tests for `modules-page#counts` and `#archived-apart`; verify with `make test ARGS="tests/test_web.py -k modules"`
- [ ] 1.3 `POST /modules`, with route tests for `#added` and `modules-page#add-a-module#name-taken`, plain form and HTMX
- [ ] 1.4 In-place edit of name, log group and position (`PATCH|POST /modules/{id}`), with route tests for `#renamed`, `#log-group-and-position` and `modules-page#edit-a-module-in-place#name-taken`
- [ ] 1.5 Archive and restore (`POST /modules/{id}/archive` and `/restore`), with route tests for `#archived` and `#restored`
- [ ] 1.6 Delete (`POST /modules/{id}/delete`, `force` from the confirmed button), with route tests for `#empty`, `#with-rows` and `#in-the-log`

## 2. Module page

- [ ] 2.1 Due date and count edited in place, joining `EDITABLE`, with route tests for `module-page#due-date-and-count` and `#bad-count`
- [ ] 2.2 Archived rows under the queue with restore and delete (`POST /exercises/{id}/restore` and `/delete`), with route tests for `#listed-apart`, `#restored`, `#restore-refused`, `#deleted` and `#delete-refused`

## 3. Docs and check

- [ ] 3.1 `docs/user-guide.md`: setting up modules, archived rows, due date and count in the page; verify each new control is described
- [ ] 3.2 Check by hand in a browser, with and without JavaScript: add, rename, archive, restore and delete a module; edit a due date and count; restore and delete an archived row

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, so `make scenarios` passes, then mark the PR ready for review.
