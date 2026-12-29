## Context

`mixer.js` draws every lane, the time axis and (since PR 88) the markers over the whole tune:
x is `t / total * width` everywhere, and `at(event)` turns a pointer back into a time. Peaks
come from `GET /media/{id}/peaks?buckets=1000`, cached in the render cache, at most 10,000 over
the whole file. The page has no tests for its JavaScript; the routes and the domain do.

## Goals / Non-Goals

**Goals:**
- One view, a start and a span in seconds, that every drawing and pointer conversion uses.
- A waveform that stays sharp when zoomed, without decoding in the browser.

**Non-Goals:**
- Vertical zoom, or a per-lane zoom.
- Saving the zoom between visits.
- Loops and selections (their change), beyond drawing the existing loop span in the view.

## Decisions

- **The view is `{ start, span }` in tune seconds**, clamped to the tune, span from 2 s to the
  whole length. Two helpers replace the arithmetic in place: `x(t)` and `t(x)`. A zoom keeps
  the time under the pointer (or the playhead, for keys and buttons) where it is, so zooming
  never makes the thing being looked at jump away.
- **Steps of √2** for buttons, keys and each wheel notch; a pinch's `deltaY` scales smoothly.
  The browser reports a trackpad pinch as a wheel event with `ctrlKey`, so one handler covers
  Cmd/Ctrl + wheel and pinch; `preventDefault` stops the page itself zooming.
- **Pan** with `deltaX` (a sideways swipe) or `deltaY` without a modifier, only when zoomed
  in, so scrolling the page over an unzoomed player still scrolls the page.
- **The overview strip** is a canvas under the axis: the whole tune's coarse peaks of the first
  lane, a box for the view. Click centres the view there; dragging the box moves it.
- **Peaks of a part**: `peaks(path, buckets, start, end)` reduces only the frames from start to
  end; the cache key includes both, so each zoomed part is computed once. The client asks for
  the visible part at 2 × the lane's width in pixels, 200 ms after the zoom or pan stops, and
  draws the coarse peaks until the part arrives. An answer for a view that is no longer shown is
  dropped.
- **Ticks**: the axis steps gain 0.1, 0.25 and 0.5 s, with labels as `m:ss.s` below a second.
- **Follow**: on each frame while playing, if the playhead passes the view's right edge, the
  view jumps so the playhead is at its left edge. A pan or overview drag sets `following =
  false`; play sets it back.

## Risks / Trade-offs

- [Many cache files for many zoomed parts] → each is a few kilobytes, and the cache is
  disposable.
- [Decoding a long file for each part] → a part is reduced from the decoded file once and
  cached; pydub decodes the whole file each time, which is the cost of the first look at each
  part. Acceptable for one player on one machine; it can be revisited if it is slow.
- [Gestures differ by browser] → the hand check covers mouse wheel, Ctrl + wheel and a
  trackpad pinch in Chrome and Firefox.
