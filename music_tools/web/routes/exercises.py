"""An exercise's tempo: the player's speed slider, and the live preview.

Editing the rest of an exercise is the catalogue's (`routes/catalogue.py`).
"""

import sqlite3
from datetime import datetime

from fastapi import APIRouter, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse

from music_tools.db import repository as repo
from music_tools.domain import catalogue
from music_tools.domain.tempo import format_tempo, parse_tempo, write_ratio
from music_tools.web.deps import (
    get_conn,
    get_now,
    render,
    tempo_text,
)

router = APIRouter()


@router.post("/exercises/{exercise_id}/speed")
def set_speed(
    exercise_id: int,
    ratio: float = Form(...),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> dict[str, str]:
    """The player's speed slider: set the row's speed from a ratio of its target.

    Written back in the dialect the row already uses, so the speed the slider
    shows is the speed the schedule reads. No target means no ratio, and the
    slider is disabled on the page; a request that arrives anyway is a 400.
    """
    exercise = repo.get_exercise(conn, exercise_id)
    if exercise is None:
        raise HTTPException(status_code=404, detail="no exercise with that id")
    try:
        speed = write_ratio(
            exercise.speed or "", ratio=ratio, target_bpm=exercise.target_bpm
        )
    except ValueError as refused:
        raise HTTPException(status_code=400, detail=str(refused)) from None
    exercise = catalogue.update_exercise(conn, exercise_id, speed=speed, now=now)
    return {"speed": speed, "text": tempo_text(exercise)}


@router.get("/exercises/{exercise_id}/tempo", response_class=HTMLResponse)
def tempo(
    exercise_id: int,
    written: str = "",
    speed: str | None = None,
    target_bpm: str | None = None,
    conn: sqlite3.Connection = Depends(get_conn),
) -> HTMLResponse:
    """What a speed resolves to, live, while it is being typed.

    `written` is the plain form of the question; `speed` and `target_bpm` are
    what the row's own inputs are called, so the two fields being edited
    resolve against each other rather than against what is stored.

    Half-typed input is not an error — it is a keystroke — so anything
    unreadable comes back as a quiet `?`.
    """
    exercise = repo.get_exercise(conn, exercise_id)
    if exercise is None:
        raise HTTPException(status_code=404, detail="no exercise with that id")
    target = exercise.target_bpm
    if target_bpm is not None and target_bpm.strip():
        try:
            target = float(target_bpm)
        except ValueError:
            target = None  # also a keystroke, also not an error
    resolved = parse_tempo(speed if speed is not None else written, target_bpm=target)
    text = "?" if resolved.bpm is None else format_tempo(resolved)
    return HTMLResponse(render("_tempo.html", text=text))
