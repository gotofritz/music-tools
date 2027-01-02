# /// script
# requires-python = ">=3.12"
# dependencies = ["librosa>=0.11", "numpy>=2.1", "soundfile>=0.12"]
# ///
"""Spike for issue #69: how well does beat detection place your bars?

Throwaway, on a branch, never merged: no tests, not part of the app. It only
reads. Point it at a COPY of the database (`make db-dump`, then load the dump
into a new file, or just copy practice.db while the server is stopped).

    uv run spikes/beat-detection/compare.py --db /tmp/practice-copy.db --list
    uv run spikes/beat-detection/compare.py --db /tmp/practice-copy.db \\
        --group 3 --group 7 --beat-this ~/beat-this-rs

For each set it mixes the set's tracks as the player does (offsets, gains,
muted tracks left out), runs beat-this (Rust, beats and downbeats) and librosa
(beats, onsets), and compares them with the set's markers. It prints Markdown:
paste it back into the thread.
"""

import argparse
import json
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import librosa
import numpy as np

BARS = ("section", "phrase", "bar")
BEATS = (*BARS, "beat")
BEAT_TOLERANCE = 0.070  # s: the usual MIR window for a beat F-measure
MOMENT = 0.050  # s: the app's moment, what counts as "on" a bar
SNAP = 0.080  # s: how far a grid bar may be pulled to a detection
MATCH = 0.200  # s: further than this, a bar has no detection at all


def open_copy(path: str) -> sqlite3.Connection:
    """The copy, read only. A copy made with `cp` can still be in WAL mode
    without its -wal and -shm files, which read-only SQLite may refuse to open:
    `immutable` reads the file as it is, and the copy never changes."""
    db = Path(path).expanduser().resolve()
    if not db.is_file():
        sys.exit(f"no database at {db}")
    for mode in ("mode=ro", "immutable=1"):
        conn = sqlite3.connect(f"{db.as_uri()}?{mode}", uri=True)
        try:
            conn.execute("SELECT count(*) FROM sqlite_master").fetchone()
        except sqlite3.OperationalError as refused:
            conn.close()
            error = refused
            continue
        conn.row_factory = sqlite3.Row
        return conn
    sys.exit(f"cannot open {db}: {error}")


def main() -> None:
    args = parse()
    conn = open_copy(args.db)
    if args.list:
        list_sets(conn)
        return
    if not args.group:
        sys.exit("name a set with --group (see --list)")
    print(f"beat-this: {args.beat_this}; beats per bar: {args.beats_per_bar}\n")
    rows = []
    for group in args.group:
        for track in args.track or ["mix"]:
            rows.append(analyse(conn, group, args, track))
    summary(rows)


def parse() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", required=True, type=Path, help="a COPY of practice.db")
    parser.add_argument("--list", action="store_true", help="the sets with bars marked")
    parser.add_argument("--group", type=int, action="append", help="a set's id; repeat")
    parser.add_argument(
        "--beat-this",
        type=Path,
        default=Path.home() / "beat-this-rs",
        help="the beat-this-rs checkout, with target/release/beat-this and models/",
    )
    parser.add_argument("--small", action="store_true", help="the small bundled model")
    parser.add_argument("--beats-per-bar", type=int, default=4)
    parser.add_argument(
        "--listen",
        type=Path,
        help="a folder: write a wav per set, the tune with a click on your bars"
        " in the left ear and on beat-this's downbeats in the right",
    )
    parser.add_argument(
        "--track",
        action="append",
        help="what to analyse: one track by its label (drums, any case) or place"
        " (t2), or mix (the default): the track labelled mix, else all tracks"
        " as the player mixes them; repeat to compare, as --track mix --track drums",
    )
    return parser.parse_args()


def list_sets(conn: sqlite3.Connection) -> None:
    print("| set | exercise | tracks | bars by hand | bars by grid | beats |")
    print("|---|---|---|---|---|---|")
    for row in conn.execute(
        """
        SELECT g.id, e.name AS exercise, g.label,
               (SELECT group_concat(coalesce(s.label, '?'), ', ') FROM media_source s
                 WHERE s.group_id = g.id AND s.kind = 'file') AS tracks,
               sum(m.kind IN ('section', 'phrase', 'bar') AND NOT m.laid) AS hand,
               sum(m.kind IN ('section', 'phrase', 'bar') AND m.laid) AS grid,
               sum(m.kind = 'beat') AS beats
          FROM media_group g
          JOIN exercise e ON e.id = g.exercise_id
          JOIN marker m ON m.group_id = g.id
         GROUP BY g.id
         ORDER BY hand DESC, grid DESC
        """
    ):
        name = row["exercise"] + (f" ({row['label']})" if row["label"] else "")
        print(
            f"| {row['id']} | {name} | {row['tracks']} | {row['hand']} "
            f"| {row['grid']} | {row['beats']} |"
        )


# One set


def analyse(conn: sqlite3.Connection, group: int, args: argparse.Namespace, track: str) -> dict:
    markers = conn.execute(
        "SELECT kind, at_ms, laid FROM marker WHERE group_id = ? ORDER BY at_ms",
        (group,),
    ).fetchall()
    bars = np.array([m["at_ms"] / 1000 for m in markers if m["kind"] in BARS])
    beats = np.array([m["at_ms"] / 1000 for m in markers if m["kind"] in BEATS])
    laid = sum(1 for m in markers if m["kind"] in BARS and m["laid"])
    name = conn.execute(
        "SELECT e.name FROM media_group g JOIN exercise e ON e.id = g.exercise_id WHERE g.id = ?",
        (group,),
    ).fetchone()
    title = f"set {group}" + (f", {name[0]}" if name else "") + f", {track}"
    print(f"## {title}\n")
    if len(bars) < 2:
        print("Fewer than two bars marked: skipped.\n")
        return {"title": title, "skipped": True}

    with tempfile.TemporaryDirectory() as scratch:
        mix = Path(scratch) / "mix.wav"
        try:
            length = mixdown(conn, group, mix, track)
        except LookupError as missing:
            print(f"{missing}: skipped.\n")
            return {"title": title, "skipped": True}

        started = time.perf_counter()
        found = beat_this(mix, args)
        bt_seconds = time.perf_counter() - started

        started = time.perf_counter()
        audio, rate = librosa.load(mix, sr=22050, mono=True)
        _, frames = librosa.beat.beat_track(y=audio, sr=rate, units="frames")
        lr_beats = librosa.frames_to_time(frames, sr=rate)
        onsets = librosa.onset.onset_detect(y=audio, sr=rate, units="time", backtrack=False)
        lr_seconds = time.perf_counter() - started

    if args.listen:
        listen(args.listen, title, audio, rate, bars, found["downbeats"])
    lr_bars = best_phase(lr_beats, bars, args.beats_per_bar)
    grid = lay(bars[0], bars[1], length)
    result = {
        "title": title,
        "skipped": False,
        "minutes": length / 60,
        "bars": len(bars),
        "laid": laid,
        "beat-this": score(found["beats"], found["downbeats"], beats, bars),
        "librosa": score(lr_beats, lr_bars, beats, bars),
        "grid": errors(grid, bars),
        "snap beat-this": errors(snap(grid, found["downbeats"], bars[0]), bars),
        "snap onsets": errors(snap(grid, onsets, bars[0]), bars),
        "seconds": {"beat-this": bt_seconds, "librosa": lr_seconds},
    }
    report(result)
    return result


def listen(folder: Path, title: str, audio: np.ndarray, rate: int, left, right) -> None:
    """The tune in both ears, quieter, with a click at each time in `left`
    (your bars, a low tick) and in `right` (beat-this, a high one)."""
    import soundfile

    def clicks(times, pitch: float) -> np.ndarray:
        out = np.zeros(len(audio))
        t = np.arange(int(0.03 * rate)) / rate
        tick = np.sin(2 * np.pi * pitch * t) * np.exp(-t / 0.006)
        for at in times:
            start = int(round(at * rate))
            if 0 <= start < len(out):
                end = min(start + len(tick), len(out))
                out[start:end] += tick[: end - start]
        return out

    tune = 0.5 * audio / (np.max(np.abs(audio)) or 1.0)
    stereo = np.stack(
        [tune + 0.6 * clicks(left, 1000.0), tune + 0.6 * clicks(right, 2000.0)], axis=1
    )
    folder = folder.expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    name = "".join(c if c.isalnum() else "-" for c in title).strip("-") + ".wav"
    soundfile.write(folder / name, np.clip(stereo, -1, 1), rate)
    print(f"Listen: {folder / name} (left your bars, right beat-this)\n")


def mixdown(conn: sqlite3.Connection, group: int, out: Path, track: str) -> float:
    """One track alone at its offset, or the set's tracks as the player mixes
    them, to one wav; its length in s."""
    tracks = conn.execute(
        "SELECT path, label, gain, muted, offset_ms FROM media_source"
        " WHERE group_id = ? AND kind = 'file' ORDER BY position, id",
        (group,),
    ).fetchall()
    # A track named like the ask wins, so a recording labelled "mix" beside its
    # stems is that recording alone; with no track called "mix", "mix" is
    # what the player plays: every track that is not muted, together.
    heard = [
        t
        for place, t in enumerate(tracks, start=1)
        if track.casefold() in ((t["label"] or "").casefold(), f"t{place}")
    ][:1]
    if not heard and track.casefold() == "mix":
        heard = [t for t in tracks if not t["muted"]] or tracks[:1]
    if not heard:
        labels = ", ".join(t["label"] or "?" for t in tracks)
        raise LookupError(f"no track {track!r} (the set has {labels})")
    command = ["ffmpeg", "-v", "error", "-y"]
    for track in heard:
        command += ["-i", track["path"].strip('"')]
    chains = []
    for index, track in enumerate(heard):
        delay = max(track["offset_ms"], 0)
        chains.append(f"[{index}:a]adelay={delay}:all=1,volume={track['gain']}[a{index}]")
    inputs = "".join(f"[a{i}]" for i in range(len(heard)))
    chains.append(f"{inputs}amix=inputs={len(heard)}:normalize=0[out]")
    command += ["-filter_complex", ";".join(chains), "-map", "[out]", str(out)]
    subprocess.run(command, check=True)
    return float(librosa.get_duration(path=out))


def beat_this(audio: Path, args: argparse.Namespace) -> dict:
    home = args.beat_this.expanduser()
    model = home / "models" / ("beat_this_small.onnx" if args.small else "beat_this.onnx")
    answer = subprocess.run(
        [
            str(home / "target" / "release" / "beat-this"),
            str(audio),
            "--model",
            str(model),
            "--mel-model",
            str(home / "models" / "mel_spectrogram.onnx"),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    parsed = json.loads(answer[answer.index("{") :])
    beats = parsed["beats"]
    if beats and isinstance(beats[0], dict):  # 1.1: one object per beat
        return {
            "beats": np.array([one["time"] for one in beats]),
            "downbeats": np.array([one["time"] for one in beats if one["downbeat"]]),
        }
    return {key: np.array(parsed[key]) for key in ("beats", "downbeats")}


# Measures


def best_phase(beats: np.ndarray, bars: np.ndarray, per_bar: int) -> np.ndarray:
    """Every per_bar-th beat, from whichever start lands most bars: librosa has
    no downbeats, so this is the most charitable guess at them."""
    phases = [beats[start::per_bar] for start in range(per_bar)]
    return max(phases, key=lambda guess: within(bars, guess, MOMENT))


def within(refs: np.ndarray, found: np.ndarray, window: float) -> float:
    """The share of refs with a detection within window."""
    if not len(refs) or not len(found):
        return 0.0
    return float(np.mean([np.min(np.abs(found - ref)) <= window for ref in refs]))


def f_measure(found: np.ndarray, refs: np.ndarray, window: float) -> float:
    """Beat F-measure: each detection matches at most one reference."""
    if not len(found) or not len(refs):
        return 0.0
    free = list(refs)
    hits = 0
    for one in sorted(found):
        near = [r for r in free if abs(r - one) <= window]
        if near:
            free.remove(min(near, key=lambda r: abs(r - one)))
            hits += 1
    precision, recall = hits / len(found), hits / len(refs)
    return 0.0 if not hits else 2 * precision * recall / (precision + recall)


def score(beats, downbeats, ref_beats, ref_bars) -> dict:
    offsets = []
    for ref in ref_bars:
        if len(downbeats):
            nearest = downbeats[np.argmin(np.abs(downbeats - ref))]
            if abs(nearest - ref) <= MATCH:
                offsets.append(nearest - ref)
    # A steady lag between the detector and the markers, taken out: how many
    # bars land once the detections are moved by the set's median offset.
    lag = statistics.median(offsets) if offsets else 0.0
    return {
        "beat F": f_measure(beats, ref_beats, BEAT_TOLERANCE),
        "bars on": within(ref_bars, downbeats, MOMENT),
        "bars on, lag out": within(ref_bars, np.asarray(downbeats) - lag, MOMENT),
        "median ms": 1000 * statistics.median(offsets) if offsets else None,
        "worst ms": 1000 * max(map(abs, offsets)) if offsets else None,
    }


def lay(first: float, second: float, length: float) -> np.ndarray:
    """Bars as the app's grid lays them from the first two bars."""
    bar = second - first
    start = first - bar * int(first // bar)
    return np.arange(start, length, bar)


def snap(grid: np.ndarray, found: np.ndarray, anchor: float) -> np.ndarray:
    """The grid walked out both ways from the anchor, your first bar: each bar
    is expected one bar after the last one placed, and pulled to a detection
    within SNAP of it, so the grid follows a tune that drifts."""
    if not len(found) or len(grid) < 2:
        return grid
    bar = float(grid[1] - grid[0])
    first = int(np.argmin(np.abs(grid - anchor)))

    def walk(start: float, step: float, count: int) -> list[float]:
        placed, at = [], start
        for _ in range(count):
            at += step
            nearest = found[np.argmin(np.abs(found - at))]
            if abs(nearest - at) <= SNAP:
                at = float(nearest)
            placed.append(at)
        return placed

    start = float(grid[first])
    nearest = found[np.argmin(np.abs(found - start))]
    if abs(nearest - start) <= SNAP:
        start = float(nearest)
    before = walk(start, -bar, first)[::-1]
    after = walk(start, bar, len(grid) - first - 1)
    return np.array([*before, start, *after])


def errors(points: np.ndarray, bars: np.ndarray) -> dict:
    misses = [1000 * float(np.min(np.abs(points - bar))) for bar in bars]
    return {
        "median ms": statistics.median(misses),
        "worst ms": max(misses),
        "bars on": float(np.mean([miss <= MOMENT * 1000 for miss in misses])),
    }


# Output


def report(result: dict) -> None:
    print(
        f"{result['minutes']:.1f} min, {result['bars']} bars marked"
        f" ({result['laid']} laid by the grid)\n"
    )
    print(
        "| detector | beat F (±70 ms) | bars within 50 ms | same, median offset taken out"
        " | median offset | worst |"
    )
    print("|---|---|---|---|---|---|")
    for name in ("beat-this", "librosa"):
        s = result[name]
        print(
            f"| {name} | {s['beat F']:.2f} | {s['bars on']:.0%} | {s['bars on, lag out']:.0%} "
            f"| {ms(s['median ms'])} | {ms(s['worst ms'])} |"
        )
    print("\n| grid from the first two bars | bars within 50 ms | median miss | worst |")
    print("|---|---|---|---|")
    for name in ("grid", "snap beat-this", "snap onsets"):
        s = result[name]
        print(f"| {name} | {s['bars on']:.0%} | {ms(s['median ms'])} | {ms(s['worst ms'])} |")
    t = result["seconds"]
    print(
        f"\nTime: beat-this {t['beat-this']:.1f} s, librosa {t['librosa']:.1f} s"
        f" ({result['minutes']:.1f} min of audio).\n"
    )


def summary(rows: list[dict]) -> None:
    done = [row for row in rows if not row["skipped"]]
    if len(done) < 2:
        return
    print("## All sets\n")
    print("| set | beat-this bars on | lag out | librosa bars on | grid | grid snapped |")
    print("|---|---|---|---|---|---|")
    for row in done:
        print(
            f"| {row['title']} | {row['beat-this']['bars on']:.0%} "
            f"| {row['beat-this']['bars on, lag out']:.0%} "
            f"| {row['librosa']['bars on']:.0%} | {row['grid']['bars on']:.0%} "
            f"| {row['snap beat-this']['bars on']:.0%} |"
        )


def ms(value: float | None) -> str:
    return "–" if value is None else f"{value:.0f} ms"


if __name__ == "__main__":
    main()
