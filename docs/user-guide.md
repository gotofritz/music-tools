# Practising with music-tools — a user guide

This guide is for playing, not programming. It assumes you can open a
Terminal window and type into it, and nothing else.

There are two tools, and they are heading towards being one:

- **`practice`** keeps track of *what* to play — every exercise, how fast you
  are playing it, when you last did it, and when it comes back. It is the
  spreadsheet, as a program. It has two doors into the same file: the commands
  below, and a page in your browser (`practice serve`, further down).
- **`loop`** builds the practice track itself: a passage over and over with
  bits of it replaced by silence.

Part 1 below is `practice`. Part 2 is `loop`. Read whichever you need.

Ask a developer to do the one-off setup in [README.md](../README.md#setup)
first.

---

# Part 1 — Keeping track of what to practise

**The module is the unit.** A module is a practice area — `SLAP`, `SONGS`,
`TECHNIQUE` — one per sheet, back when this was a spreadsheet. Each one holds
its own list of rows, ordered by the date each row is next due, and the modules
never affect each other: a row is scheduled against the module it is in, and
you ask one module at a time what to play.

- A **row** (an **exercise**) belongs to exactly one module: a tune or a study,
  with the speed you play it at, how many times you have practised it, and the
  date it is next due.
- The **day log** is what you actually did, in blocks of a day, with a subtotal
  per **log group** (`TECHNIQUE`, `REPERTOIRE`) and a total for the day. The log
  group is a property of the module, which is how a day's practice adds up
  across several of them.
- A row can also carry its **material**: the audio you play along to, a YouTube
  link, a score, a note to yourself. Attach it once and it is in front of you
  every time that row comes up.

Everything lives in one file: `~/.local/share/music-tools/practice.db`. Set
`MUSIC_TOOLS_DB` to keep it somewhere else, or pass `--db` to any command.

## A practice session

```bash
uv run practice next SONGS           # what that module wants, most overdue first
uv run practice start "le freak"     # playing it now — it goes into the log
uv run practice done                 # finished — schedule it and close the line
uv run practice log                  # today's block, with subtotals
```

`next MODULE` prints that module's rows, the most overdue first:

```
SONGS (REPERTOIRE) — 1 due of 4 rows
  2026-12-03   3 days overdue   le freak      87.8 BPM (66%)   x12
  2027-01-05   in 33 days       espresso      70%              x13
```

— the heading says how many of its rows are actually due today or earlier, then
one line per row: the date it was due, how late that is, what speed you are
playing it at, and how many times you have practised it.

Bare `next` does the same for every module, one block each, because that is what
modules are: separate lists that happen to live in the same file.

**`start` and `done` are a pair.** `start` puts the exercise in the day log
straight away, running from this moment; `done` closes that line and moves the
schedule on:

```
le freak started at 22:46
```

```
le freak done — practised 13 times, next due 2027-01-15 (in 153 days)
logged 22:46-23:03  00:17  REPERTOIRE  87.8 BPM (66%)
```

You never type a time. One thing runs at a time, so starting the next exercise
closes the one before it and schedules it on the normal interval — it was
attributed when you started it, and you have gone on to something else, so
nothing would ever move it otherwise. Say `done` yourself when you want to
choose the interval (`--short`, `--long`, `--rotate`, `--hold`).
**The gaps are gaps**: the
coffee, the phone call and the walk round the block are simply not in the log,
and there is no clock to stop when you are finished for the evening.

`uv run practice discard` drops what is running, for the false start — the tune
you put on and abandoned. No time is logged for it and nothing is scheduled.

`done` on its own finishes whatever is running. Naming a row that was never
started (`uv run practice done "le freak"`) still schedules it and logs no time
for it, which is what you want when you practised away from the Terminal.

A day ends at 4am, not midnight — practice past midnight belongs to the evening
it started in. An exercise left running from an earlier day is dropped rather
than closed at a time nobody chose.

If a name exists in two modules, say which: `uv run practice start SONGS/"le
freak"`. If you mistype it, the message lists the near misses.

Practising something that is not in the catalogue — a warm-up, a jam, a lesson
— starts the same way with words instead of a row:

```bash
uv run practice start --ad-hoc "warm-up" --log-group TECHNIQUE
```

## Practising from a browser page

Everything above has a page, if you would rather click than type:

```bash
uv run practice serve
```

That opens a browser on `http://127.0.0.1:8567/`. It runs on your own machine
and nowhere else: nothing is uploaded, nothing is fetched, and it works with
the wifi off. Leave the Terminal window open while you practise, and press
`ctrl-c` in it when you are done.

`--port 9000` moves it if something else is on that port, and `--no-browser`
starts it without opening a window.

**The first page is today.**

- **The card at the top of the log** is what you are practising right now:
  what it is, how long you have been on it, its name, speed, target BPM and
  notes — editable where they are — and its material: the audio, the video, the
  YouTube player, the score, your own notes. Its media is editable in the card
  too (names, order, remove, mix, add to a set, and **+ add**), so a
  whole session never leaves this page. Under it are the five **stop** buttons
  — `normal`, `short`, `long`, `rotate`, `hold` — and **discard**. Typing in
  the card never restarts the player.
- **START** starts the clock: it opens a line called `Practice` from now,
  before you have said what you are playing, and shows one button per module
  under it. Click one and its rows appear in a panel under the buttons, due
  ones first; click the module again, or **close**, to hide the list. Click a
  row and the line becomes that row's, keeping the time you pressed START.
  Or go to the module tab, play, and press one of the row's **stop** buttons:
  the line becomes that row's the same way, and the row is scheduled. A stop
  on the card closes it as it is (click its name in the log to rename it).
- Any stop (and discard) puts you back on the module buttons, so the next tune
  is one click away.
- **Log** is today, line by line, with the entry that is running now counting
  up. **Totals** underneath is the subtotal per log group and the total for the
  day — the same numbers as `practice log`.
- **Earlier** is the twenty days before it, newest first. Each is a date and total with a row of equal cells under it, one per log group — empty ones too, so
  the row lines up from day to day. A coloured bar under each cell is its time on one scale shared by every day on the
  page — 60 minutes is three times as long as 20, on any row — and a group keeps its colour. Click the heading to open the day;
  **expand all** / **collapse all** at the top flips them all, and **load more**
  adds the next twenty in whatever mode the button is in. Every load starts
  collapsed. There
  is no date picker and no search: it is a log, and you read it backwards.
- **Every line is editable where it is.** Click a time, the name, the notes,
  the speed or the group — it turns into a box — change it, and move away — Tab, Enter or a click
  elsewhere saves it, and the day redraws with its totals worked out again.
  **Esc** puts back what was there and saves nothing. There is no edit mode and
  no save button. Use it for the clock you left running through supper, or a
  name typed in a hurry.
- **remove**, at the end of a line, takes that line out of the log for good —
  for the block that should not be there at all, rather than one that needs
  correcting. It asks first, and the day's totals are worked out again
  without it.
- What is **due** is not here — it lives on the module pages, one click away in
  the bar at the top, because a queue belongs to the module it is scheduled
  in.
- The line that is **running** gets no boxes: that one is
  what you are playing, and **done** and **discard** on the card are what move
  it. It becomes editable once it is closed, like every other line.
- With nothing running, the card holds a **START** button (see above), and,
  once the day has something in it, **END**. END is "done for the day": its
  log, totals and all, moves to the top of **Earlier**, and today starts blank.
  Nothing is deleted. Click **START** again — or start anything, here or from
  the terminal — and the day is today's again, log and totals back. END is
  refused while something is running: stop or discard that first.

**Each module has its own page**, reached from the links at the top. It is
where the module is *set up* — adding, editing, moving and archiving rows — but
start and stop stay, because they are still useful. The whole
queue, most overdue first, and every field editable in place. The row being
practised moves to the top and is highlighted green. **start** and
**stop** are the buttons at the end of every row — the same two things as
`practice start` and `practice done`, so you can finish from the module page as
well as from the card. They stay where they are whatever is running, and the
row that is running also offers **discard**.

What a click means depends on what is running:

| running | you click | what happens |
| --- | --- | --- |
| another row | **start** here | that one is closed and scheduled the normal way, this one starts |
| nothing | **start** here | this one starts |
| this row | **start** here | nothing — the line keeps the time it began at |
| **START**'s `Practice` line | **start** here | the line becomes this row's — it keeps its start time — and runs on |
| another row | **stop** here | nothing |
| a line with no row (**START**'s, or `practice start --ad-hoc`) | **stop** here | the line becomes this row's — it keeps its start time — and closes |
| nothing | **stop** here | the line is written backwards, from the last line's end to now |
| this row | **stop** here | the line closes and the schedule moves |

Starting one row while another is running is the old chained log: the row you
leave is closed there and scheduled on the **normal** interval, because you
have gone on to the next thing and nothing else would ever move it. Use **stop**
when you want to say how it comes back — the box of buttons — and
**discard** when the time should not be logged at all.

**Stop works even when you forgot to start.** Stop one tune, play the next
without clicking anything, then stop that one: the line is written from where
the last one ended to the moment you stopped, and the row is scheduled the
usual way. It is the stretch you were playing in, so it is yours. Nothing is
written when there is no line to follow on from — a day with nothing logged in
it yet has no stretch to attribute, so start that one first.

The box of buttons under **stop** is the choice the flags give you on the command
line: `normal`, `short` (this one
is not sticking), `long` (this one is solid), `rotate` (to the back of the
module's queue), `hold` (to the front). Click it and the row, today's log and
the totals all update where they are; the page does not reload.

Change the name, the speed, the target or the notes and move away from the box
(Tab, Enter or a click elsewhere) — the row saves and re-reads itself
with the speed worked out, so typing `85%` shows you `113 BPM (85%)` as you go.
Clear the target and save to take it away again; a target that is not a number
is refused with a message. A row with no target is flagged in red, because a percentage of nothing cannot
be resolved and cannot move the schedule; filling those in as you meet them is
the tidiest way to close the gap the spreadsheet left behind.

**archive**, at the end of a row, takes it out of the module — off the page,
out of `next`, out of the due counts. It asks first. Nothing is lost: the day
log keeps every block you ever played it for, and `uv run practice restore
"le freak"` puts the row back if you change your mind. Use it for the tune you
have finished with, and for the row you typed in by mistake.

At the bottom of a module page is **add a row**. Anything added there is due
straight away, so it is at the top of that module's queue rather than waiting
for a date you have to type.

Editing a row never rewrites the day log, here or on the command line — what
you played last Tuesday is still called what it was called last Tuesday. The
log is corrected on its own, line by line, in the pages above.

One thing editing the log will not do: a line stays on the day it happened on,
so a session logged against the wrong evening cannot be dragged to another one.
Remove it and write it again on the right day instead.

The page and the commands are two doors into one file, so you can use both in
the same session: mark something done in the browser and `practice log` in the
Terminal shows it.

## Attaching the tune to the row

Under each row's name on its module page is a framed list of everything that
row is practised from, one line each: **✎** to edit it, **×** to remove it,
an icon for its kind (♪ sound, ▶ YouTube, 📄 score, ¶ note) and its label (or
the file's name when it has none). **✎** opens a small box with what it points
at and its label: change either and **save** (a new path keeps its place and
its mix). The last line, **+ add**, opens the same box empty; with nothing
attached it is the only thing there. What you type in the first box decides
the kind — four of them:

- **audio or video**, by path (anything starting with `/` or `~`). It is played on the card while you practise. A
  video is there for its sound; nothing shows a picture.
- **a YouTube URL** (anything starting with `http`), shown as the embedded player with the plain link under it.
  This is the one thing in the app that needs the network — downloading is
  another program's job. A tune you want offline is downloaded with that and
  attached as a file, with the URL kept beside it so you know where it came
  from.
- **a score** — a path ending in `.pdf` or `.mscz` — as a link. Nothing is checked but the path: the file is opened where it lies.
- **text**: anything else — a fingering, a chord chart, a reminder about the bridge.

Files are **referenced where they are and never copied**, so a path has to be
absolute and has to point inside the folders the app is allowed to read —
normally your home directory and the app's own data directory — so file
your music however you like. The roots are there to keep the app out of the
machine's own files, not to tidy yours. The **?** in the add box lists them; set `MUSIC_TOOLS_MEDIA_ROOTS` (a
`:`-separated list, like `PATH`) to change them. Anything outside is refused
with a message rather than quietly read.

### Adding a sound file, step by step

1. On the module page, press **+ add** under the row's name.
2. Copy the file's **absolute path** — the one starting with `/`. On a Mac,
   select it in Finder and press ⌥⌘C; on Linux use your file manager's "Copy
   path", or `realpath file.wav` in a terminal. The quotes Finder puts around it
   are fine; they are dropped. A file already attached to this row is refused
   (other rows may use the same file).
3. Paste it into the first box, name it in the second if you like, and press
   **add**. A path outside the allowed folders, or to a file that is not
   there, is refused with a message in the box.
4. Back on the module page, press **start** on the row. The card on today's
   page now has the player.

### The player

The card shows the **waveform** with a red playhead. Click anywhere on it to
jump there; drag across it to pick a stretch to **loop**. **play**/**pause**,
the time, and **loop** (your stretch, or the whole file) sit underneath, then:

- **speed** — a slider from 50% to 100% of the row's target BPM. It plays the
  file slower **without changing its pitch**, and writes the new speed back to
  the row in the notation the row already uses: `66%` stays a percentage, `88`
  stays a BPM. With no target BPM on the row the slider is greyed out; fill the
  target in first. Let go of the slider and the app renders the new speed —
  60%, 70%, 80%, 90% and the row's own speed are made when the file is
  attached, so those are instant; anything else takes a few seconds the first
  time. Playing carries on from where it was.
- **volume** — a slider from silent to full, for everything on the card. It
  is the player's own: not stored, and every load starts at full.
- **pitch** — up or down by up to 12 semitones, at the same speed. The first
  time you pick one the app renders it, which takes a few seconds; the result is
  kept and reused. Playing resumes where it was.

Video files play as sound only. If the file has moved since it was attached, the
player says which path it could not find.

**up**, **down** and **remove** order the list and take things off it. Removing
an attachment never touches the file on disk.

### Stems, and other files that are one tune

A tune often arrives as several files: bass, drums and keys split out of a
recording, or a backing track beside a click. Attach the first as audio, then
use **+ track** under it (the same box) for each of the others: they
become one **track set** rather than a row of separate cards, and each member
can be named (`bass`, `drums`) and given its place in the mix.

Two things are checked as you add: every member has to be the same length,
within a quarter of a second, and there are eight at most. A file that
disagrees is refused by name — a set plays as one thing, so a member from a
different take is a mistake worth catching early.

A set plays as one tune: one player with a lane per track, every track locked
to the same clock. The waveforms are stacked with nothing between them; to
the left of each are the track's name (hover over it to see a long one in
full), **M** (mute), **S** (solo — with any track soloed you hear only the
soloed ones), its **gain** and its **shift**: how many milliseconds later
(+) or earlier (−) it plays than the others, for a stem that was bounced a
little out. The arrow keys nudge it by 1 ms, shift-arrow by 10, and the wave
moves with it as you hear it. Gain, mute and shift are kept with the track,
so the mix is the same next time; solo is not. Loading a set takes a moment (the card counts the tracks in), and a set
plays in mono, which is what keeps eight tracks from filling the browser's
memory. Play a set to the end and the card says how closely the tracks agreed.
Without JavaScript a set is a stack of separate players, not in sync.

## Loops, written as scripts

Under a tune's player is a **loops** link. A loop is a few lines saying what
to play and how, written against the tune's bars and tracks, and the page
checks it as you type. To start one, give it a name and the Transcribe!
marker export for the tune (an absolute path, like an attachment's). Then:

```
[BAR2:BAR6] * 8          bars 2 to 6, the end of bar 6 included, eight times
[BAR2:BAR8] * 2m         as many whole passes as fill two minutes
[BAR3] silent            bar 3's length of silence
[BAR2:BAR8] bass=0       one pass without the bass (0–100, or -6dB)
[BAR2:BAR8] solo drums   one pass with only the drums; mute works the same
let verse = [BAR2:BAR8]  name a range, then use it: verse * 4
repeat 8:                everything indented under it, eight times
    verse bass=100
    verse bass=0
speed 80%                at the top: the whole loop's speed
pitch -2                 at the top: semitones
```

Two more shapes, for loops that change as they go:

```
repeat n in 1..4:              n is 1, then 2, 3, 4; {…} works it out in a name
    [BAR{n}:BAR{n+3}]          bars 1–4, then 2–5, 3–6, 4–7
repeat n in 1..4:
    [BAR2:BAR8] drums=100      a line indented under a passage is one
        bass each bar: [B1:B{5-n}]=100  [B{6-n}:B4]=0   track's levels
```

The second plays the bass on all four beats of every bar the first time, then
beats 1–3, then 1–2, then beat 1 alone. Without `each bar`, an indented line's
ranges are ordinary bars and beats inside the passage: `bass: [BAR4]=0`.

A track is called by its name in the set, or `t1`, `t2`… in order. A track
the script does not mention plays as the mixer has it. With no `speed` line
the loop plays at the row's speed. Anything wrong is shown under the text
with its line and column; **render** saves the script and plays the result,
which you can also download. A set of more than four tracks starts with a
`tracks` line naming the four the loop uses.

## How fast you are playing it

The speed column understands two dialects, because Transcribe! counts in
percentages and metronomes count in BPM. Click the speed, or the target BPM
beside it, on a row's own line to change it; what it resolves to (`106 BPM
(80%)`) is shown next to the boxes and updates as you type:

| You type | It means | At a target of 133 |
| --- | --- | --- |
| `123` | 123 BPM | 123 |
| `123/1` | the same, spelled out | 123 |
| `123/2` | 123 a minute, one every 2nd beat | 246 |
| `123/0.5` | 123 a minute, one every half beat | 61.5 |
| `66%` | 66% of what you are aiming at | 87.8 |

```bash
uv run practice speed "le freak" 85%
uv run practice speed "le freak" 85% --target-bpm 133
```

The **target** is the tempo the exercise is aiming at — the tune's real tempo,
or the marking on the page. It is worth filling in, because it is what makes
the two dialects comparable, and because **an exercise you are playing under
tempo comes back sooner**. At 80% of target the interval is 80% as long. Past
the target nothing shrinks further.

Anything the app cannot read — `fast`, `medium-ish`, an empty cell — is kept
exactly as you typed it and simply does not affect the schedule.

## When it comes back

Intervals grow the way they did in the spreadsheet: 1, 1, 2, 3, 5, 8, 13, 21,
34, 55, 89 days and on up to a ceiling of 120, with a few percent of jitter so
everything does not pile up on the same day. Four variations, when the default
is wrong:

| Command | What it does |
| --- | --- |
| `practice done` | the normal interval |
| `practice done --short` | half of it — this one is not sticking |
| `practice done --long` | half again as long — this one is solid |
| `practice done --rotate` | to the back of this module's queue |
| `practice done --hold` | to the front: practised, but not learned |

The same five are the drop-down beside **done** on the page.

## Looking after the modules

```bash
uv run practice module list                    # every module: how many rows, how many due
uv run practice module show SONGS              # one module in full, due or not
uv run practice module add SLAP --log-group TECHNIQUE
uv run practice module rename SLAP "BASS SLAP"
uv run practice module edit SLAP --log-group TECHNIQUE --position 1
```

`module list` is the "where am I?" command — run it before deciding which module
to sit down with:

```
SONGS          REPERTOIRE   4 rows     1 due   next 2026-11-14
SLAP           TECHNIQUE    9 rows     3 due   next 2026-08-12
```

One line per module: its name, the day-log bucket its time counts towards, how
many rows are in it, how many of those are due today or earlier, and the date
the next one falls due. A `—` in the last column means nothing in that module
has a date yet. Archived modules are left out; `module list --archived` shows
them too.

`module show MODULE` then prints that module's rows in full, however many there
are — `next` stops at ten. `module show SLAP --archived` includes the rows you
have archived.

`--position` is the order the modules are listed in. `--log-group` is which
bucket the module's time subtotals into in the day log.

## Adding and changing rows

```bash
uv run practice add SLAP "Stomp!" --speed 80% --target-bpm 133 --due 2026-09-01
uv run practice edit "Stomp!" --name "Stomp! (Godsmack)" --speed 85% --count 4
uv run practice speed "Stomp!" 85%             # shorthand for edit --speed
```

Editing a row never rewrites the day log. What you played last Tuesday was
called what it was called last Tuesday.

## Moving a row to another module

A lick you filed under SONGS turns out to be slap practice; a tune you were
drilling as TECHNIQUE has become repertoire. Move it rather than typing it out
again somewhere else:

```bash
uv run practice move "Stomp!" --to SLAP
uv run practice move espresso "love me jeje" --to SLAP   # several at once
uv run practice move SONGS/espresso --to SLAP            # if the name repeats
```

On the page, every row in a module has a tick box, and under the table there is
a **move ticked rows to** picker: tick as many as you like, choose the module,
click **move**. They leave the queue you are looking at and turn up in the
other one.

The row takes everything with it — how many times you have played it, when it
is next due, the speed, the files attached to it. **The day log does not
change**: what you practised on Tuesday still says what it said on Tuesday, and
still counts towards the bucket it counted towards then. Only what you play
from now on subtotals into the new module's log group.

Two rows in one module cannot have the same name, so a move into a module that
already has that name is refused, and nothing moves — not even the other rows
you ticked. Rename one of them, or archive the one you have finished with.
Archived rows are not moved at all; `restore` them first.

## Putting things away

Two ways, and the difference matters:

```bash
uv run practice archive "Stomp!"        # out of the module, still in the log
uv run practice restore "Stomp!"
uv run practice module archive SLAP     # the module and all its rows at once
uv run practice module restore SLAP

uv run practice delete "Stomp!"         # gone, and only for mistakes
uv run practice module delete SLAP [--force]
```

**Archiving is the normal move.** The row leaves the module's list and stops
turning up in `next`, and everything it did is still in the day log and still
adds up. Archiving a module takes all of its rows out in one go.

**Deleting is for mistakes** — the module you named wrong five minutes ago. It
is refused for anything the day log points at, and tells you to archive it
instead; a log with a hole in it is worse than a module you have stopped using.
`module delete --force` takes the rows with it, and is refused just the same
once any of them has been practised.

## Keeping a copy

The spreadsheet gave you version history for free and a file on your disk does
not:

```bash
uv run practice db dump    # writes backups/practice.sql
```

(or `make db-dump`, which is the same thing)

That is plain text, one line per row, so it can live in a git repository and be
read in a diff.

---

# Part 2 — Building a practice track

## What the tool does

You have a tricky four bars. You can play them slowly. You cannot play them
in time, and you cannot play them without looking.

`loop` takes a short piece of audio and builds a practice track from it: the
same passage, over and over, with bits of it replaced by silence. The silence
is the point. Where the recording stops, you keep playing, and the next time
it comes back in you find out whether you were still in the right place.

Nothing is stretched or slowed down. Silence is exactly as long as the audio
it replaces, so the pulse never moves.

## What you need

- **A snippet.** A few seconds of the tune, cut out as a `.wav` or `.mp3`.
- **A marker file** (optional, but it is what makes everything below work).
  This is a text file exported from
  [Transcribe!](https://www.seventhstring.com/xscribe/overview.html), saying
  where each bar and each beat falls in your snippet.
- **A settings file.** A short text file, ending in `.yml`, where you say
  what you want. This guide is mostly about writing that.

After the one-off setup you only ever type one command.

## Marking up the snippet

In Transcribe!, drop a marker on every barline, and a beat marker on every
beat. Then **File → Export markers** to a `.txt` file next to your audio.

Three things are worth knowing:

- **Mark the pickup.** The tool lines the first bar up with the very start of
  the snippet. Any audio *before* your first marker cannot be reached, and it
  pushes everything else out of place. If your snippet starts on an upbeat,
  put a marker on that upbeat.
- **A short first bar is a pickup.** If the first bar has fewer beats than the
  rest, the tool treats it as an upbeat rather than a bar, and calls it bar
  **0**. Bar **1** is still the first full bar. Beat markers before your first
  barline count as that pickup too, so a snippet that starts mid-bar needs no
  barline of its own on the upbeat.
- **A last marker with nothing under it is a barline, not the end.** If you
  dropped a marker on the closing barline, it closes the last bar and is never
  played, and you can end a span on it. It does not cut the snippet short: a
  marker dropped by hand sits a little before the audio stops, and that tail
  is played as the end of the last bar. The tool says how long it is, and
  warns when it is longer than a beat — that means your markers cover less
  than your audio.

You can name markers whatever you like — `A1`, `D51`, `CHORUS`. Those names
become the names you use below.

## Writing the settings file

Make a file called something like `practice.yml`, in the same folder as your
audio, and put this in it:

```yaml
snippet: I Want You Back - loop 1.wav
marker_file: I Want You Back - loop 1.txt
output: I Want You Back - practice 1.wav

sections:
  - name: The whole thing, twice
    repeat: 2
    bars: "1111"
```

Read that as: take this snippet, take these markers, and write the result to
that file. Then play one **section**: all four bars, twice through.

If you keep everything in one folder, you can name the folder once at the top
and then use only file names:

```yaml
root: ~/Music/Jacksons 5
snippet: I Want You Back - loop 1.wav
```

## Sections

The file is a list of sections, played one after another, top to bottom. Each
section says how many times to `repeat` it, and gives a **pattern**.

There are four kinds of pattern, and each section uses exactly one.

### `sequence` — one character per pass

```yaml
  - name: Play it, imagine it, play it
    repeat: 1
    sequence: "1x1x"
```

`1` plays the whole snippet. `x` replaces the whole snippet with silence of
the same length. So this is: play, silence, play, silence.

### `bars` — one character per bar

```yaml
  - name: Lose the last bar
    repeat: 4
    bars: "111x"
```

One character per bar of your snippet, in order. Four bars, four characters.

### `beats` — one character per beat

```yaml
  - name: Lose the end of every bar
    repeat: 4
    beats: "1111 1111 1111 11xx"
```

One character per beat. Spaces are ignored, so group them by bar to keep them
readable. This is the one that gets you playing through the gaps.

### `markers` — pick out any span you like

The first three chop the snippet up on a grid. `markers` lets you say
"from here to there", in any order, as many times as you want:

```yaml
  - name: Drill bar 1, then run into bar 3
    repeat: 3
    markers: "[1-2][1-2][1-2] [JOHN-3]"
```

Each `[...]` is one span. What can go inside:

| Written | Means |
| --- | --- |
| `[4]` | bar 4 |
| `[D51]` | the bar or beat you named D51 |
| `[1.4]` | bar 1, beat 4 |
| `[JOHN]` | the text block you called JOHN |
| `[1-3]` | from bar 1 up to where bar 3 starts |
| `[1.4-3]` | from bar 1 beat 4 up to bar 3 |
| `[4-END]` | bar 4 through to the end of the snippet |
| `[4-93]` | bar 4 up to the closing barline, stopping short of its tail |
| `[4x]` | bar 4, silent |

Four rules cover the rest:

- **An end is where the named thing begins.** `[1-3]` is bars 1 and 2. Bar 3
  is where it stops, not something it includes.
- **A span with no end of its own runs to wherever the next one starts**, or
  to the end of the snippet if nothing follows. That is what lets
  `[1.1][UP1][UP2]` cut the snippet into three consecutive pieces.
- **To repeat or reorder, give each span its own end.** `[1][1]` is two spans
  of nothing, because the first is closed by the second. `[1-2][1-2]` is bar 1
  played twice.
- **`END` always means the end of the snippet**, wherever you write it.
- **A mark past the end of the snippet can close a span, but not open one.**
  Cut a loop on a barline and the hit just after it is still in the marker
  file. `[M6-M7]` is fine — it stops where the audio does. `[M7]` on its own
  has no audio in front of it, so it is skipped, with a warning naming it,
  and the rest of the pattern plays as written.

A trailing `x` silences a span — unless a bar really is *called* `D51x`, in
which case `[D51x]` plays it. Names win.

## Drills

A **drill** is one line that stands for a whole run of sections. You name the
regions of the phrase, and the tool takes them away one at a time:

```yaml
  - name: heaven
    drill: "[START][M1.1][M2.1][M3.1-END]"
    steps: [widen, solo]
    reference: 1
    repeat: 3
    keep: 1
```

With four regions called A, B, C and D, and `keep: 1` holding A:

| Step | What it does |
| --- | --- |
| `each` | one region at a time: Bx, then Cx, then Dx |
| `head` | a growing head: Bx, then BxCx, then BxCxDx |
| `tail` | a growing tail: Dx, then CxDx, then BxCxDx |
| `build` | a shrinking tail, so the phrase grows back a region at a time |
| `widen` | a window that slides along, widens by one, and slides again |
| `solo` | each region in turn as the only one still sounding |

The other settings:

- `steps` — which drills to run, in the order given. The default is
  `[widen, solo]`.
- `keep` — how many regions at the front to leave alone, so you always get a
  run-up. `keep: 0` lets the silence reach everything, so `tail` finishes on
  total silence.
- `repeat` — how many times each silenced version is played.
- `reference` — how many times the plain, unsilenced phrase is played before
  each step, so you hear what you are aiming at.
- `cycle` — how many times the regions are laid down to make one pass. With
  `cycle: 2` the phrase keeps turning while the hole moves through it, so you
  hear the silence in time rather than as a gap.

To see exactly what a drill will produce before you commit to it, run it with
`--expand` (below). It prints the sections the drill stands for and stops. You
can paste those back in its place and edit them by hand.

## Running it

Open Terminal, go to the project folder, and run:

```bash
uv run loop ~/Music/Jacksons\ 5/practice.yml
```

Or, to see what a drill stands for without building any audio:

```bash
uv run loop --expand ~/Music/Jacksons\ 5/practice.yml
```

It prints what it found in your marker file — the bars, the beats, the text
blocks — and then what it is doing for each section. On a Mac it opens the
result in Transcribe! when it is done. On anything else that very last step
fails with a "no such file" — the practice file has already been written by
then, so ignore it.

## When it complains

The messages are meant to be read. A few common ones:

- **"no such bar, beat or text block: X"** — you named something that is not
  in the marker file. The end of the message names exactly the part that did
  not resolve. Scroll up: the tool prints the whole score as it read it, with
  every address you *can* use.
- **"X has 3 beats, expected 4"** — a bar in the middle of the snippet has an
  odd number of beat markers. Usually a missed or a doubled tap. The tool
  prints the beat times so you can see which. It is a warning, not an error.
- **"has nowhere to run"** — a span is closed by the one after it, and the one
  after it starts earlier. Either put the spans in time order, or give this
  one an end of its own.
- **"Skipped [M7]: past the end of the score"** — a warning, not an error. The
  block is written after the snippet stops, so that one span is dropped and
  everything else plays. Re-export the snippet a little longer if you meant to
  include it. Where a pattern has nothing else in it, it is an error instead.
- **"Markers run past the end of the snippet"** — the marker file and the
  audio are not the same passage.
- **"beats has 16 characters but the markers define 15 beats"** — count them
  again; the message tells you the shape it expected.

An error never leaves a half-written file behind. Fix the line it names and
run it again.
