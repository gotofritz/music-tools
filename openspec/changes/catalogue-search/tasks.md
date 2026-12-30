# Tasks

## 1. Matching

- [ ] 1.1 Move the finder's matching into one helper in `views.py`, with the finder's tests still green (`make test ARGS=tests/test_finder.py`)

## 2. Search route

- [ ] 2.1 Failing tests in `tests/test_catalogue_page.py` for searched, too short and archived left out, against `GET /catalogue/search?q=`; then the route and `_catalogue_search.html`
- [ ] 2.2 Failing test that each result links to `/catalogue?module=…&exercise=…`, and that `GET /catalogue?q=` fills the list without JavaScript; then make it pass

## 3. Page

- [ ] 3.1 Include the box above the columns in `catalogue.html`; picking a result loads the columns and empties the box. Checked by hand in the browser
- [ ] 3.2 A line in `docs/user-guide.md` where the catalogue is described

## 4. Check

- [ ] 4.1 `make qa` passes, with every new scenario referenced by a test

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
