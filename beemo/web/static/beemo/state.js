// The studio's one state: a track set's markers, loops and drills, the
// selection and the view. Every studio component draws from it and listens
// for its events: markers, loops, drills, selection, view, passed, problem and
// written. It knows nothing of the DOM.
//
// A write changes the state first and the server second. The change shows at
// once, marked pending where the server still has to work something out (a
// counted name, a loop's name). The answer is the set's whole state, which
// replaces the pending parts. A refusal takes the change back and says why,
// except for a new marker, which stays on show as failed.
//
// Writes go out one at a time, in order, so an answer never overwrites a later
// change: the state shown is always the last answer with the changes still in
// flight applied on top of it.

const PENDING = "…";
const TAP_HOLD = 1000; // ms after the last tap before a batch of taps is sent

export class Refused extends Error {}

export class StudioState extends EventTarget {
  constructor(groupId, { fetch: fetcher } = {}) {
    super();
    this.groupId = groupId;
    this._fetch = fetcher ?? ((...args) => window.fetch(...args));
    this._answered = { end_ms: null, markers: [], loops: [], drills: [] };
    this._writes = []; // applied here, not yet answered; the first is in flight
    this._failed = []; // new markers the server refused
    this._sending = false;
    this._temp = 0;
    this._shown = {};
    this._crossed = null;
    this.markers = [];
    this.loops = [];
    this.drills = [];
    this.endMs = null;
    this.selection = { markers: new Set(), loops: new Set() };
    this.view = { startMs: 0, endMs: null };
  }

  /** Whether every write has been answered. */
  get idle() {
    return this._writes.length === 0;
  }

  async load() {
    this._answered = await this._send("GET", `/studio/${this.groupId}/state`);
    this._derive();
  }

  markerById(id) {
    return this.markers.find((marker) => marker.id === id);
  }

  loopById(id) {
    return this.loops.find((loop) => loop.id === id);
  }

  // --- the selection, the view and the playhead -------------------------

  select(kind, ids) {
    this.selection[kind] = new Set(ids);
    this._emit("selection", { kind });
  }

  setView(startMs, endMs) {
    this.view = { startMs, endMs };
    this._emit("view", this.view);
  }

  /** Where the playhead is. Cheap enough for every frame: it says `passed`
   *  only when the playhead has crossed a marker, with the one before it and
   *  the one after. */
  cross(atMs) {
    const index = lastAtOrBefore(this.markers, atMs);
    if (index === this._crossed) return;
    this._crossed = index;
    this._emit("passed", {
      before: this.markers[index] ?? null,
      after: this.markers[index + 1] ?? null,
    });
  }

  // --- markers ----------------------------------------------------------

  addMarkers(taps) {
    const made = taps.map(({ kind, atMs }) => this._pendingMarker(kind, atMs));
    return this._write({
      url: `/studio/${this.groupId}/markers`,
      form: { kind: taps.map((t) => t.kind), at_ms: taps.map((t) => t.atMs) },
      change: (draft) => draft.markers.push(...made.map((m) => ({ ...m }))),
      refused: (message) => this._fail(made, message),
      retry: true,
    });
  }

  /** A marker tapped while playing: shown at once, and sent with the others
   *  tapped in the same run, a moment after the last, as one step. */
  tap(kind, atMs) {
    let batch = this._writes.find((write) => write.taps && write.held);
    if (!batch) {
      const taps = [];
      batch = {
        method: "POST",
        url: `/studio/${this.groupId}/markers`,
        taps,
        held: true,
        retry: true,
        get form() {
          return { kind: taps.map((t) => t.kind), at_ms: taps.map((t) => t.at_ms) };
        },
        change: (draft) => draft.markers.push(...taps.map((m) => ({ ...m }))),
        refused: (message) => this._fail(taps, message),
      };
      batch.done = new Promise((resolve) => { batch.resolve = resolve; });
      this._writes.push(batch);
    }
    batch.taps.push(this._pendingMarker(kind, atMs));
    clearTimeout(batch.timer);
    batch.timer = setTimeout(() => this.sendTaps(), TAP_HOLD);
    this._derive();
    return batch.done;
  }

  /** Send the taps held back now, as when the player stops. */
  sendTaps() {
    for (const write of this._writes) {
      if (!write.held) continue;
      clearTimeout(write.timer);
      write.held = false;
    }
    this._pump();
  }

  editMarker(id, { name, atMs }) {
    const form = name !== undefined ? { name } : { at_ms: atMs };
    return this._write({
      method: "PATCH",
      url: `/markers/${id}`,
      form,
      change: (draft) => {
        const marker = draft.markers.find((m) => m.id === id);
        if (!marker) return;
        if (name !== undefined) {
          marker.custom = name.trim() || null;
          marker.name = marker.custom ?? PENDING;
        } else {
          marker.at_ms = atMs;
        }
      },
    });
  }

  nudgeMarkers(ids, byMs) {
    const picked = new Set(ids);
    return this._write({
      url: `/studio/${this.groupId}/markers/nudge`,
      form: { id: ids, by_ms: byMs },
      change: (draft) => draft.markers.forEach((m) => { if (picked.has(m.id)) m.at_ms += byMs; }),
    });
  }

  retypeMarkers(ids, kind) {
    const picked = new Set(ids);
    return this._write({
      url: `/studio/${this.groupId}/markers/kind`,
      form: { id: ids, kind },
      change: (draft) => draft.markers.forEach((m) => {
        if (!picked.has(m.id)) return;
        m.kind = kind;
        if (!m.custom) m.name = PENDING;
      }),
    });
  }

  deleteMarkers(ids) {
    const picked = new Set(ids);
    return this._write({
      url: `/studio/${this.groupId}/markers/delete`,
      form: { id: ids },
      change: (draft) => { draft.markers = draft.markers.filter((m) => !picked.has(m.id)); },
    });
  }

  clearMarkers({ manual = false, automatic = false }) {
    return this._write({
      url: `/studio/${this.groupId}/markers/clear`,
      form: { manual, automatic },
      change: (draft) => {
        draft.markers = draft.markers.filter((m) => !(m.laid ? automatic : manual));
      },
    });
  }

  // --- loops ------------------------------------------------------------

  /** A loop between two markers; null is START or END. */
  makeLoop(start, end) {
    const made = this._pendingLoop();
    return this._write({
      url: `/studio/${this.groupId}/loops`,
      form: { start: start ?? "START", end: end ?? "END" },
      change: (draft) => draft.loops.push({
        ...made, start_marker_id: start, end_marker_id: end,
        start_ms: timeOf(draft, start ?? "START"), end_ms: timeOf(draft, end ?? "END"),
      }),
    });
  }

  loopFromSpan(startMs, endMs) {
    const made = this._pendingLoop();
    return this._write({
      url: `/studio/${this.groupId}/loops/span`,
      form: { start_ms: startMs, end_ms: endMs },
      change: (draft) => draft.loops.push({ ...made, start_ms: startMs, end_ms: endMs }),
    });
  }

  /** A loop for each pair of neighbours among the markers picked. */
  loopsFromRun(ids, { start = false, end = false } = {}) {
    const made = ids.map(() => this._pendingLoop());
    return this._write({
      url: `/studio/${this.groupId}/loops/run`,
      form: { id: ids, start, end },
      change: (draft) => {
        const ends = [
          ...(start ? ["START"] : []),
          ...draft.markers.filter((m) => ids.includes(m.id)).map((m) => m.id),
          ...(end ? ["END"] : []),
        ];
        for (let i = 0; i + 1 < ends.length; i += 1) {
          draft.loops.push({
            ...made[Math.min(i, made.length - 1)],
            id: `${made[0].id}.${i}`,
            start_ms: timeOf(draft, ends[i]),
            end_ms: timeOf(draft, ends[i + 1]),
          });
        }
      },
    });
  }

  mergeLoops(ids) {
    const picked = new Set(ids);
    const made = this._pendingLoop();
    return this._write({
      url: `/studio/${this.groupId}/loops/merge`,
      form: { id: ids },
      change: (draft) => {
        const merged = draft.loops.filter((l) => picked.has(l.id));
        if (merged.length === 0) return;
        draft.loops = draft.loops.filter((l) => !picked.has(l.id));
        draft.loops.push({
          ...made,
          start_ms: Math.min(...merged.map((l) => l.start_ms)),
          end_ms: Math.max(...merged.map((l) => l.end_ms)),
        });
      },
    });
  }

  deleteLoops(ids) {
    const picked = new Set(ids);
    return this._write({
      url: `/studio/${this.groupId}/loops/delete`,
      form: { id: ids },
      change: (draft) => { draft.loops = draft.loops.filter((l) => !picked.has(l.id)); },
    });
  }

  // --- drills and the console --------------------------------------------

  makeDrill(name) {
    const made = { id: this._tempId(), name, source: "", note: null, pending: true };
    return this._write({
      url: `/groups/${this.groupId}/drills`,
      form: { name },
      change: (draft) => draft.drills.push({ ...made }),
    });
  }

  renameDrill(id, name) {
    return this._write({
      url: `/drills/${id}/name`,
      form: { name },
      change: (draft) => drillIn(draft, id, (d) => { d.name = name; }),
    });
  }

  saveDrill(id, source) {
    return this._write({
      url: `/drills/${id}`,
      form: { source },
      change: (draft) => drillIn(draft, id, (d) => { d.source = source; }),
    });
  }

  dismissNote(id) {
    return this._write({
      url: `/drills/${id}/note/dismiss`,
      form: {},
      change: (draft) => drillIn(draft, id, (d) => { d.note = null; }),
    });
  }

  deleteDrills(ids) {
    const picked = new Set(ids);
    return this._write({
      url: `/groups/${this.groupId}/drills/delete`,
      form: { id: ids },
      change: (draft) => { draft.drills = draft.drills.filter((d) => !picked.has(d.id)); },
    });
  }

  /** A command script, run once. What it does is the server's to work out. */
  runConsole(script) {
    return this._write({ url: `/studio/${this.groupId}/console`, form: { script } });
  }

  // --- undo ---------------------------------------------------------------

  /** Undo and redo fetch the state again: no reload, so the audio plays on. */
  async undo() {
    return this._step("/undo");
  }

  async redo() {
    return this._step("/redo");
  }

  async _step(url) {
    await this.settled();
    try {
      await this._send("POST", url, {});
    } catch (refused) {
      this._emit("problem", { message: refused.message });
      return false;
    }
    await this.load();
    this._emit("written");
    return true;
  }

  /** A promise that resolves once every write has been answered. */
  settled() {
    if (this.idle) return Promise.resolve();
    return new Promise((resolve) => {
      const check = () => {
        if (!this.idle) return;
        this.removeEventListener("answered", check);
        resolve();
      };
      this.addEventListener("answered", check);
    });
  }

  // --- the machinery -----------------------------------------------------------

  _write({ method = "POST", url, form, change, refused, retry = false }) {
    let resolve;
    const done = new Promise((r) => { resolve = r; });
    this._writes.push({ method, url, form, change, refused, retry, resolve });
    this._derive();
    this._pump();
    return done;
  }

  async _pump() {
    if (this._sending || this._writes.length === 0 || this._writes[0].held) return;
    this._sending = true;
    const write = this._writes[0];
    let outcome;
    for (let tries = write.retry ? 2 : 1; tries > 0; tries -= 1) {
      try {
        this._answered = await this._send(write.method, write.url, write.form);
        outcome = { ok: true };
        break;
      } catch (refused) {
        outcome = { ok: false, message: refused.message };
      }
    }
    if (!outcome.ok) write.refused?.(outcome.message);
    this._writes.shift();
    this._sending = false;
    this._derive();
    if (outcome.ok) this._emit("written");
    else this._emit("problem", { message: outcome.message });
    this._emit("answered");
    write.resolve(outcome);
    this._pump();
  }

  async _send(method, url, form) {
    const init = { method, headers: { Accept: "application/json" } };
    if (form !== undefined) {
      init.body = encode(form);
      init.headers["Content-Type"] = "application/x-www-form-urlencoded";
    }
    const answer = await this._fetch(url, init);
    const body = answer.status === 204 ? null : await answer.json().catch(() => null);
    if (!answer.ok) throw new Refused(body?.detail ?? `refused: ${answer.status}`);
    return body;
  }

  /** What is shown: the last answer, with the writes in flight applied on top. */
  _derive() {
    const draft = structuredClone(this._answered);
    for (const write of this._writes) write.change?.(draft);
    draft.markers.push(...this._failed.map((m) => ({ ...m })));
    draft.markers.sort((a, b) => a.at_ms - b.at_ms || String(a.id).localeCompare(String(b.id)));
    draft.loops.sort((a, b) => a.start_ms - b.start_ms || a.end_ms - b.end_ms);
    this.endMs = draft.end_ms;
    for (const kind of ["markers", "loops", "drills"]) {
      const text = JSON.stringify(draft[kind]);
      if (text === this._shown[kind]) continue;
      this._shown[kind] = text;
      this[kind] = draft[kind];
      if (kind === "markers") this._crossed = null;
      this._emit(kind);
    }
  }

  _pendingMarker(kind, atMs) {
    return {
      id: this._tempId(), kind, at_ms: atMs, name: PENDING, custom: null,
      aliases: [], laid: false, pending: true,
    };
  }

  /** New markers the server would not keep: on show as failed, with why,
   *  until the page is loaded again. */
  _fail(made, message) {
    this._failed.push(...made.map((m) => ({ ...m, pending: false, failed: true, reason: message })));
  }

  _pendingLoop() {
    return {
      id: this._tempId(), name: PENDING, start_ms: 0, end_ms: 0,
      start_marker_id: null, end_marker_id: null, pending: true,
    };
  }

  _tempId() {
    this._temp += 1;
    return `new-${this._temp}`;
  }

  _emit(type, detail = null) {
    this.dispatchEvent(new CustomEvent(type, { detail }));
  }
}

/** The index of the last marker at or before `atMs`; -1 before the first. */
function lastAtOrBefore(markers, atMs) {
  let low = 0;
  let high = markers.length;
  while (low < high) {
    const middle = (low + high) >> 1;
    if (markers[middle].at_ms <= atMs) low = middle + 1;
    else high = middle;
  }
  return low - 1;
}

/** A marker's time, or the set's START (0) or END. */
function timeOf(draft, end) {
  if (end === "START") return 0;
  if (end === "END") return draft.end_ms ?? 0;
  return draft.markers.find((m) => m.id === end)?.at_ms ?? 0;
}

function drillIn(draft, id, change) {
  const drill = draft.drills.find((d) => d.id === id);
  if (drill) change(drill);
}

function encode(form) {
  const body = new URLSearchParams();
  for (const [key, value] of Object.entries(form)) {
    for (const one of Array.isArray(value) ? value : [value]) {
      if (one === null || one === undefined || one === false) continue;
      body.append(key, one === true ? "true" : String(one));
    }
  }
  return body;
}
