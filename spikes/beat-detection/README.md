# Beat detection spike (#69)

Throwaway, on this branch only. It never merges and has no tests. It **only reads**:
it works on a copy of the database and never touches the audio.

The plan: [Beat detection spike: plan](https://claude.ai/artifact/MdxdyRNnuMWZgu1JPdoREn).

## Once

```bash
# 1. beat-this, the Rust port of Beat This! (beats and downbeats)
git clone https://github.com/danigb/beat-this-rs.git ~/beat-this-rs
cd ~/beat-this-rs
cargo build --release              # needs Rust: https://rustup.rs
./scripts/download-models.sh       # the full model, ~83 MB, checksum-verified
```

Without `download-models.sh`, add `--small` below to use the bundled small model.

```bash
# 2. a copy of the database, whole, even with the server running
sqlite3 ~/.local/share/music-tools/practice.db ".backup /tmp/practice-copy.db"
```

librosa comes with the script: `uv run` installs it in its own environment, and
the app's own environment is left alone. ffmpeg, which the app already needs, mixes
each set's tracks.

## Run

From the repository root, on this branch:

```bash
# which sets have bars marked, the most marked by hand first
uv run spikes/beat-detection/compare.py --db /tmp/practice-copy.db --list

# then 4–6 of them, by id, ideally:
#   a steady studio track, a live or drifting one, one with a loose intro,
#   one swung or syncopated
uv run spikes/beat-detection/compare.py --db /tmp/practice-copy.db \
    --group 3 --group 7 --group 12 --group 15
```

It prints Markdown. Paste the whole output into the thread.

To compare the full mix with one stem, name what to analyse with `--track`, a
track's label as the mixer shows it or its place (`t2`). Each is reported apart, and
the summary puts them side by side:

```bash
uv run spikes/beat-detection/compare.py --db /tmp/practice-copy.db \
    --group 3 --group 7 --track mix --track drums
```

Labels ignore case. `mix` is the track labelled mix when the set has one (the
recording beside its stems), and otherwise every track as the player mixes them.
`--list` shows each set's track labels. A set with no track of that name is skipped
and says so.

Options:
- `--track mix|LABEL|tN`: what to analyse, repeatable; mix by default.
- `--listen DIR`: write a wav per set and track into DIR: the tune, a low click on
  your bars in the left ear, a high click on beat-this's downbeats in the right.
- `--beat-this DIR`: where beat-this-rs is, if not `~/beat-this-rs`.
- `--small`: use the bundled small model.
- `--beats-per-bar N`: the meter, 4 by default.

## What it measures

For each set it mixes the tracks as the player hears them (offsets, gains, muted
tracks left out), or takes the one track named, at its offset. Then it compares these with your markers:

- **beat F (±70 ms):** how well the detected beats match your beats and bars.
- **bars within 50 ms:** the share of your bars with a detected downbeat that close,
  50 ms being the app's moment. librosa has no downbeats, so it gets the most
  favourable guess: every fourth beat, from whichever start lands the most bars.
- **median offset and worst:** for bars with a detection within 200 ms. A steady
  median shows the whole tune is offset; a growing worst shows it drifts.
- **The grid from your first two bars**, laid as the app lays it, then **snapped**:
  each bar is expected one bar after the last one placed, and pulled to a detection
  within 80 ms, so the grid can follow a drifting tune.
- **Time** each detector took.

Bars laid by the grid count as answers too, and the header of each set says how
many there were. A set marked mostly by the grid measures the detectors against
the grid, which only means something for a steady tune.
