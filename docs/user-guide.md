# Practising with beemo — a user guide

This guide is for playing, not programming. It assumes you can open a
Terminal window, type one command into it to start the app, and use a browser.

There are two halves, and they are heading towards being one:

- **`practice`** keeps track of *what* to play — every exercise, how fast you
  are playing it, when you last did it, and when it comes back. It is the
  spreadsheet, as a page in your browser.
- **Drills** build the practice track itself: a passage over and over with
  bits of it — a bar, a beat, a track — taken out. A drill is a short script,
  written in the tune's studio.

Part 1 below is keeping track. Part 2 is drills. Read whichever you need.

## Installing it

You do this once. You need [uv](https://docs.astral.sh/uv/) 0.11 or newer, which
brings the right Python, and `ffmpeg`, which the app uses for every sound file
that is not a `.wav`. On a Mac with [Homebrew](https://brew.sh):

```bash
brew install uv ffmpeg
git clone https://github.com/gotofritz/beemo.git
cd beemo
make setup
```

**Detect bars** (optional) needs beat-this, a beat tracker built with Rust. Install
Rust from [rustup.rs](https://rustup.rs), then, in the `beemo` folder:

```bash
make beat-this
```

It builds beat-this and downloads its model (about 83 MB) into
`~/.local/share/beemo/beat-this`, once; set `BEEMO_BEAT_THIS` to keep it
somewhere else. The app never goes online to use it.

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
- A row can also carry its **material**: the sound files you play along to.
  Attach them once and they are in front of you every time that row comes up.

Everything lives in one file: `~/.local/share/beemo/practice.db`. Set
`BEEMO_DB` to keep it somewhere else.

The app used to be called music-tools. If you used it then, the first `make serve`
moves `~/.local/share/music-tools` to `~/.local/share/beemo`, everything in it
as it was, and leaves a link at the old name. The old `MUSIC_TOOLS_` settings
in your `.env` still work; rename them to `BEEMO_` when you like.

## Starting it

Open Terminal in the project folder and run:

```bash
make serve
```

That opens a browser on `http://127.0.0.1:8567/`. It runs on your own machine
and nowhere else: nothing is uploaded, nothing is fetched, and it works with
the wifi off. Leave the Terminal window open while you practise, and press
`ctrl-c` in it when you are done.

`make serve PORT=9000` moves it if something else is on that port, and
`make serve BROWSER=no` starts it without opening a window.

### Keeping your settings

To keep settings such as these between sessions, put them in a file called
`.env` in the project folder. `.env.example` lists every one, with its default:

```bash
cp .env.example .env
```

Then uncomment the lines you want and change their values. `make` reads `.env`
every time it runs, and git leaves it out. A setting typed in the shell or
after `make`, like `make serve PORT=9000`, still wins over the file.

## A practice session

**Starting and stopping are a pair.** Starting an exercise puts it in the day
log straight away, running from that moment; stopping it closes that line and
moves its schedule on. You never type a time. One thing runs at a time, so
switching to another exercise asks how the running one ends.
**The gaps are gaps**: the coffee, the phone call and the walk round the block
are simply not in the log, and there is no clock to stop when you are finished
for the evening.

A day ends at 4am, not midnight — practice past midnight belongs to the evening
it started in. An exercise left running from an earlier day is dropped rather
than closed at a time nobody chose.

**The bar at the top** of every page has the beemo mark, the screens —
**01 today**, **02 catalogue**, and **03 studio** while one is open — with the
one you are on outlined in yellow, and **undo** and **redo** at the right.

**The first page is today.** On a wide window the log is on the left and the
totals and the days before are in a column on the right; on a phone they stack.

![Today: the running card with its readout, the log, and the totals and earlier days at the right](today.png)

- **The card at the top of the log** starts with the **finder**: a box where
  you type part of an exercise's name, and under it a menu of the modules.
  The list under them stays empty until the box has at least three letters,
  or a module is chosen, or both. Three letters search every module; a module
  lists its exercises, overdue first; both together list that module's
  matches. Click an exercise and it starts: the clock starts then. A **♪**
  beside a name means the exercise has a sound file: click the ♪, not the
  name, to go to its studio without starting anything.
- **Under the finder is what you are practising right now**. Big yellow
  figures at the top read out how long you have been on it, counting on by the
  second, the speed, and the BPM that works out to. Under them: what it is,
  since when, its name, speed, target BPM and notes — editable
  where they are — and the list of its media (names, order, remove, mix, add
  to a set, and **+ add**), with a **studio** link when it has a sound file.
  Nothing plays here: the player is in the studio.
  Under it are the five **stop** buttons — `normal`, `short`, `long`,
  `rotate`, `hold` — and **discard**.
- **The finder stays** while you practise. Click another exercise in it and a
  box asks how the one running ends: one of the five stops, **discard**, or
  **cancel**. Pick a stop or discard and the running one closes that way and
  the new one starts. Starting or switching clears the finder; after a stop
  or a discard, what you had typed and chosen is still there.
- **Forgot to start it?** With nothing running, and once a line has been
  logged today, each exercise in the finder has a small **done** beside it.
  Click it and pick one of the five stops: the log gets a line for that
  exercise from the end of the last line until now, and its schedule moves on,
  just as if you had started it on time. **cancel** changes nothing.
- **Log** is today, line by line, with the entry that is running now counting
  up. **Totals** underneath is the subtotal per log group and the total for the
  day. A line whose exercise has a sound file has a **♪** after its name,
  on earlier days too, which goes to the studio.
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
- **remove**, at the end of a line, takes that line out of the log —
  for the block that should not be there at all, rather than one that needs
  correcting. It asks first, and the day's totals are worked out again
  without it.
- What is **due** is not here — it lives in the **catalogue**, one click away in
  the bar at the top, because a queue belongs to the module it is scheduled
  in.
- The line that is **running** gets no boxes: that one is
  what you are playing, and **done** and **discard** on the card are what move
  it. It becomes editable once it is closed, like every other line.
- With nothing running, the card holds the finder and, once the day has
  something in it, **END**. END is "done for the day": its log, totals and
  all, moves to the top of **Earlier**, and today starts blank. Nothing is
  deleted. Start anything and the day is
  today's again, log and totals back. END is
  refused while something is running: stop or discard that first.

**The catalogue** is where the modules and their exercises are *set up*:
adding, editing, moving, archiving and deleting. It is three columns, left to
right, like a file browser:

![The catalogue: modules, a module's exercises, and the card of one, with the path above them](catalogue.png)

Each column's heading says how many rows it holds, archived ones not counted,
and the line above the columns names the module and exercise you chose.

1. **Modules**, in their order, each with how many of its exercises are due.
2. **The module's exercises**, once you click a module: most overdue first,
   each with its speed worked out (`88 BPM (66%)`), overdue ones in red, and a
   red **no target** on any row that has none — a percentage of nothing cannot
   be resolved and cannot move the schedule, so fill those in as you meet them.
3. **The exercise's card**, once you click an exercise.

A click only redraws the columns to its right, and what you chose is in the
address, so a reload, the back button or a bookmark opens the same columns.

**Find an exercise** above the columns searches every module: type three
letters or more of a name and the exercises that contain them are listed, most
overdue first, each with its module. Click one to open its module and its card.
Archived exercises are not listed.

- **+** at the bottom of the first column adds a module (a name and a log
  group); it goes last. **+** at the bottom of the second adds an exercise to
  that module, due today, and opens its card. A name already in use is refused
  with a message at the top of the page.
- **The card** has the name, speed, target BPM, style, notes, due date and
  count. Change what you like and press **done** to save them all, or
  **cancel** to put back what is stored. While you type a speed the card shows
  what it works out to; a target that is not a positive number, a due date that
  is not a date, a count below 0 or a name already in use is refused with a
  message, nothing is saved, and the card keeps what you typed. Changing the
  due date moves the exercise to its new place in the list.
- **✎** at the end of a module opens *its* card in the second column, in place
  of the exercises: name, log group and position, saved together by **done**;
  **cancel** brings the list back unchanged. Renaming a module changes its
  slug.
- **Moving an exercise**: drag it from the second column onto another module
  in the first, or choose the module under its card and press **move**. Its
  dates, count, media and log come with it; a module that already has a live
  exercise of that name refuses it.
- **Media** are listed on the card with **+ add**, **✎** and **×** (see
  below). The card does not play them: when the exercise has a sound file,
  **open in the studio** goes to its page. In the second column, such an
  exercise has a **♪** at the end of its row, which goes there too.
- **archive**, on either card, takes it out of every queue after asking first.
  Archiving a module takes its exercises with it. Nothing is lost: the day log
  keeps every block, and the **▽** at the top of a column shows what is
  archived, dimmed, each with **restore** (refused if a live exercise has taken
  its name in the meantime).
- **delete**, on either card, is for mistakes. It asks first — for a module,
  naming how many exercises go with it. It is not there for anything the day
  log has a line for, nor for a module with such an exercise: archive that
  instead. An exercise's media go with it; the files themselves stay where
  they are.

Editing a row never rewrites the day log — what
you played last Tuesday is still called what it was called last Tuesday. The
log is corrected on its own, line by line, in the pages above.

One thing editing the log will not do: a line stays on the day it happened on,
so a session logged against the wrong evening cannot be dragged to another one.
Remove it and write it again on the right day instead.

## Undoing a change

Every page has **undo** and **redo** at the top right. Undo takes back the last
thing you changed, whichever page you changed it on: a stop, a switch, END, a
log line you edited or removed, an exercise or module you added, edited, moved,
archived or deleted, a file you attached, a drill you saved. The button says
what it will undo (`undo: done le freak`), so it never surprises you.

- A change that touched several things is one step: a switch undoes the stop
  and the start together, and deleting an exercise brings back its files with
  it.
- **Redo** makes an undone step again. Change anything else and there is
  nothing left to redo.
- **Cmd+Z** presses undo and **Cmd+Shift+Z** redo (Ctrl on other systems),
  unless you are typing in a box, which has an undo of its own.
- Undo reaches back to the start of the practice day, at 4am, and no further:
  yesterday's log stays as you left it.
- Opening and closing days in the log, choosing columns in the catalogue and
  rendering a drill change nothing, so there is nothing to undo.

## Attaching the tune to the row

On each exercise's card in the catalogue are the sound files that exercise is
practised from, with a frame round each track set (a lone file is a set of one),
one line for each file: **✎** to edit it, **×** to remove it, a ♪ and its label
(or the file's name when it has none). **✎** opens a small box with its path and
its label: change either and **save** (a new path keeps its place and its mix).
Inside each frame, **+ track** adds a file to that set. Below the frames,
**+ add** opens the same box empty and starts a new set; with nothing attached
it is the only thing there.

Only **sound files** can be attached, by path (anything starting with `/` or
`~`). A video, a score (`.pdf`, `.mscz`), a web link or a sentence is refused
with a message in the box. Videos, YouTube links, scores and notes could be
attached once; the upgrade that took them out deleted any that were stored, and
left the files themselves where they were. Run `make db-dump` before upgrading
if you want a copy of them (see [Keeping a copy](#keeping-a-copy)).

Files are **referenced where they are and never copied**, so a path has to be
absolute and has to point inside the folders the app is allowed to read —
normally your home directory and the app's own data directory — so file
your music however you like. The roots are there to keep the app out of the
machine's own files, not to tidy yours. The **?** in the add box lists them; set `BEEMO_MEDIA_ROOTS` (a
`:`-separated list, like `PATH`) to change them. Anything outside is refused
with a message rather than quietly read.

### Adding a sound file, step by step

1. In the catalogue, open the exercise's card and press **+ add**.
2. Copy the file's **absolute path** — the one starting with `/`. On a Mac,
   select it in Finder and press ⌥⌘C; on Linux use your file manager's "Copy
   path", or `realpath file.wav` in a terminal. The quotes Finder puts around it
   are fine; they are dropped. A file already attached to this row is refused
   (other rows may use the same file).
3. Paste it into the first box, name it in the second if you like, and press
   **add**. A path outside the allowed folders, or to a file that is not
   there, is refused with a message in the box.
4. The card now has an **open in the studio** link: the file plays there.

## The studio

Every sound file is in a track set, and every set has a **studio**: open it
from the exercise's card in the catalogue, or from the **studio** link on
today's running card, or from the **♪** beside its name in the finder, the
catalogue and the day log. The page is as wide as the window. From the top it
has the player, the rendered drill, and then three columns: the markers list,
the loops list, and the **drills** box, with the set's drills in a pulldown over
the script editor.

Two keys work anywhere on the page except while you type in a box:
**space** plays and pauses, and **Enter** goes back to the start.

### Markers

A marker is a point in the tune: a **section**, **phrase**, **bar**, **beat**,
**off beat** or **cue**. An off beat is halfway between two beats; a cue is
any other point that is not part of the meter, such as a fill or the end of a
loop. They belong to the track set, so every track shares them, and the set's
drills play the bars and beats you mark. A script can name an off beat or a
cue as a point, but neither is a beat of the score.

Pick a tool in **marker tools**, in the player's controls, by its button or
its key: **Esc** for the playhead (the button with the red pin), **S**
section, **P** phrase, **M** bar, **B** beat, **O** off beat, **C** cue, and **L** for
loops (see Loops). Each button shows its key; hover over it for its name.

- **While it plays**, a tool's key drops that marker where the playhead is.
  Tap along: the taps go in about a second at a time, and each batch is one
  step to undo. If your taps land late, set the **delay** (the tapping delay): that many
  milliseconds come off every tap. The browser remembers it.
- **While it is stopped**, the key picks the tool, and a click on the
  waveform places that marker. With the playhead, a click seeks as before.
- **Drag a marker's line** with the playhead tool to move it.

A marker you place or tap is in the list straight away, in grey italics until
it is saved, which takes a moment. If saving fails it is tried again; if it
fails twice the row turns red and says why, until you reload the page.

Two markers are never within 50 ms of each other. A lower kind dropped on a
higher one does nothing (a beat on a bar); a higher one raises the marker
there (a bar on a beat makes it a bar). An off beat and a cue count as the
lowest, level with each other. On the waveform a cue is a thin green line with
a tick at each end, so it doesn't look like an off beat.

Markers are named as a score is counted, and the names follow when you add or
delete one: each kind counts from 1 and never starts again, and a marker
counts for its own kind and every one below it. A section, three beats, a bar,
three beats and a phrase are **S1, B2, B3, B4, M2, B6, B7, B8, P2**. The list
shows one name, and hovering over a row shows the rest: P2 is also M3 and B9.
Off beats (**O1**, **O2**) and cues (**C1**, **C2**) each count on their own.

Off beats you had placed by hand before cues existed became cues when the app
was upgraded, so their names went from O to C. Each drill of a set that had
one has a note saying so: fix its script where it names them.

The **markers** list has a row for each, with its name, its time in seconds
and its kind. The **▶** that starts each row (or a double-click on the row)
moves the playhead to the marker; if it is playing, it plays on from there.

- **Double-click** a name or a time to change it. A name you give sticks
  through any renumbering; clear it, or type the marker's own counted name, to
  go back to the counted one. START, END, names like M7, and a name another
  marker already answers to are refused. While you edit a time, **↑** and
  **↓** (or the box's arrows) step it by 10 ms; it is saved when you press
  Enter or leave the box. Times are in seconds: 65.5 is 1:05.5.
- **Click** a row to select it, **shift-click** for a run and **Cmd-** or
  **Ctrl-click** for one more. **←** and **→** nudge the selection 10 ms
  (100 ms with shift); **Delete** or **Backspace**, or **delete** in the
  toolbar, deletes it. Each is one step to undo.
- **The kind** is a pulldown: pick another to change it. Unlike a tap, this can
  lower a marker as well as raise it (a bar to a beat, say). It keeps its time
  and any name you gave it, and the markers after it are numbered again. With
  two or more selected, **change type** in the toolbar gives them all one kind
  in one step.
- **show**, in the toolbar, has a box for each kind: untick beats to see just
  the bars. The waveform still draws every marker, and a marker you hide is no
  longer selected. START and END always show.

#### Detecting bars

The app can find the bars in the audio for you. Select two markers in the
list: START and END count, so START and END detect the whole tune, and a marker
after the intro and END leave the intro alone. Then tick what you want in the
toolbar above the list, which stays put while the list scrolls:

- **beats**: lay the beats between the bars too. Left alone, only bars are laid.
- **off beats**: one halfway between every two beats, with beats ticked.
- **a phrase every** so many bars (4), counted from the first bar detected:
  tick it to lay phrases too.

**Detect bars** listens to the set as you hear it: tracks you muted are left
out, so mute the others to detect from one track. It takes a few seconds the
first time, and no time at all after that, until you change the mix. Bars are
laid only between the two markers, in one step to undo. Markers you placed
yourself stay: a detected bar within 150 ms of one of your bars is not laid, and
one on your beat raises it to a bar, keeping its name.

Fix what it got wrong the usual way: drag, nudge, change the kind, rename or
delete. A detected marker you touch is yours from then on. Detect the same
stretch again and it first takes away the detected markers there that nobody
touched, and leaves yours and the rest of the tune alone.

**Delete markers** takes away markers in one step to undo: tick **automatic** for
the detected ones nobody touched, **manual** for the ones you placed or edited,
or both. A box is greyed out while the set has none of its kind.

Detect bars needs beat-this (see [Installing it](#installing-it)). Without it
the button is greyed out, and its tip says how to install it.

### Loops

A loop is a stretch of the tune between two markers, or between a marker and
the tune's **START** or **END**. It belongs to the track set, like the markers,
and is named after its two ends: **M5 – M9**. It follows them: move M9 and the
loop ends at the new time; add a bar before M5 and it becomes M6 – M10. Delete
either marker and its loops go too, and undo brings back both.

There are three ways to make one, and each is one step to undo:

- **The loop tool.** Pick **L** and click near a marker on the waveform, then
  near another: the loop runs between them. A click with no marker close by is
  refused, and says so.
- **From the markers list.** Select markers (shift-click a run) and press
  **create loops**, in the toolbar above the list: you get a loop between each two that are next to each other.
  START and END, the list's first and last rows, can be selected too, for a loop
  from the top of the tune or to its end.
  Pairs that have a loop already are skipped.
- **From a stretch you drag.** A drag across the waveform loops the player over
  it, as before; **save as loop**, in **controls**, keeps it. Hold **Option**
  (Alt) while you drag and each end snaps to the nearest marker. An end that is
  on no marker gets a **cue** made there, so the loop has two markers to
  hang on; START and END count at the very ends of the tune.

The **loops** list has a row for each, with its name and the times of its two
ends. **Double-click** a row to loop the player over it. **Click**,
**shift-click** and **Cmd-** or **Ctrl-click** select rows as in the markers
list; then **merge** replaces the selected loops with one from the first start
to the last end, and **delete** (or **Delete** or **Backspace**) removes them.
The same two markers never make two loops.

### The player

The studio shows the **waveform** with a red playhead, its pin on the time
axis. Click anywhere on it to jump there; drag across it to pick a stretch to
**loop**. Every control sits above the waves, in boxes: **controls** has
**play**/**pause** and **loop** (your stretch, or the whole file), **marker
tools** the markers, **timeline** the zoom (see below), and **adjust** the
three below. The time played and the
tune's length are to the left of the time axis.

- **speed** — a slider from 50% to 100% of the row's target BPM. It plays the
  file slower **without changing its pitch**, and writes the new speed back to
  the row in the notation the row already uses: `66%` stays a percentage, `88`
  stays a BPM. With no target BPM on the row the slider is greyed out; fill the
  target in first. Let go of the slider and the app renders the new speed —
  60%, 70%, 80%, 90% and the row's own speed are made when the file is
  attached, so those are instant; anything else takes a few seconds the first
  time. Playing carries on from where it was.
- **volume** — a slider from silent to full, for everything in the player. It
  is the player's own: not stored, and every load starts at full.
- **pitch** — up or down by up to 12 semitones, at the same speed. The first
  time you pick one the app renders it, which takes a few seconds; the result is
  kept and reused. Playing resumes where it was.

#### Zooming

The waves start with the whole tune across. To look closer:

- **+** and **−** in **timeline**, the keys **+** (or **=**) and **-**, or
  **Cmd** (or **Ctrl**) with **→** and **←**, zoom
  in and out around the playhead; **fit** or **0** shows the whole tune again.
  Undo and redo leave the zoom and the playhead where they were.
  With a stretch picked (dragged, or a loop double-clicked), **fit** zooms to
  it first, with a little room either side; press it again for the whole tune.
- **Cmd** or **Ctrl** with the mouse wheel, or a pinch on a trackpad, zooms
  around the pointer. The closest is two seconds across.
- Zoomed in, the wheel or a sideways swipe over the waves moves along the tune.
  The strip over the time axis is the whole tune, with a red box round the part
  you see: click it to jump there, or drag the box.
- While it plays, the view turns the page when the playhead runs off the right.
  Move the view yourself and it stays put until you press play again.

Zoomed in, the waveform sharpens a moment later, as the app works out just the
part in view. Clicks, drags, placing and tapping markers all work as before, at
the time under the pointer. The zoom is not kept: every visit starts at fit.

If the file has moved since it was attached, the player says which path it could
not find.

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
the left of each, in a box headed with the track's name (hover over it to see
a long one in full), are **M** (mute), **S** (solo — with any track soloed you hear only the
soloed ones), its **gain** and its **shift**: how many milliseconds later
(+) or earlier (−) it plays than the others, for a stem that was bounced a
little out. The arrow keys nudge it by 1 ms, shift-arrow by 10, and the wave
moves with it as you hear it. Gain, mute and shift are kept with the track,
so the mix is the same next time; solo is not. Loading a set takes a moment (the player counts the tracks in), and a set
plays in mono, which is what keeps eight tracks from filling the browser's
memory. Play a set to the end and the player says how closely the tracks agreed.
Without JavaScript a set is a stack of separate players, not in sync.

## Drills, written as scripts

A set's drills are in the pulldown at the top of the studio's **drills** box.
Click its button to open it; it stays open until you click the button again,
press Esc, or click anywhere else on the page. In it:

- **Click** a drill to select it alone: its script opens in the editor under
  the pulldown, without leaving the page, and the address names it.
- **Cmd-click** (Ctrl-click off a Mac) adds a drill to the selection or takes
  it out, and **Shift-click** selects every drill from the last one you clicked.
  With several selected, or none, the editor goes. The button says what is
  selected: a drill's name, "2 drills", or "no drill".
- **Double-click** a drill to rename it. Press Enter, or click away, to keep
  the new name; Esc leaves it as it was. The script you are writing is left
  alone.
- The first line, **new drill…**, makes one: type a name and press Enter.

**Delete**, beside the pulldown, deletes every selected drill; it is greyed out
until one is. Deleting several is one step: **undo** brings them all back.

A drill is a few lines saying what
to play and how, written against the tune's markers and tracks, and the page
checks it as you type. Mark the bars first (see Markers): `M1` is the first
section, phrase or bar you marked. Then:

```
[M2:M6] * 8              bars 2 to 6, the end of bar 6 included, eight times
[M2..M6] * 8             bars 2 to 5: up to where bar 6 starts
[M2:M8] * 2m             as many whole passes as fill two minutes
[M3] silent              bar 3's length of silence
[M2:M8] bass=0           one pass without the bass (0–100, or -6dB)
[M2:M8] solo drums       one pass with only the drums; mute works the same
let verse = [M2:M8]      name a range, then use it: verse * 4
repeat 8:                everything indented under it, eight times
    verse bass=100
    verse bass=0
speed 80%                at the top: the whole drill's speed
pitch -2                 at the top: semitones
```

Two more shapes, for drills that change as they go:

```
repeat n in 1..4:              n is 1, then 2, 3, 4; {…} works it out in a name
    [M{n}:M{n+3}]              bars 1–4, then 2–5, 3–6, 4–7
repeat n in 1..4:
    [M2:M8] drums=100          a line indented under a passage is one
        bass each bar: [B1:B{5-n}]=100  [B{6-n}:B4]=0   track's levels
```

The second plays the bass on all four beats of every bar the first time, then
beats 1–3, then 1–2, then beat 1 alone. Without `each bar`, an indented line's
ranges are ordinary bars and beats inside the passage: `bass: [M4]=0`.

A track is called by its name in the set, or `t1`, `t2`… in order. A track
the script does not mention plays as the mixer has it. With no `speed` line
the drill plays at the row's speed. Anything wrong is shown under the text
with its line and column; **render**, above the lists, saves the script and plays the result there,
and **download** beside it saves it as a `.wav` named after the drill. A set of more than four tracks starts with a
`tracks` line naming the four the drill uses.

### The console

Under the three columns is the **console**: a box for a few lines that edit
the set once, and **run**. It is for the jobs that are a dozen clicks by hand.
Each line is one command, and it names markers the way drills do (`M3`, `B9`,
`M7.B3`, a custom name, quoted if it has spaces):

```
M3 += 120ms            # move a marker later, or -= earlier; s or ms
M3 = 62.5s             # move it to a time in the tune
[M5..M9] -= 40ms       # move every marker from M5 up to where M9 starts
name M3 "chorus"       # give it a name; name chorus "" takes it away
del M3                 # delete it; del [B9:B12] deletes all of those
loop [M5:M9]           # make the loop from M5 to M9; del loop [M5:M9]
drill "verse" = """
[M1:M4] * 2
"""                    # make the drill, or replace its script; del drill "verse"
```

`[x:y]` runs to the end of `y` (to the next marker of its kind or higher) and
`[x..y]` stops where `y` starts, as in drills. The lines run in order, and each
sees what the ones above it did: after `del M3`, the bar that was M4 is M3.

A run is all or nothing. If any line cannot be done, nothing changes, and the
message at the top of the page says which line and why; the text stays in the
box to fix. A run that works reloads the studio with the box empty, and
**undo** takes the whole run back in one go. Nothing typed in the console is
kept. A drill's own script can never hold a command: rendering a drill never
changes anything.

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

| Stop button | What it does |
| --- | --- |
| `normal` | the normal interval |
| `short` | half of it — this one is not sticking |
| `long` | half again as long — this one is solid |
| `rotate` | to the back of this module's queue |
| `hold` | to the front: practised, but not learned |

They are the five stop buttons on today's card, and the choices when you
switch to another exercise.

## Keeping a copy

The spreadsheet gave you version history for free and a file on your disk does
not:

```bash
make db-dump    # writes backups/practice.sql
```

(`make db-dump DUMP_TO=somewhere.sql` writes it elsewhere)

That is plain text, one line per row, so it can live in a git repository and be
read in a diff.

The sounds the app makes (other speeds, pitches, rendered drills, waveforms) are
kept in a `cache` folder beside the database. Nothing in it needs a backup: any
of it can be deleted, and it is made again when it is next needed. Each time
`make serve` starts it trims that folder to 1 GB, throwing out what was used
least recently.

---

# Part 2 — Building a practice track

## What a drill is for

You have a tricky four bars. You can play them slowly. You cannot play them
in time, and you cannot play them without looking.

A drill is the same passage, over and over, with bits of it taken out — a
bar, a beat, one track of a set. The silence is the point. Where the
recording stops, you keep playing, and the next time it comes back in you
find out whether you were still in the right place. Nothing is stretched:
silence is exactly as long as the audio it replaces, so the pulse never moves.

A drill is written as a short **script**. The studio (Part 1, "Drills,
written as scripts") is the easy way in: it checks the script as you type and
plays the result. This part is the whole language, with a recipe for every
drill the old `loop` command had.

## What you need

- **The audio.** A snippet of the tune, or the whole tune, as `.wav` or
  `.mp3` — or up to four stems of it.
- **Markers**, made in the studio, saying where each bar and each beat falls.
- **A script**, saying what to play.

## Marking up the tune

In the studio, mark every barline as a **bar** (or a **section** or a
**phrase**, which are bars too), and every beat you want to name as a
**beat**. Tapping along while it plays is quickest; zoom in to put them right.

Three things are worth knowing:

- **The times are the tune's own.** Bar 1 is the first bar you marked, and it
  plays from where you marked it. Anything before it is still there:
  `[START:M1]` plays the intro and bar 1.
- **Bars are numbered from 1, in order.** Insert a bar before bar 7 and the old
  bar 7 is bar 8: a drill naming `M7` plays the new one. Every drill of the
  set then shows a note over its script, such as "a new bar before M7", and
  a dot in the pulldown. The note goes when you save a change to the script,
  or press **dismiss**. Undo brings it back.
- **The last bar runs to the end of the tune.** There is no closing barline to
  mark; end a range on the bar you want instead.

A marker you give a name — `CHORUS`, `big hit` — is a name a script can use:
`[CHORUS]` is that bar, or that beat.

## Writing a script

A script is a list of **passages**, played top to bottom. A passage is a
range of the tune in square brackets:

```
[M2:M6] * 8              bars 2 to 6, the end of bar 6 included, eight times
[M2:M8] * 2m             as many whole passes as fill two minutes (or 90s)
[M3] silent              bar 3's length of silence
[M2.B1:M2.B3]            beats 1 to 3 of bar 2
[START:CHORUS]           from the top to the end of the bar named CHORUS
[CHORUS:END]             from CHORUS to the end
```

A script calls a marker what the markers list calls it, and answers to all
of its names: **S** for sections, **P** phrases, **M** bars, **B** beats and
**O** off beats and **C** cues, each counted across the whole tune. A phrase that is the
third bar is `P2`, and also `M3` and `B9`. `M7.B3` is beat 3 of bar 7, while
`B27` is the 27th beat of the tune. Each one lasts until the next marker of
its kind or higher: `[P2]` runs to the next phrase or section, `[M3]` to the
next bar. A marker can also be called by the name you gave it, like `[A2]` or
`[D51]`. Put a name with spaces in quotes: `["big hit":END]`. The editor lists
the names the set has.

`[a:b]` runs from the start of `a` to the end of `b`. `[a..b]` stops where `b`
starts, so `[M2..CHORUS]` plays everything up to the chorus. `START`, `END`
and off beats and cues are points: `[O1:O2]` plays from one off beat to the
next, `[C1:C2]` from one cue to the next, and `[O1]` alone is an error. Inside an `each bar` line, `B3` means each bar's own
third beat. The old `BAR7` and `BAR7.B3` are gone: write `M7` and `M7.B3`.

With a set of stems, a passage can change how loud each track is, from 0 to
100 (or in dB, like `-6dB`). A track is called by its name in the set, or its
file name without the extension, or `t1`, `t2`…; `all` is every track:

```
[M2:M8] bass=0           one pass without the bass
[M2:M8] solo drums       one pass with only the drums
[M2:M8] mute keys, click
```

A track a passage does not mention plays as it is. A line indented under a
passage sets one track over **part** of it — some bars, or the same beats of
every bar:

```
[M1:M4]
    bass: [M4]=0                 the bass drops out for bar 4
    all each bar: [B3:B4]=0      everything stops on beats 3 and 4 of every bar
```

To save typing, name a range with `let`, and repeat a group of lines with
`repeat`; `repeat n in 1..4` counts, and `{…}` works a sum out inside a name:

```
let verse = [M2:M8]
repeat 8:
    verse
    verse bass=0
repeat n in 1..4:
    [M2:M8]      drums=100
        bass each bar: [B1:B{5-n}]=100  [B{6-n}:B4]=0
```

The last one plays the bass on all four beats of every bar, then beats 1–3,
then 1–2, then beat 1 alone. At the top of a script, `speed 80%` slows the
whole drill down at the same pitch, and `pitch -2` moves it in semitones. A
set of more than four tracks starts with `tracks bass, drums, keys, click`,
naming the four the drill uses. `#` starts a comment.

`config/example.loop` is a real one, thinning a four-bar passage out a beat
at a time.

## The old named drills, as scripts

The old `loop` command had named drills. Each one is a few lines of script,
here over a four-bar phrase with bar 1 kept and the rest drilled (the old
`keep: 1`), the plain phrase before each step (`reference: 1`) and each
drilled pass twice (`repeat: 2`):

| Drill | What it does | As a script |
| --- | --- | --- |
| `each` | one bar at a time | `repeat k in 2..4:` then `[M1:M4]` and `[M1:M4] * 2` with `all: [M{k}]=0` under it |
| `head` | a growing hole after bar 1 | the same, `repeat w in 1..3:` and `all: [M2:M{1+w}]=0` |
| `tail` | a growing hole at the end | `repeat w in 1..3:` and `all: [M{5-w}:M4]=0` |
| `build` | the phrase growing back | `repeat w in 3..1:` and `all: [M{5-w}:M4]=0` |
| `widen` | a hole that slides, widens, slides | `repeat w in 1..3:`, inside it `repeat s in 2..{5-w}:`, and `all: [M{s}:M{s+w-1}]=0` |
| `solo` | each bar alone | `repeat k in 1..4:`, `[M1:M4] silent * 2` with `all: [M{k}]=100` under it |

Written out, `each` is:

```
repeat k in 2..4:
    [M1:M4]
    [M1:M4] * 2
        all: [M{k}]=0
```

Change the numbers to drill beats instead of bars, two bars at a time, or
anything the named drills never offered.

## Running it

Write the script in the **studio** of the set, once its bars are marked. It is
checked as you type, and **render** mixes it into a `.wav` you can play. Once
it has played, **download** beside it saves that file, named after the drill
(`verse.wav`); it goes while you edit the script, and comes back with the next
render. Move a marker and the next render follows it.

## When it complains

Every message starts with the line and column it is about, and is meant to
be read:

- **"no bar called M19; the set has M1–M16"** — the script names a
  bar the markers do not have; the message says which bars there are. The
  same goes for S, P, B and O, and "the set has no phrases" when there are
  none.
- **"BAR7 is not a name any more: write M7"** — a script from before bars were
  called M.
- **"no track called piano; this set has bass, drums"** — likewise for tracks.
- **"START is a point, not a span"** — `START` or `END` on its own is a
  moment, not a stretch of time; give the range an end, like `[START:M2]`.
- **"[M6:M2] ends before it starts, so it plays nothing"** — a warning,
  not an error; the rest of the drill plays.
- **"… is for the whole passage, so it goes on the passage's own line"** —
  `bass=0` indented under a passage; move it up onto the passage's line.
- **"this set has no bars"** — nothing is marked as a bar, phrase or section
  yet: mark them in the studio.

An error never leaves a half-written file behind. Fix the line it names and
render it again.
