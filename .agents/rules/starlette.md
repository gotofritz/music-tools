# Starlette

Shared, and managed by frip: don't edit this file here.

- Routes stay thin: parse, call the domain, choose the response. They are the only code that knows HTTP.
- The domain raises plain exceptions; the web layer turns them into status codes.
- `create_app(...)` takes its settings, such as the database's path. No app or connection at import.
- The database connection, the clock and the random generator are made in one module and passed on. Nothing else calls `datetime.now()` or `random`.
- HTML comes from Jinja2 templates.

### Data

- SQL is in one module: SQL in, models out. It decides nothing and opens no transaction; the domain does, one for each operation.
- Migrations are append-only. Never edit one that was merged; add one.

### Access

- An app without a login binds to `127.0.0.1` only. Ask before it listens anywhere else.
- Files are served only from the folders the settings allow, checked at each request.

### Tests

- `TestClient` on `create_app(...)`, with a database, a clock and a random generator of its own.
