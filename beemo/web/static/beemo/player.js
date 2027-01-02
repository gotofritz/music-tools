// <beemo-player>: the studio's lanes, axis, markers, selection, playhead and
// overview, as one Lit component. It draws from the set's state (state.js),
// which <beemo-studio> hands it, and writes through it.
//
// Built for speed first (design.md, decision 2). The work is split by how
// often it changes:
//
//   - the waves: one canvas a lane, painted only when the view, the size or
//     the peaks change, at most once a frame however many wheel events come;
//   - the markers and the selection: one canvas over all the lanes, painted
//     when the markers, the view or a drag change;
//   - the playhead and the overview's window: moved with a transform, which
//     the compositor does without layout or paint;
//   - the clock: drawn on a canvas when its text changes, since new text in
//     the page is a layout of the whole page.
//
// Lit renders the controls, which change on a click, never on a frame: the
// position is not reactive state. Colours are read from the tokens once, when
// the component connects. Audio is `transport.js`.
import { LitElement, html, css } from "../vendor/lit/lit-core.min.js";

const BUCKETS = 1000;
const SET_RATE = 22050;
const LONE_RATE = 44100;
const MIN_SPAN = 2;
const STEP = Math.SQRT2;
const LANE = 76; // px
const AXIS = 40; // px
const STEPS = [0.1, 0.25, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300];
//: The token each colour is read from, once, when the player connects.
const INK_TOKENS = {
  wave: "--bm-wave",
  waveMuted: "--bm-wave-muted",
  waveFill: "--bm-wave-fill",
  grid: "--bm-line-faint",
  label: "--bm-text-label",
  span: "--bm-tint-loop",
  spanEdge: "--bm-signal-loop",
  clock: "--bm-text-signal",
  failed: "--bm-text-danger",
  section: "--bm-mark-section",
  phrase: "--bm-mark-phrase",
  bar: "--bm-mark-bar",
  beat: "--bm-mark-beat",
  offbeat: "--bm-mark-offbeat",
  cue: "--bm-mark-cue",
};

function readInk(element) {
  const style = getComputedStyle(element);
  return Object.fromEntries(
    Object.entries(INK_TOKENS).map(([name, token]) => [name, style.getPropertyValue(token).trim()]),
  );
}
//: The marker tools: the tool, its label, its key, its name.
const TOOLS = [
  ["playhead", "", "Escape", "playhead"],
  ["section", "S", "S", "section"],
  ["phrase", "P", "P", "phrase"],
  ["bar", "M", "M", "bar"],
  ["beat", "B", "B", "beat"],
  ["offbeat", "O", "O", "off beat"],
  ["cue", "C", "C", "cue"],
  ["loop", "L", "L", "loop"],
];
const PLAYHEAD_ICON = html`<svg viewBox="0 0 12 16" width="10" height="14" aria-hidden="true" fill="currentColor"><path d="M1 1h10v8l-5 6l-5-6z"/></svg>`;
const SEMITONES = Array.from({ length: 25 }, (_, i) => i - 12);
const BAR_KINDS = new Set(["section", "phrase", "bar"]);
const READOUT_WIDTH = 480; // px
const CODE = { section: "S", phrase: "P", bar: "M", beat: "B", offbeat: "O", cue: "C" };

function clock(seconds) {
  const s = Math.max(0, seconds);
  const minutes = Math.floor(s / 60);
  return minutes + ":" + (s - minutes * 60).toFixed(2).padStart(5, "0");
}


class BeemoPlayer extends LitElement {
  static properties = {
    loaded: { state: true },
    playing: { state: true },
    looping: { state: true },
    status: { state: true },
    names: { state: true },
    speed: { state: true },
    hasSpan: { state: true },
    tool: { state: true },
  };

  static styles = css`
    :host {
      display: block;
      color: var(--bm-text);
      background: var(--bm-ground-void);
      font: var(--bm-size-m) var(--bm-font-data);
      border: 1px solid var(--bm-line);
      user-select: none;
      contain: content;
    }
    .bar { display: flex; flex-wrap: wrap; align-items: center; gap: var(--bm-space-2); padding: 10px 14px; border-bottom: 1px solid var(--bm-line); background: var(--bm-ground-panel); }
    button { font: 600 var(--bm-size-s) var(--bm-font-label); letter-spacing: var(--bm-tracking-label); text-transform: uppercase; height: var(--bm-control); padding: 0 14px; color: var(--bm-text); background: var(--bm-ground-panel); border: 1px solid var(--bm-line-strong); cursor: pointer; }
    button:hover { border-color: var(--bm-text-label); }
    button:disabled { opacity: 0.4; cursor: default; }
    button.play { background: var(--bm-fill-primary); color: var(--bm-on-fill); border-color: var(--bm-fill-primary); min-width: 76px; }
    button[aria-pressed="true"] { border-color: var(--bm-signal-loop); color: var(--bm-text-loop); }
    .readout { display: block; width: ${READOUT_WIDTH}px; height: 28px; margin-left: 12px; }
    .group { display: flex; align-items: center; gap: var(--bm-space-2); padding: 4px 10px; border: 1px solid var(--bm-line-faint); }
    .group .legend { font: 600 var(--bm-size-xs) var(--bm-font-label); letter-spacing: var(--bm-tracking-label); text-transform: uppercase; color: var(--bm-text-label); margin-right: var(--bm-space-1); }
    .group label { display: flex; align-items: center; gap: var(--bm-space-1); color: var(--bm-text-label); font-size: var(--bm-size-s); }
    input[type="range"] { width: 90px; accent-color: var(--bm-signal-select); }
    select { font: inherit; color: var(--bm-text); background: var(--bm-ground-sunken); border: 1px solid var(--bm-line); height: 28px; }
    output { min-width: 3.5em; color: var(--bm-text); }
    button.tool { min-width: 30px; padding: 0 8px; }
    button.tool[aria-pressed="true"] { background: var(--bm-fill-signal); border-color: var(--bm-fill-signal); color: var(--bm-on-fill); }
    input.tap-delay { width: 4em; font: inherit; color: var(--bm-text); background: var(--bm-ground-sunken); border: 1px solid var(--bm-line); height: 26px; }
    .main.placing { cursor: copy; }
    .grow { flex: 1; }
    .status { color: var(--bm-text-label); font-size: var(--bm-size-s); }
    .perf { color: var(--bm-text-label); font-size: var(--bm-size-xs); }
    .overview { position: relative; height: 22px; border-bottom: 1px solid var(--bm-line); cursor: pointer; }
    .overview canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
    .window { position: absolute; top: 1px; bottom: 1px; left: 0; width: 100%; transform-origin: 0 0; outline: 1px solid var(--bm-signal-select); outline-offset: -1px; background: var(--bm-tint-select); will-change: transform; }
    .body { display: flex; }
    .sides { flex: 0 0 180px; border-right: 1px solid var(--bm-line); }
    .sides .view { height: ${AXIS}px; box-sizing: border-box; padding: 6px 12px; border-bottom: 1px solid var(--bm-line); color: var(--bm-text-label); font-size: var(--bm-size-xs); }
    .side { height: ${LANE}px; box-sizing: border-box; padding: 0 12px; display: flex; align-items: center; border-bottom: 1px solid var(--bm-line-faint); overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
    .side.muted { color: var(--bm-text-soft); }
    .main { position: relative; flex: 1; min-width: 0; cursor: crosshair; overflow: hidden; }
    .main.grab { cursor: ew-resize; }
    .axis, .lane { display: block; width: 100%; }
    .axis { height: ${AXIS}px; border-bottom: 1px solid var(--bm-line); }
    .lane { height: ${LANE}px; border-bottom: 1px solid var(--bm-line-faint); }
    .marks { position: absolute; left: 0; top: 0; width: 100%; height: 100%; pointer-events: none; }
    .head { position: absolute; top: 0; bottom: 0; left: 0; width: 2px; margin-left: -1px; background: var(--bm-signal-playhead); pointer-events: none; will-change: transform; }
  `;

  constructor() {
    super();
    this.loaded = false;
    this.playing = false;
    this.looping = false;
    this.status = "Loading…";
    this.names = [];
    // Not reactive: these change on a frame, or are drawn, not rendered.
    this.lanes = [];
    this.marks = [];
    this.duration = 0;
    this.view = { start: 0, span: 0 };
    this.span = null;
    this.drag = null;
    this.from = null;
    this.width = 0;
    this.transport = null;
    this.dirty = { waves: true, marks: true, overview: true };
    this.frame = 0;
    this.perf = new URLSearchParams(location.search).has("perf");
    this.cost = { frames: 0, worst: 0, total: 0 };
    this.detailAsk = 0;
    this.detailTimer = 0;
    this.speed = 1;
    this.semitones = 0;
    this.volume = 1;
    this.wanted = 0;
    this.hasSpan = false;
    this.tool = "playhead";
    this.loopFrom = null; // the first marker clicked with the loop tool
    this.tapDelay = parseInt(localStorage.getItem("tapDelay"), 10) || 0;
    this.beatAt = null; // the marker index the bar and beat were worked out at
    this.barBeat = "";
    this.els = null; // the elements drawn on every frame, kept from the first render
    this.drawn = { centis: null, length: null, where: null, tempo: null, label: null };
  }

  connectedCallback() {
    super.connectedCallback();
    this.isSet = this.dataset.set === "1";
    this.speedUrl = this.getAttribute("speed-url");
    this.targetBpm = parseFloat(this.getAttribute("target-bpm")) || null;
    this.speed = Math.max(0.5, Math.min(1, parseFloat(this.getAttribute("ratio")) || 1));
    this.lanes = Array.from(this.querySelectorAll("beemo-track"), (el) => ({
      name: el.getAttribute("name"),
      audio: el.getAttribute("audio"),
      peaksUrl: el.getAttribute("peaks"),
      gain: parseFloat(el.getAttribute("gain")) || 1,
      muted: el.getAttribute("muted") === "1",
      shift: (parseInt(el.getAttribute("offset-ms"), 10) || 0) / 1000,
      peaks: null,
      own: 0,
      detail: null,
    }));
    this.names = this.lanes.map((lane) => ({ name: lane.name, muted: lane.muted }));
    this.ink = readInk(this);
    this.on = [
      ["marker-seek", (event) => this.seek(event.detail.at)],
      ["loop-play", (event) => this.loopOver(event.detail.start, event.detail.end)],
    ];
    for (const [name, fn] of this.on) document.addEventListener(name, fn);
    this.fetchPeaks();
    this.loadAudio();
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    for (const [name, fn] of this.on) document.removeEventListener(name, fn);
    cancelAnimationFrame(this.frame);
    if (this.resizer) this.resizer.disconnect();
    if (this.transport) this.transport.close();
  }

  // --- data

  /** The set's state, from <beemo-studio>: the markers are drawn from it. */
  set state(state) {
    this._state = state;
    state.addEventListener("markers", () => this.readMarks());
    this.readMarks();
  }

  get state() {
    return this._state;
  }

  readMarks() {
    this.marks = (this._state ? this._state.markers : []).map((marker) => ({
      id: marker.id,
      at: marker.at_ms / 1000,
      kind: marker.kind,
      name: marker.name,
      failed: !!marker.failed,
    }));
    if (this.drag && !this.drag.moving) this.drag = null;
    this.invalidate("marks");
  }

  fetchPeaks() {
    for (const lane of this.lanes) {
      fetch(lane.peaksUrl + "?buckets=" + BUCKETS)
        .then((response) => {
          if (!response.ok) throw new Error(response.status);
          return response.json();
        })
        .then((body) => {
          lane.peaks = flat(body.peaks);
          lane.own = body.duration;
          this.duration = Math.max(this.duration, body.duration + lane.shift);
          this.invalidate("waves", "marks", "overview");
        })
        .catch(() => { this.status = "Could not draw a waveform; the audio still plays."; });
    }
  }

  urlFor(lane) {
    const query = [];
    if (this.speed !== 1) query.push("speed=" + this.speed);
    if (this.semitones) query.push("semitones=" + this.semitones);
    if (this.isSet) query.push("mono=1");
    return lane.audio + (query.length ? "?" + query.join("&") : "");
  }

  // Every track at the current speed and pitch, rendered by the server: the
  // first time a load, after that a swap at the same place in the tune. An
  // answer for a speed since left is dropped.
  loadAudio() {
    const ask = ++this.wanted;
    const at = this.speed;
    this.status = this.transport ? `Rendering ${Math.round(at * 100)}%…` : "Loading…";
    Transport.decode(this.lanes.map((lane) => this.urlFor(lane)), {
      channels: this.isSet ? 1 : 2,
      rate: this.isSet ? SET_RATE : LONE_RATE,
      onprogress: (done, total) => {
        if (ask === this.wanted && !this.transport) this.status = `Loading ${done} of ${total}…`;
      },
    }).then((buffers) => {
      if (ask !== this.wanted) return;
      if (this.transport) {
        this.transport.swap(buffers, at);
      } else {
        const Context = window.AudioContext || window.webkitAudioContext;
        this.transport = new Transport(new Context());
        this.transport.onended = () => { this.playing = false; this.paintHead(); };
        this.transport.load(buffers, at, this.lanes.map((lane) => ({ gain: lane.gain, muted: lane.muted, shift: lane.shift })));
        this.transport.setVolume(this.volume);
        this.duration = Math.max(this.duration, this.transport.duration());
        this.loaded = true;
        this.dispatchEvent(new Event("playable"));
      }
      this.status = "";
      this.paintHead();
    }).catch((failed) => { if (ask === this.wanted) this.status = failed.message; });
  }

  // The slider is the exercise's speed: saved on it, then heard at once.
  setSpeed(value) {
    this.speed = Math.round(parseFloat(value) * 100) / 100;
    this.loadAudio();
    fetch(this.speedUrl, { method: "POST", body: new URLSearchParams({ ratio: String(this.speed) }) })
      .then((answer) => { if (!answer.ok) throw new Error(answer.status); })
      .catch(() => { this.status = "The speed could not be saved."; });
  }

  setPitch(value) {
    this.semitones = parseInt(value, 10) || 0;
    this.loadAudio();
  }

  setVolume(value) {
    this.volume = parseFloat(value);
    if (this.transport) this.transport.setVolume(this.volume);
  }

  saveLoop() {
    if (this.span && this._state) {
      this._state.loopFromSpan(Math.round(this.span.start * 1000), Math.round(this.span.end * 1000));
    }
  }

  // Peaks of just the part in view, when zoomed in, a moment after the view
  // stops moving. An answer for a view since left is dropped.
  sharpen() {
    clearTimeout(this.detailTimer);
    for (const lane of this.lanes) lane.detail = null;
    if (!this.zoomed() || !this.width) return;
    this.detailTimer = setTimeout(() => {
      const ask = ++this.detailAsk;
      const start = this.viewStart();
      const end = start + this.viewSpan();
      const buckets = Math.min(10000, Math.round(this.width * 2));
      for (const lane of this.lanes) {
        const from = Math.max(0, start - lane.shift);
        const to = Math.min(lane.own, end - lane.shift);
        if (!(to > from)) continue;
        fetch(`${lane.peaksUrl}?buckets=${buckets}&start=${from}&end=${to}`)
          .then((response) => (response.ok ? response.json() : null))
          .then((body) => {
            if (!body || ask !== this.detailAsk) return;
            lane.detail = { start: from, end: to, peaks: flat(body.peaks) };
            this.invalidate("waves");
          })
          .catch(() => {});
      }
    }, 150);
  }

  // --- the view

  length() { return this.duration; }
  viewSpan() {
    const total = this.length();
    return this.view.span > 0 ? Math.min(this.view.span, total) : total;
  }
  viewStart() {
    return Math.max(0, Math.min(this.view.start, this.length() - this.viewSpan()));
  }
  zoomed() { return this.length() > 0 && this.viewSpan() < this.length(); }
  xOf(t) { return ((t - this.viewStart()) / this.viewSpan()) * this.width; }
  tOf(x) { return this.viewStart() + (x / this.width) * this.viewSpan(); }
  position() { return this.transport ? this.transport.position() : 0; }

  zoomBy(factor, anchor) {
    const total = this.length();
    if (!total) return;
    const span = this.viewSpan();
    const next = Math.max(MIN_SPAN, Math.min(total, span * factor));
    const at = anchor === undefined ? this.position() : anchor;
    const share = (at - this.viewStart()) / span;
    this.view = { start: at - share * next, span: next >= total ? 0 : next };
    this.view.start = this.viewStart();
    this.moved();
  }

  moveTo(start) {
    this.view = { start, span: this.view.span };
    this.view.start = this.viewStart();
    this.moved();
  }

  moved() {
    this.sharpen();
    this.invalidate("waves", "marks");
  }

  fit() {
    if (this.span) {
      const pad = ((this.span.end - this.span.start) * 30) / Math.max(1, this.width);
      this.view = { start: this.span.start - pad, span: this.span.end - this.span.start + 2 * pad };
      this.view.start = this.viewStart();
    } else {
      this.view = { start: 0, span: 0 };
    }
    this.moved();
  }

  // --- the transport

  toggle() {
    const transport = this.transport;
    if (!transport) return;
    if (transport.playing) {
      transport.pause();
      this.playing = false;
      if (this._state) this._state.sendTaps();
      this.paintHead();
    } else {
      transport.play();
      this.playing = true;
      this.loop();
    }
  }

  seek(t) {
    if (!this.transport) return;
    this.transport.seek(t);
    this.follow(t);
    this.paintHead();
  }

  setSpan(span) {
    this.span = span;
    this.hasSpan = !!span;
    if (this.transport) {
      this.transport.setLoop(span || (this.looping ? { start: 0, end: this.length() } : null));
    }
    this.invalidate("marks");
  }

  toggleLoop() {
    this.looping = !this.looping;
    if (!this.looping) this.span = null;
    this.setSpan(this.span);
  }

  loopOver(start, end) {
    this.looping = true;
    this.setSpan({ start, end });
    this.seek(start);
  }

  // Keep the playhead in view while it plays: a page at a time, not a scroll.
  follow(at) {
    if (!this.zoomed()) return;
    const start = this.viewStart();
    if (at >= start + this.viewSpan() || at < start) this.moveTo(at);
  }

  // --- frames

  // Ask for a paint of some layers: many asks in one frame are one paint.
  invalidate(...layers) {
    for (const layer of layers) this.dirty[layer] = true;
    if (!this.frame) this.frame = requestAnimationFrame(() => this.paint());
  }

  loop() {
    if (!this.frame) this.frame = requestAnimationFrame(() => this.paint());
  }

  paint() {
    this.frame = 0;
    const began = performance.now();
    if (!this.width) this.measure();
    if (this.dirty.waves) this.paintWaves();
    if (this.dirty.marks) this.paintMarks();
    if (this.dirty.overview) this.paintOverview();
    this.dirty = { waves: false, marks: false, overview: false };
    if (this.transport && this.transport.playing) {
      this.follow(this.position());
      if (this._state) this._state.cross(this.position() * 1000);
    }
    this.paintHead();
    if (this.perf) this.measureCost(performance.now() - began);
    if (this.transport && this.transport.playing) this.loop();
  }

  paintHead() {
    const at = this.position();
    const els = this.els;
    if (!els) return;
    if (this.length()) {
      const x = this.xOf(at);
      els.head.style.transform = `translateX(${x < 0 || x > this.width ? -99 : x}px)`;
      els.small.style.transform = `translateX(${(at / this.length()) * this.width}px)`;
      // Moved and scaled, not resized: a width would be a layout every frame.
      const share = this.viewSpan() / this.length();
      els.box.style.transform = `translateX(${(this.viewStart() / this.length()) * this.width}px) scaleX(${share})`;
    }
    this.paintReadout(at);
  }

  // The bar and the beat at the playhead, worked out again only when it has
  // passed a marker: M21.B3 is the third beat of bar 21.
  barBeatAt(at) {
    const marks = this._state ? this._state.markers : [];
    const index = lastAtOrBefore(marks, at * 1000);
    if (index === this.beatAt) return this.barBeat;
    this.beatAt = index;
    let beat = 1;
    let bar = null;
    for (let i = index; i >= 0; i--) {
      const mark = marks[i];
      if (BAR_KINDS.has(mark.kind)) { bar = mark; break; }
      if (mark.kind === "beat") beat++;
    }
    const counted = bar && bar.aliases.find((alias) => /^M\d+$/.test(alias));
    this.barBeat = counted ? `${counted}.B${beat}` : "";
    return this.barBeat;
  }

  tempo() {
    return this.targetBpm ? `${(this.targetBpm * this.speed).toFixed(1)} BPM` : `${Math.round(this.speed * 100)}%`;
  }

  // Drawn, not typed: new text in the page is a layout of the whole page, lists
  // and all, 60 times a second. Each figure is drawn again only when it
  // changes, and the label is set only when the player is still or has passed
  // a beat, for the same reason.
  paintReadout(at) {
    const canvas = this.els && this.els.readout;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const centis = Math.floor(at * 100);
    const where = this.barBeatAt(at);
    const tempo = this.tempo();
    if (centis !== this.drawn.centis || this.drawn.length !== this.length()) {
      this.drawn.centis = centis;
      this.drawn.length = this.length();
      ctx.clearRect(0, 0, 240, 28);
      ctx.font = "20px 'JetBrains Mono', ui-monospace, monospace";
      ctx.fillStyle = this.ink.clock;
      ctx.fillText(`${clock(at)} / ${clock(this.length())}`, 0, 15);
    }
    const moved = where !== this.drawn.where || tempo !== this.drawn.tempo;
    if (moved) {
      this.drawn.where = where;
      this.drawn.tempo = tempo;
      ctx.clearRect(240, 0, READOUT_WIDTH - 240, 28);
      ctx.font = "16px 'JetBrains Mono', ui-monospace, monospace";
      ctx.fillStyle = this.ink.label;
      ctx.fillText(where, 250, 15);
      ctx.fillText(tempo, 350, 15);
    }
    if (moved || !this.playing) {
      const label = [`position ${clock(at)} of ${clock(this.length())}`, where, tempo].filter(Boolean).join(", ");
      if (label !== this.drawn.label) {
        this.drawn.label = label;
        canvas.setAttribute("aria-label", label);
      }
    }
  }

  /** Draw every figure of the readout again, as after a resize. */
  redrawReadout() {
    this.drawn = { centis: null, length: null, where: null, tempo: null, label: this.drawn ? this.drawn.label : null };
    const canvas = this.els && this.els.readout;
    if (canvas) canvas.getContext("2d").textBaseline = "middle";
  }

  measureCost(ms) {
    const cost = this.cost;
    cost.frames++;
    cost.total += ms;
    cost.worst = Math.max(cost.worst, ms);
    if (cost.frames % 30 === 0) {
      const out = this.renderRoot.querySelector(".perf");
      if (out) out.textContent = `frame ${(cost.total / cost.frames).toFixed(2)} ms avg · ${cost.worst.toFixed(2)} ms worst`;
    }
  }

  measure() {
    const main = this.renderRoot.querySelector(".main");
    if (!main) return;
    this.width = main.clientWidth;
    const ratio = window.devicePixelRatio || 1;
    for (const canvas of this.renderRoot.querySelectorAll("canvas")) {
      canvas.width = Math.round(canvas.clientWidth * ratio);
      canvas.height = Math.round(canvas.clientHeight * ratio);
      const ctx = canvas.getContext("2d");
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    }
    this.redrawReadout();
  }

  paintWaves() {
    const total = this.length();
    const canvases = this.renderRoot.querySelectorAll("canvas.lane");
    this.lanes.forEach((lane, i) => {
      const canvas = canvases[i];
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      ctx.clearRect(0, 0, this.width, LANE);
      if (!lane.peaks || !total) return;
      ctx.fillStyle = lane.muted ? this.ink.waveMuted : this.ink.wave;
      const mid = LANE / 2;
      const own = lane.own || total;
      const coarse = lane.peaks;
      const n = coarse.length / 2;
      const detail = lane.detail;
      const dn = detail ? detail.peaks.length / 2 : 0;
      ctx.beginPath();
      for (let x = 0; x < this.width; x++) {
        const t = this.tOf(x) - lane.shift;
        if (t < 0 || t >= own) continue;
        let low;
        let high;
        if (detail && t >= detail.start && t < detail.end) {
          const k = Math.min(dn - 1, Math.floor(((t - detail.start) / (detail.end - detail.start)) * dn)) * 2;
          low = detail.peaks[k];
          high = detail.peaks[k + 1];
        } else {
          const k = Math.min(n - 1, Math.floor((t / own) * n)) * 2;
          low = coarse[k];
          high = coarse[k + 1];
        }
        const top = mid - high * mid;
        ctx.rect(x, top, 1, Math.max(1, mid - low * mid - top));
      }
      ctx.fill();
    });
    this.paintAxis();
  }

  paintAxis() {
    const canvas = this.renderRoot.querySelector("canvas.axis");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, this.width, AXIS);
    const total = this.length();
    if (!total) return;
    const span = this.viewSpan();
    const step = STEPS.find((s) => (s / span) * this.width >= 70) || 600;
    ctx.font = "10px 'JetBrains Mono', monospace";
    ctx.fillStyle = this.ink.label;
    ctx.strokeStyle = this.ink.grid;
    const first = Math.ceil(this.viewStart() / step) * step;
    for (let t = first; t <= this.viewStart() + span; t += step) {
      const x = Math.round(this.xOf(t)) + 0.5;
      ctx.fillRect(x, 0, 1, 6);
      ctx.fillText(step < 1 ? clock(t) : clock(t).replace(/\.00$/, ""), x + 3, 12);
    }
  }

  // The markers, their names on the axis and the selection: one canvas over
  // the axis and every lane.
  paintMarks() {
    const canvas = this.renderRoot.querySelector("canvas.marks");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const height = canvas.clientHeight;
    ctx.clearRect(0, 0, this.width, height);
    if (!this.length()) return;
    if (this.span) {
      const a = this.xOf(this.span.start);
      const b = this.xOf(this.span.end);
      ctx.fillStyle = this.ink.span;
      ctx.fillRect(a, AXIS, b - a, height - AXIS);
      ctx.fillStyle = this.ink.spanEdge;
      ctx.fillRect(Math.round(a), AXIS, 1, height - AXIS);
      ctx.fillRect(Math.round(b), AXIS, 1, height - AXIS);
    }
    ctx.font = "10px 'JetBrains Mono', monospace";
    const start = this.viewStart();
    const end = start + this.viewSpan();
    let room = -Infinity;
    for (const mark of this.marks) {
      const at = this.drag && this.drag.id === mark.id ? this.drag.at : mark.at;
      if (at < start || at > end) continue;
      const x = Math.round(this.xOf(at)) + 0.5;
      const color = mark.failed ? this.ink.failed : this.ink[mark.kind] || this.ink.bar;
      const strong = mark.kind === "section" || mark.kind === "phrase" || mark.kind === "cue";
      ctx.globalAlpha = mark.kind === "beat" || mark.kind === "offbeat" ? 0.5 : 0.85;
      ctx.fillStyle = color;
      if (mark.kind === "offbeat") {
        for (let y = AXIS; y < height; y += 6) ctx.fillRect(x - 0.5, y, 1, 3);
      } else {
        ctx.fillRect(x - 0.5, 22, strong ? 2 : 1, height - 22);
      }
      ctx.globalAlpha = 1;
      if (x > room) {
        ctx.fillText(mark.name || CODE[mark.kind] || "", x + 4, 33);
        room = x + ctx.measureText(mark.name || "").width + 10;
      }
    }
  }

  paintOverview() {
    const canvas = this.renderRoot.querySelector(".overview canvas");
    const lane = this.lanes[0];
    if (!canvas || !lane || !lane.peaks) return;
    const ctx = canvas.getContext("2d");
    const height = canvas.clientHeight;
    ctx.clearRect(0, 0, this.width, height);
    ctx.fillStyle = this.ink.waveFill;
    const n = lane.peaks.length / 2;
    const mid = height / 2;
    ctx.beginPath();
    for (let x = 0; x < this.width; x++) {
      const k = Math.min(n - 1, Math.floor((x / this.width) * n)) * 2;
      const top = mid - lane.peaks[k + 1] * mid;
      ctx.rect(x, top, 1, Math.max(1, mid - lane.peaks[k] * mid - top));
    }
    ctx.fill();
  }

  // --- the pointer and the keys

  pointerAt(event) {
    const rect = this.renderRoot.querySelector(".main").getBoundingClientRect();
    return event.clientX - rect.left;
  }

  near(x) {
    const start = this.viewStart();
    const end = start + this.viewSpan();
    let best = null;
    for (const mark of this.marks) {
      if (mark.at < start || mark.at > end) continue;
      const d = Math.abs(this.xOf(mark.at) - x);
      if (d <= 5 && (!best || d < best.d)) best = { mark, d };
    }
    return best && best.mark;
  }

  down(event) {
    if (event.button !== 0 || !this.length()) return;
    const x = this.pointerAt(event);
    this.from = { x, t: this.tOf(x) };
    if (this.tool !== "playhead") {
      this.place(this.tOf(x));
      this.from = null;
      return;
    }
    const grabbed = this.near(x);
    if (grabbed) this.drag = { id: grabbed.id, at: grabbed.at, moving: true, moved: false };
    const up = (e) => { window.removeEventListener("mousemove", move); window.removeEventListener("mouseup", up); this.up(e); };
    const move = (e) => this.move(e);
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", up);
  }

  move(event) {
    const x = this.pointerAt(event);
    if (this.drag && this.drag.moving) {
      this.drag.at = Math.max(0, Math.min(this.length(), this.tOf(x)));
      this.drag.moved = this.drag.moved || Math.abs(x - this.from.x) >= 4;
      this.invalidate("marks");
    } else if (this.from && Math.abs(x - this.from.x) >= 4) {
      const t = this.tOf(x);
      this.span = { start: Math.min(this.from.t, t), end: Math.max(this.from.t, t) };
      this.invalidate("marks");
    }
  }

  hover(event) {
    if (this.from) return;
    this.renderRoot.querySelector(".main").classList.toggle("grab", !!this.near(this.pointerAt(event)));
  }

  up(event) {
    if (!this.from) return;
    const x = this.pointerAt(event);
    const to = Math.max(0, Math.min(this.length(), this.tOf(x)));
    const still = Math.abs(x - this.from.x) < 4;
    const drag = this.drag;
    this.from = null;
    if (drag && drag.moved) {
      // The state moves it at once; the drag ends when it says so.
      drag.moving = false;
      if (this._state) this._state.editMarker(drag.id, { atMs: Math.round(to * 1000) });
      return;
    }
    this.drag = null;
    if (still) {
      if (this.span && (to < this.span.start || to >= this.span.end)) this.setSpan(null);
      this.seek(to);
    } else if (this.span) {
      this.looping = true;
      this.setSpan(this.span);
      this.seek(this.span.start);
    }
  }

  wheel(event) {
    const total = this.length();
    if (!total) return;
    if (event.ctrlKey || event.metaKey) {
      event.preventDefault();
      this.zoomBy(event.deltaY > 0 ? STEP : 1 / STEP, this.tOf(this.pointerAt(event)));
    } else if (this.zoomed() && (Math.abs(event.deltaX) > Math.abs(event.deltaY) || event.shiftKey)) {
      event.preventDefault();
      const delta = event.deltaX || event.deltaY;
      this.moveTo(this.viewStart() + (delta / this.width) * this.viewSpan());
    }
  }

  overviewDown(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    const go = (e) => {
      const t = ((e.clientX - rect.left) / rect.width) * this.length();
      this.moveTo(t - this.viewSpan() / 2);
    };
    go(event);
    const up = () => { window.removeEventListener("mousemove", go); window.removeEventListener("mouseup", up); };
    window.addEventListener("mousemove", go);
    window.addEventListener("mouseup", up);
  }

  /** The keymap, from <beemo-studio>: the player's keys are bound there. */
  set keymap(keymap) {
    keymap.bind(["Space"], () => this.toggle());
    keymap.bind(["Enter"], () => this.seek(this.span ? this.span.start : 0));
    keymap.bind(["Escape"], () => this.pick("playhead"));
    keymap.bind(["Meta+ArrowRight", "+", "="], () => this.zoomBy(1 / STEP));
    keymap.bind(["Meta+ArrowLeft", "-"], () => this.zoomBy(STEP));
    keymap.bind(["0"], () => this.fit());
    for (const [tool, , key] of TOOLS.slice(1)) keymap.bind([key.toLowerCase()], () => this.keyFor(tool));
  }

  // While playing a marker's key drops it at the playhead, less the tapping
  // delay; stopped, it picks the tool.
  keyFor(tool) {
    if (tool !== "loop" && this.playing && this._state) {
      const at = Math.max(0, Math.round(this.position() * 1000) - this.tapDelay);
      this._state.tap(tool, at);
    } else {
      this.pick(tool);
    }
  }

  pick(tool) {
    this.tool = tool;
    this.loopFrom = null;
  }

  setTapDelay(value) {
    this.tapDelay = Math.max(0, parseInt(value, 10) || 0);
    localStorage.setItem("tapDelay", String(this.tapDelay));
  }

  // A click with a marker tool places that marker; with the loop tool, two
  // clicks on markers make a loop between them.
  place(at) {
    if (!this._state) return;
    if (this.tool === "loop") {
      const mark = this.near(this.xOf(at));
      if (!mark) return;
      if (this.loopFrom === null) {
        this.loopFrom = mark;
        return;
      }
      const [first, second] = [this.loopFrom, mark].sort((a, b) => a.at - b.at);
      this.loopFrom = null;
      if (first.id !== second.id) this._state.makeLoop(first.id, second.id);
      return;
    }
    this._state.addMarkers([{ kind: this.tool, atMs: Math.round(at * 1000) }]);
  }

  // --- Lit

  firstUpdated() {
    const root = this.renderRoot;
    this.els = {
      head: root.querySelector(".main .head"),
      small: root.querySelector(".overview .head"),
      box: root.querySelector(".overview .window"),
      readout: root.querySelector("canvas.readout"),
    };
    this.resizer = new ResizeObserver(() => {
      this.measure();
      this.invalidate("waves", "marks", "overview");
    });
    this.resizer.observe(this.renderRoot.querySelector(".main"));
  }

  updated(changed) {
    if (changed.has("names")) {
      this.measure();
      this.invalidate("waves", "marks", "overview");
    }
  }

  render() {
    const height = AXIS + LANE * this.names.length;
    return html`
      <div class="bar">
        <canvas class="readout" role="timer" aria-label="position"></canvas>
        <span class="grow"></span>
        <span class="status" role="status">${this.status}</span>
        ${this.perf ? html`<span class="perf"></span>` : ""}
      </div>
      <div class="bar">
        <div class="group" role="group" aria-label="transport">
          <span class="legend">transport</span>
          <button class="play" ?disabled=${!this.loaded} @click=${() => this.toggle()}>${this.playing ? "pause" : "play"}</button>
          <button aria-pressed=${String(this.looping)} @click=${() => this.toggleLoop()}>loop</button>
          <button ?disabled=${!this.hasSpan} title="keep the span looping now as a loop" @click=${() => this.saveLoop()}>save as loop</button>
        </div>
        <div class="group" role="group" aria-label="adjust">
          <span class="legend">adjust</span>
          <label>speed
            <input class="speed" type="range" min="0.5" max="1" step="0.01" .value=${String(this.speed)}
                   ?disabled=${!this.speedUrl || !this.targetBpm}
                   @input=${(e) => { this.speed = parseFloat(e.target.value); }}
                   @change=${(e) => this.setSpeed(e.target.value)}>
            <output>${Math.round(this.speed * 100)}%</output>
          </label>
          <label>vol
            <input class="volume" type="range" min="0" max="1" step="0.01" value="1" aria-label="volume"
                   @input=${(e) => this.setVolume(e.target.value)}>
          </label>
          <label title="pitch, in semitones">pitch
            <select class="pitch" @change=${(e) => this.setPitch(e.target.value)}>
              ${SEMITONES.map((st) => html`<option value=${st} ?selected=${st === 0}>${st > 0 ? "+" + st : st}</option>`)}
            </select>
          </label>
        </div>
        <div class="group" role="group" aria-label="marker tools">
          <span class="legend">mark</span>
          ${TOOLS.map(([tool, label, key, name]) => html`
            <button class="tool" aria-pressed=${String(this.tool === tool)} aria-keyshortcuts=${key}
                    aria-label=${name} title="${name} (${key === "Escape" ? "Esc" : key})"
                    @click=${() => this.pick(tool)}>${label || PLAYHEAD_ICON}</button>`)}
          <label title="tapping delay: how late your taps land, taken off each one">delay
            <input class="tap-delay" type="number" min="0" max="500" step="5" .value=${String(this.tapDelay)}
                   @change=${(e) => this.setTapDelay(e.target.value)}> ms
          </label>
        </div>
        <span class="grow"></span>
        <div class="group" role="group" aria-label="zoom">
          <span class="legend">zoom</span>
          <button aria-label="zoom out" @click=${() => this.zoomBy(STEP)}>−</button>
          <button aria-label="zoom in" @click=${() => this.zoomBy(1 / STEP)}>+</button>
          <button @click=${() => this.fit()}>fit</button>
        </div>
      </div>
      <div class="overview" @mousedown=${(e) => this.overviewDown(e)}>
        <canvas aria-label="the whole tune: click or drag to move the view"></canvas>
        <div class="window"></div>
        <div class="head"></div>
      </div>
      <div class="body">
        <div class="sides">
          <div class="view">view</div>
          ${this.names.map((one) => html`<div class="side ${one.muted ? "muted" : ""}" title=${one.name}>${one.name}</div>`)}
        </div>
        <div class="main ${this.tool === "playhead" ? "" : "placing"}" id="studio-lanes" style="height:${height}px"
             @mousedown=${(e) => this.down(e)} @mousemove=${(e) => this.hover(e)} @wheel=${(e) => this.wheel(e)}>
          <canvas class="axis" aria-hidden="true"></canvas>
          ${this.names.map(() => html`<canvas class="lane" aria-hidden="true"></canvas>`)}
          <canvas class="marks" aria-hidden="true"></canvas>
          <div class="head"></div>
        </div>
      </div>
    `;
  }
}

/** The index of the last marker at or before `atMs`; -1 before the first. */
function lastAtOrBefore(marks, atMs) {
  let low = 0;
  let high = marks.length;
  while (low < high) {
    const middle = (low + high) >> 1;
    if (marks[middle].at_ms <= atMs) low = middle + 1;
    else high = middle;
  }
  return low - 1;
}

// [[min, max], ...] as one flat Float32Array: min, max, min, max...
function flat(pairs) {
  const out = new Float32Array(pairs.length * 2);
  pairs.forEach((pair, i) => { out[2 * i] = pair[0]; out[2 * i + 1] = pair[1]; });
  return out;
}

customElements.define("beemo-player", BeemoPlayer);
