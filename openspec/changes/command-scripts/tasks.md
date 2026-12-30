# Tasks

## 1. Language

- [ ] 1.1 Tokens: `+=`, `-=` and triple-quoted strings, with failing tests first in `tests/test_loopscript.py`
- [ ] 1.2 `loopscript/commands.py`: parse each command form into a command value, reusing the range parser; tests for every form and for errors with line and column
- [ ] 1.3 A command in a drill script is an error (`drills.check`), with its test

## 2. Running

- [ ] 2.1 `domain/console.py`: apply commands in order inside one `undo.step`, resolving names against the score as it is after each line; tests for each scenario in the spec, including roll back and one undo (`make test ARGS=tests/test_console.py`)
- [ ] 2.2 Add the console's public write to `test_undo.py`'s check that every public write is a step

## 3. Studio

- [ ] 3.1 `POST /studio/{group}/console`: run, then answer with the markers, loops and drills lists out of band, or the error; route tests
- [ ] 3.2 `_console.html` beside the drills box, checked by hand in the browser
- [ ] 3.3 "Console" in `docs/user-guide.md`, and the studio line in AGENTS.md's Architecture

## 4. Check

- [ ] 4.1 `make qa` passes, with every new scenario referenced by a test

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
