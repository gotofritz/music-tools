# FastAPI

Shared, and managed by frip: don't edit this file here.

What FastAPI adds to the Starlette rule.

- The database connection, the clock and the random generator are dependencies. Tests pin them with `dependency_overrides`.
- `pydantic` for models. Parse input into them at the edge.
