"""The app factory, and the launcher `make serve` calls (`web/__main__.py`).

`create_app(db_path)` takes a path rather than reading the environment, so a
test gets a database of its own without setting `BEEMO_DB` and two apps
in one process cannot end up sharing one.
"""

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from beemo.db.connection import open_db
from beemo.db.migrate import migrate
from beemo.domain import render as renders
from beemo.web.deps import STATIC, is_htmx, render, wants_data
from beemo.web.routes import (
    catalogue,
    drills,
    exercises,
    loops,
    markers,
    media,
    practice,
    studio,
    undo,
)

logger = logging.getLogger(__name__)


def create_app(db_path: str | Path, *, prerender: bool = False) -> FastAPI:
    """A practice app over one database file, migrated to the current schema.

    `prerender` renders a file at the common speeds when it is attached
    (`routes/media.py`). `serve` turns it on; a test leaves it off unless it is
    the thing under test, so attaching in a test does not fill a cache.
    """
    app = FastAPI(title="practice", docs_url=None, redoc_url=None)
    app.state.db_path = Path(db_path)
    app.state.prerender = prerender

    conn = open_db(db_path)
    try:
        migrate(conn)
    finally:
        conn.close()

    app.mount("/static", Revalidated(directory=STATIC), name="static")
    app.add_exception_handler(HTTPException, refused)
    app.include_router(practice.router)
    app.include_router(catalogue.router)
    app.include_router(exercises.router)
    app.include_router(media.router)
    app.include_router(drills.router)
    app.include_router(studio.router)
    app.include_router(markers.router)
    app.include_router(loops.router)
    app.include_router(undo.router)
    app.middleware("http")(undo_changed)
    return app


class Revalidated(StaticFiles):
    """Static files the browser checks again on every load, by their ETag.

    Without a Cache-Control a browser may keep a script for hours after it
    changed, and run it against a page that moved on.
    """

    def file_response(self, *args, **kwargs) -> Response:
        """The file, with a header that makes the browser ask again."""
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


async def undo_changed(request: Request, call_next) -> Response:
    """Tell the page to redraw the undo buttons after any write that succeeded.

    Every write is an undo step, so any successful POST, PATCH or DELETE may
    have changed what the buttons say. Undo and redo reload the page instead.
    """
    response = await call_next(request)
    if (
        request.method not in ("GET", "HEAD")
        and response.status_code < 400
        and request.url.path not in ("/undo", "/redo")
    ):
        response.headers["HX-Trigger"] = "undo-changed"
    return response


def refused(request: Request, exc: Exception) -> Response:
    """A refusal the player can read, instead of the JSON nobody sees.

    A mistyped path, a set that will not take another track: the domain wrote
    a sentence about it, and the routes turned it into a status code. As JSON
    it reached nobody — HTMX throws a 4xx body away by default, so the click
    did nothing at all and the page said nothing about why. The status is
    unchanged; only the body is. HTMX is told to put it in the page's problem
    slot rather than in the list the write was aimed at, so what is already on
    screen stays there, and a browser with no JavaScript gets the same message
    as a page.
    """
    assert isinstance(exc, HTTPException)  # the only class this is registered for
    logger.warning(
        "%s %s refused %d: %s",
        request.method,
        request.url.path,
        exc.status_code,
        exc.detail,
    )
    if wants_data(request):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    if is_htmx(request):
        return HTMLResponse(
            render("_problem.html", problem=exc.detail),
            status_code=exc.status_code,
            headers={"HX-Retarget": "#problem", "HX-Reswap": "outerHTML"},
        )
    return HTMLResponse(
        render("problem.html", problem=exc.detail, status=exc.status_code, modules=[]),
        status_code=exc.status_code,
    )


def serve(
    db_path: str | Path,
    *,
    host: str = "127.0.0.1",
    port: int = 8567,
    open_browser: bool = True,
) -> None:
    """Run the app on the loopback interface. One machine, one user, no auth.

    The browser is launched before `uvicorn.run` blocks, which is a race the
    browser loses every time: starting one takes far longer than binding a
    socket does.

    Every request is logged, and a refusal with its reason: a save that did
    not happen has to leave a line in the terminal running this.
    """
    import webbrowser

    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")
    renders.evict(renders.cache_dir(), max_bytes=renders.MAX_CACHE_BYTES)
    app = create_app(db_path, prerender=True)
    if open_browser:
        webbrowser.open(f"http://{host}:{port}/")
    uvicorn.run(app, host=host, port=port, log_level="info")
