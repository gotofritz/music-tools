## Context

`GET /drills/{id}/audio` already renders the saved script through the cache
(`drills.render`) and answers with `FileResponse(..., filename=f"{name}.wav")`. The
studio's **render** link points at it with a `download` attribute, which is the
fallback without JavaScript; `drill_editor.js` takes the click, saves the script,
fetches the audio as a blob and plays it in an `<audio>`. Saving that audio from the
player's menu gives a blob name.

## Goals / Non-Goals

**Goals:** one click to keep the drill that was just heard, under its name, with no
second render.

**Non-Goals:** other formats (mp3, flac); exporting several drills at once; naming
the file after the exercise as well; a download of an unsaved script.

## Decisions

- **The download is a plain link** to the existing audio route, with `download`
  set to the file name. The browser fetches it; the cache key is the same as the
  render's, so it is a cache hit. No blob is kept for it.
- **It shows only after a render, and hides on an edit.** The route renders the
  *saved* script; render saves first. So after a render, saved and heard are the
  same file; an edit in the box breaks that until the next render.
- **The file name is the drill's name**, with `/ \ : * ? " < > |` and control
  characters made `-`, trimmed, and `drill` if nothing is left. One small pure
  helper beside the route; Starlette encodes non-ASCII names in
  `Content-Disposition` itself.
- **No new route.** The render link and the download link share one URL.

## Risks / Trade-offs

- A cache that was cleared between render and download renders again: slower, still
  right.
- Two drills of the same name download to the same file name; the browser numbers
  the second.
