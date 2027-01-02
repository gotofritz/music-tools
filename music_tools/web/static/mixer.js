// The player: lanes, a shared playhead and time axis, the transport controls
// and, for a track set, the mixer strip.
//
// One engine for one file and for eight: a lone file is a set of one. All the
// audio is `transport.js`; this is the page around it. No framework and no
// build step. The markup is server-rendered with a working <audio controls>
// per track inside, which is the whole thing with the JavaScript off — stacked
// and unsynchronised, and honest about it. This takes over when it runs.
//
// Speed and pitch are server renders (`/media/{id}/audio?speed=&semitones=`):
// moving either fetches every track again and swaps the buffers in at the same
// place in the tune. The slider is the exercise's speed, written back through
// POST data-speed-url. Gain, mute and shift are the track's own columns,
// written through PATCH /media/{id}; solo is a view and is not stored.
//
// Zoom is a view over the tune ({ start, span } in seconds) that every lane,
// the axis, the markers and the pointer share; zoomed in, each lane asks for
// peaks of just the part in view. It is the page's own, never saved.
(function () {
  "use strict";

  var BUCKETS = 1000;

  // A set is played in mono at half the CD rate: decoded PCM is the budget,
  // and eight four-minute stems at 44.1 kHz stereo is around 680 MB. A lone
  // file keeps its stereo and its rate.
  var SET_RATE = 22050;
  var LONE_RATE = 44100;

  // Seconds between labels on the time axis: the first that leaves room.
  var STEPS = [0.1, 0.25, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300];

  // Zoom: the narrowest view in seconds, and one step of the buttons, the
  // keys and a wheel notch.
  var MIN_SPAN = 2;
  var STEP = Math.SQRT2;

  var players = [];

  // A write is an undo step: tell the undo buttons, as an HTMX write would.
  function changed() { document.body.dispatchEvent(new Event("undo-changed")); }

  function clock(seconds) {
    var whole = Math.max(0, Math.floor(seconds));
    var rest = whole % 60;
    return Math.floor(whole / 60) + ":" + (rest < 10 ? "0" : "") + rest;
  }

  // A tick label under a second apart: 1:05.5, or 1:05.25.
  function fine(seconds, step) {
    var whole = Math.floor(seconds + 1e-6);
    var part = Math.round((seconds - whole) * 100);
    var text = clock(whole);
    if (!part) return text;
    var digits = step < 0.5 && part % 10 ? ("0" + part).slice(-2) : String(Math.round(part / 10));
    return text + "." + digits;
  }

  function init(root) {
    if (root.dataset.ready) return;
    root.dataset.ready = "1";

    var isSet = root.dataset.set === "1";
    var lanes = Array.prototype.slice.call(root.querySelectorAll(".track"));
    var axis = root.querySelector("canvas.axis");
    var playButton = root.querySelector("button.play");
    var time = root.querySelector("output.clock");
    var loop = root.querySelector(".loop input");
    var slider = root.querySelector(".speed input");
    var readout = root.querySelector(".speed output");
    var pitch = root.querySelector(".pitch select");
    var volume = root.querySelector(".volume input");
    var overview = root.querySelector("canvas.overview");
    var speedUrl = root.dataset.speedUrl;

    var problem = document.createElement("p");
    problem.className = "problem";
    problem.hidden = true;
    root.appendChild(problem);
    var status = document.createElement("p");
    status.className = "muted status";
    status.setAttribute("aria-live", "polite");
    root.appendChild(status);

    var transport = null;
    var known = 0; // the tune's length from the peaks, until the audio is in
    var span = null; // a dragged loop span, in tune seconds
    var frame = 0;
    var wanted = 0; // the latest load asked for; an older one that lands late is dropped
    var marks = []; // the set's markers, read from the list: { id, at (s), kind, name }
    var drag = null; // a marker being dragged: { id, at }
    var saveLoop = root.querySelector(".save-loop");
    var loopFrom = null; // the loop tool's first end, until its second click
    // The part of the tune in view, in tune seconds. A span of 0 is the whole
    // tune. Page state only: not saved, not an undo step.
    var view = { start: 0, span: 0 };
    // Undo and redo reload the page. The view and the playhead come back after
    // it, from this tab's session, so an undo changes nothing cosmetic.
    var KEPT = "studio-view:" + location.pathname;
    var kept = null;
    try {
      kept = JSON.parse(sessionStorage.getItem(KEPT) || "null");
      sessionStorage.removeItem(KEPT);
    } catch (ignored) { kept = null; }
    var keptAt = kept ? kept.at : 0;
    window.addEventListener("pagehide", function () {
      try {
        sessionStorage.setItem(KEPT, JSON.stringify({ start: view.start, span: view.span, at: position() }));
      } catch (ignored) { /* private mode: the view starts afresh */ }
    });
    function restoreView() {
      if (!kept || !(length() > 0)) return;
      view.span = kept.span;
      view.start = kept.start;
      view.start = viewStart();
      kept = null;
      following = false;
      moved();
    }
    var following = true; // turn the page as the playhead runs off the right
    var fineTimer = 0;
    var fineAsk = 0;
    // The range input clamps what it is given, so a row at 40% starts the
    // slider (and the render asked for) at its floor of 50%.
    slider.value = slider.disabled ? 1 : parseFloat(root.dataset.ratio) || 1;
    var speed = Math.round(parseFloat(slider.value) * 100) / 100;

    var player = { root: root, tool: "playhead", close: function () { if (transport) transport.close(); } };
    players.push(player);

    // Web Audio plays from here on: the fallback players go, before they
    // fetch anything more than their metadata.
    lanes.forEach(function (lane) {
      var audio = lane.querySelector("audio");
      if (audio) {
        audio.removeAttribute("src");
        audio.load();
        audio.remove();
      }
      lane.peaks = [];
      lane.strip = {
        mute: lane.querySelector(".mute input"),
        solo: lane.querySelector(".solo input"),
        gain: lane.querySelector(".gain input"),
        shift: lane.querySelector(".shift input")
      };
    });

    function say(message) {
      problem.textContent = message || "";
      problem.hidden = !message;
    }

    function length() {
      return transport ? transport.duration() : known;
    }

    // The span to loop over, or null. `from` and `to` name the markers its
    // ends are on (an id, START or END), when they are: then it can be saved.
    function setSpan(next) {
      span = next;
      if (saveLoop) saveLoop.disabled = !span;
    }

    // Where a loop may end: every saved marker, and the set's START and END.
    function ends() {
      return [{ ref: "START", at: 0 }].concat(
        marks.filter(function (mark) { return mark.id; })
          .map(function (mark) { return { ref: mark.id, at: mark.at }; }),
        [{ ref: "END", at: length() }]
      );
    }

    function nearest(t) {
      return ends().reduce(function (best, one) {
        return !best || Math.abs(one.at - t) < Math.abs(best.at - t) ? one : best;
      }, null);
    }

    // A loop between two ends, answered with the loops list.
    function makeLoop(a, b) {
      var first = a.at <= b.at ? a : b;
      var second = first === a ? b : a;
      say("");
      return window.studioMarkers.attempt(
        "POST", saveLoop.dataset.loopsUrl, { start: String(first.ref), end: String(second.ref) }, 1
      ).then(function (html) {
        htmx.swap("#loops-list", html, { swapStyle: "outerHTML" });
        document.body.dispatchEvent(new Event("undo-changed"));
      }).catch(function (failed) { say(failed.message); });
    }

    function position() {
      return transport ? transport.position() : 0;
    }

    // The view, clamped to the tune: every drawing and every pointer goes
    // through `xOf` and `tOf`.
    function viewSpan() {
      var total = length();
      return view.span > 0 && view.span < total ? view.span : total;
    }
    function viewStart() {
      return Math.max(0, Math.min(length() - viewSpan(), view.start));
    }
    function zoomed() { return length() > 0 && viewSpan() < length(); }
    function xOf(t, width) { return ((t - viewStart()) / viewSpan()) * width; }
    function tOf(fraction) { return viewStart() + fraction * viewSpan(); }

    // Zoom by `factor` (under 1 is in), keeping the time `anchor` where it is.
    function zoomBy(factor, anchor) {
      var total = length();
      if (!(total > 0)) return;
      var before = viewSpan();
      if (anchor === undefined) {
        var at = position();
        anchor = at >= viewStart() && at <= viewStart() + before ? at : viewStart() + before / 2;
      }
      var fraction = (anchor - viewStart()) / before;
      var next = Math.max(Math.min(MIN_SPAN, total), Math.min(total, before * factor));
      view.span = next >= total ? 0 : next;
      view.start = anchor - fraction * next;
      view.start = viewStart();
      moved();
    }
    function moveTo(start) {
      view.start = start;
      view.start = viewStart();
      following = false;
      moved();
    }
    function moved() {
      draw();
      clearTimeout(fineTimer);
      if (!zoomed()) {
        fineAsk++;
        lanes.forEach(function (lane) { lane.detail = null; });
        return;
      }
      fineTimer = setTimeout(sharpen, 200);
    }

    // Peaks of just the part in view, at about two slices a pixel, drawn over
    // the coarse ones once they come. An answer for a view since left is dropped.
    function sharpen() {
      var ask = ++fineAsk;
      var start = viewStart();
      var span = viewSpan();
      lanes.forEach(function (lane) {
        var shift = shiftOf(lane);
        var own = lane.duration || 0;
        var from = Math.max(0, start - shift);
        var to = Math.min(own, start + span - shift);
        if (!(to - from > 0.01)) { lane.detail = null; return; }
        var width = lane.querySelector("canvas.wave").clientWidth || 1000;
        var buckets = Math.max(1, Math.min(10000, Math.round((2 * width * (to - from)) / span)));
        fetch(lane.dataset.peaksUrl + "?buckets=" + buckets + "&start=" + from.toFixed(3) + "&end=" + to.toFixed(3))
          .then(function (response) {
            if (!response.ok) throw new Error(response.status);
            return response.json();
          })
          .then(function (body) {
            if (ask !== fineAsk) return;
            lane.detail = { start: from, end: to, peaks: body.peaks };
            draw();
          })
          .catch(function () { /* the coarse peaks stay */ });
      });
    }

    function mixOf(lane) {
      return {
        gain: parseFloat(lane.dataset.gain),
        muted: lane.dataset.muted === "1",
        shift: shiftOf(lane)
      };
    }

    // The lane's shift in seconds; the page and the database say ms.
    function shiftOf(lane) {
      return (parseInt(lane.dataset.offsetMs, 10) || 0) / 1000;
    }

    function urlFor(lane) {
      var query = [];
      if (speed !== 1) query.push("speed=" + speed);
      var semitones = parseInt(pitch.value, 10);
      if (semitones) query.push("semitones=" + semitones);
      if (isSet) query.push("mono=1");
      return lane.dataset.audioUrl + (query.length ? "?" + query.join("&") : "");
    }

    // Fetch and decode every track at the current speed and pitch, then hand
    // them to the transport: the first time as a load, after that as a swap
    // at the same place in the tune.
    function load() {
      var ask = ++wanted;
      var at = speed;
      status.textContent = transport ? "Rendering " + Math.round(at * 100) + "%…"
        : "Loading" + (isSet ? " 0 of " + lanes.length : "") + "…";
      Transport.decode(lanes.map(urlFor), {
        channels: isSet ? 1 : 2,
        rate: isSet ? SET_RATE : LONE_RATE,
        onprogress: function (done, total) {
          if (ask === wanted && !transport && isSet) {
            status.textContent = "Loading " + done + " of " + total + "…";
          }
        }
      }).then(function (buffers) {
        if (ask !== wanted) return;
        if (!transport) {
          var Context = window.AudioContext || window.webkitAudioContext;
          transport = new Transport(new Context());
          transport.onended = finished;
          transport.load(buffers, at, lanes.map(mixOf));
          if (keptAt > 0) transport.seek(keptAt);
          keptAt = 0;
          transport.setVolume(parseFloat(volume.value));
          if (loop.checked) transport.setLoop(span || { start: 0, end: transport.duration() });
        } else {
          transport.swap(buffers, at);
        }
        playButton.disabled = false;
        status.textContent = "";
        say("");
        draw();
      }).catch(function (failed) {
        if (ask !== wanted) return;
        status.textContent = "";
        say(failed.message);
      });
    }

    function finished(drift) {
      playButton.textContent = "play";
      cancelAnimationFrame(frame);
      draw();
      // The drift check, for the checklist in the plan: how far apart the
      // tracks came to the end, measured on the transport's own clock.
      if (isSet) {
        status.textContent = "Played to the end: the tracks agreed within "
          + Math.round(drift.spread * 1000) + " ms.";
      }
      root.dataset.drift = drift.spread.toFixed(4);
    }

    function draw() {
      var total = length();
      var at = position();
      lanes.forEach(function (lane) {
        drawLane(lane.querySelector("canvas.wave"), lane.peaks, at, total, lane);
      });
      if (axis) drawAxis(total, at);
      if (overview) drawOverview(total, at);
      if (time) time.textContent = clock(at) + " / " + clock(Math.round(total));
    }

    // A shifted lane's wave is drawn where it plays: moved right by its shift
    // across the shared time axis, blank where the file has not started or
    // has already ended.
    function drawLane(canvas, peaks, at, total, lane) {
      var ratio = window.devicePixelRatio || 1;
      var width = canvas.clientWidth;
      var height = canvas.clientHeight || 80;
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      var ctx = canvas.getContext("2d");
      ctx.scale(ratio, ratio);
      var style = getComputedStyle(canvas);
      var mid = height / 2;

      if (span && total > 0) {
        ctx.fillStyle = style.getPropertyValue("--loop") || "rgba(0, 0, 0, 0.08)";
        var left = xOf(span.start, width);
        ctx.fillRect(left, 0, xOf(span.end, width) - left, height);
      }

      ctx.fillStyle = style.getPropertyValue("--wave") || style.color;
      var shift = shiftOf(lane);
      var own = lane.duration || total; // this file's length, from its peaks
      var detail = lane.detail;
      for (var x = 0; x < width; x++) {
        var t = tOf(x / width) - shift; // tune time, in this file's seconds
        if (t < 0 || !(own > 0) || t >= own) continue;
        var peak;
        if (detail && t >= detail.start && t < detail.end) {
          var n = detail.peaks.length;
          peak = detail.peaks[Math.min(n - 1, Math.floor(((t - detail.start) / (detail.end - detail.start)) * n))];
        } else {
          peak = peaks[Math.min(peaks.length - 1, Math.floor((t / own) * peaks.length))];
        }
        if (!peak) continue;
        var top = mid - peak[1] * mid;
        var bottom = mid - peak[0] * mid;
        ctx.fillRect(x, top, 1, Math.max(1, bottom - top));
      }

      if (total > 0) drawMarks(ctx, width, height, total, style);

      if (total > 0) {
        ctx.fillStyle = style.getPropertyValue("--playhead") || "#d33";
        ctx.fillRect(Math.round(xOf(at, width)), 0, 2, height);
      }
    }

    function drawAxis(total, at) {
      var ratio = window.devicePixelRatio || 1;
      var width = axis.clientWidth;
      var height = axis.clientHeight || 18;
      axis.width = Math.round(width * ratio);
      axis.height = Math.round(height * ratio);
      var ctx = axis.getContext("2d");
      ctx.scale(ratio, ratio);
      if (!(total > 0) || !width) return;
      var style = getComputedStyle(axis);
      var shown = viewSpan();
      var step = STEPS[STEPS.length - 1];
      for (var i = 0; i < STEPS.length; i++) {
        if ((STEPS[i] / shown) * width >= 56) { step = STEPS[i]; break; }
      }
      ctx.fillStyle = style.color;
      ctx.font = "11px sans-serif";
      ctx.textBaseline = "top";
      var first = Math.ceil(viewStart() / step - 1e-6);
      for (var k = first; k * step <= viewStart() + shown + 1e-6; k++) {
        var s = k * step;
        var x = Math.round(xOf(s, width));
        ctx.fillRect(x, 0, 1, 4);
        var label = step < 1 ? fine(s, step) : clock(s);
        if (x + 2 + ctx.measureText(label).width <= width) ctx.fillText(label, x + 2, 4);
      }
      // The markers' names on a second row, each where its line is, skipped
      // where it would run into the one before.
      var right = -Infinity;
      ctx.fillStyle = style.getPropertyValue("--marker") || style.color;
      where().forEach(function (mark) {
        var x = Math.round(xOf(mark.at, width));
        if (x < 0 || x > width) return;
        ctx.fillRect(x, 16, 1, height - 16);
        var w = ctx.measureText(mark.name).width;
        if (x + 2 > right && x + 2 + w <= width) {
          ctx.fillText(mark.name, x + 2, 17);
          right = x + 2 + w + 4;
        }
      });
      var head = Math.round(xOf(at, width)) + 1;
      if (head >= -6 && head <= width + 6) drawHead(ctx, head, height, style);
    }

    // The whole tune, small: the first lane's coarse peaks, the part in view
    // as a box, and the playhead.
    function drawOverview(total, at) {
      var ratio = window.devicePixelRatio || 1;
      var width = overview.clientWidth;
      var height = overview.clientHeight || 16;
      overview.width = Math.round(width * ratio);
      overview.height = Math.round(height * ratio);
      var ctx = overview.getContext("2d");
      ctx.scale(ratio, ratio);
      if (!(total > 0) || !width) return;
      var style = getComputedStyle(overview);
      var lane = lanes[0];
      var peaks = lane.peaks;
      var own = lane.duration || total;
      var shift = shiftOf(lane);
      var mid = height / 2;
      ctx.fillStyle = style.getPropertyValue("--wave") || style.color;
      ctx.globalAlpha = 0.5;
      for (var x = 0; x < width && peaks.length; x++) {
        var t = (x / width) * total - shift;
        if (t < 0 || t >= own) continue;
        var peak = peaks[Math.min(peaks.length - 1, Math.floor((t / own) * peaks.length))];
        var top = mid - peak[1] * mid;
        ctx.fillRect(x, top, 1, Math.max(1, mid - peak[0] * mid - top));
      }
      ctx.globalAlpha = 1;
      var left = (viewStart() / total) * width;
      var right = ((viewStart() + viewSpan()) / total) * width;
      ctx.strokeStyle = style.getPropertyValue("--playhead") || "#d33";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(left + 0.75, 0.75, Math.max(2, right - left - 1.5), height - 1.5);
      ctx.fillStyle = ctx.strokeStyle;
      ctx.fillRect(Math.round((at / total) * width), 0, 1, height);
    }

    // The playhead's head on the axis: a pin pointing down at its line.
    function drawHead(ctx, x, height, style) {
      ctx.fillStyle = style.getPropertyValue("--playhead") || "#d33";
      ctx.beginPath();
      ctx.moveTo(x - 6, 0);
      ctx.lineTo(x + 6, 0);
      ctx.lineTo(x + 6, 10);
      ctx.lineTo(x, 16);
      ctx.lineTo(x - 6, 10);
      ctx.closePath();
      ctx.fill();
      ctx.fillRect(x - 1, 16, 2, height - 16);
      ctx.fillStyle = "rgba(0, 0, 0, 0.25)";
      ctx.fillRect(x - 1, 3, 2, 6);
    }

    // The markers as drawn: the dragged one where the mouse has it.
    function where() {
      return marks.map(function (mark) {
        return drag && drag.id === mark.id ? { id: mark.id, at: drag.at, kind: mark.kind, name: mark.name } : mark;
      });
    }

    // A cue is off the meter: a thin line in its own colour, with a tick at
    // the top and the bottom, so it never reads as an off beat.
    var WEIGHT = { section: 3, phrase: 2, bar: 1, beat: 1, offbeat: 1 };
    function drawMarks(ctx, width, height, total, style) {
      var colour = style.getPropertyValue("--marker") || "#a63";
      var cue = style.getPropertyValue("--cue") || "#2e8b57";
      where().forEach(function (mark) {
        var x = Math.round(xOf(mark.at, width));
        if (x < -3 || x > width + 3) return;
        ctx.fillStyle = mark.kind === "cue" ? cue : colour;
        ctx.globalAlpha = mark.kind === "beat" ? 0.45 : mark.kind === "offbeat" ? 0.3 : 0.9;
        if (mark.kind === "cue") {
          ctx.fillRect(x, 0, 1, height);
          ctx.fillRect(x - 2, 0, 5, 4);
          ctx.fillRect(x - 2, height - 4, 5, 4);
        } else if (mark.kind === "offbeat") {
          for (var y = 0; y < height; y += 6) ctx.fillRect(x, y, 1, 3);
        } else {
          ctx.fillRect(x, 0, WEIGHT[mark.kind] || 1, height);
        }
        ctx.globalAlpha = 1;
      });
    }

    function readMarks() {
      var box = document.getElementById("markers-list");
      marks = box ? Array.prototype.map.call(box.querySelectorAll(".marker-row"), function (row) {
        return {
          id: row.dataset.id,
          at: parseInt(row.dataset.atMs, 10) / 1000,
          kind: row.dataset.kind,
          name: row.dataset.name
        };
      }) : [];
    }
    readMarks();

    function tick() {
      if (following && zoomed()) {
        var at = position();
        var start = viewStart();
        if (at >= start + viewSpan() || at < start) {
          view.start = at;
          view.start = viewStart();
          moved();
        }
      }
      draw();
      if (transport && transport.playing) frame = requestAnimationFrame(tick);
    }

    // Peaks are per track and drawn as they arrive; the audio is decoded
    // separately, so a waveform never waits on eight decodes.
    lanes.forEach(function (lane) {
      fetch(lane.dataset.peaksUrl + "?buckets=" + BUCKETS)
        .then(function (response) {
          if (!response.ok) throw new Error(response.status);
          return response.json();
        })
        .then(function (body) {
          lane.peaks = body.peaks;
          lane.duration = body.duration;
          known = Math.max(known, body.duration + shiftOf(lane));
          restoreView();
          draw();
        })
        .catch(function () {
          say("Could not draw a waveform; the audio still plays.");
        });
    });

    // With the playhead: click to seek, drag to choose a span to loop, drag a
    // marker's line to move it. With a marker tool: click to place one.
    lanes.forEach(function (lane) {
      var canvas = lane.querySelector("canvas.wave");
      var from = null;
      function at(event) {
        var box = canvas.getBoundingClientRect();
        return tOf(Math.max(0, Math.min(1, (event.clientX - box.left) / box.width)));
      }
      function near(event) {
        var box = canvas.getBoundingClientRect();
        if (!(length() > 0)) return null;
        return marks.find(function (mark) {
          return mark.id && Math.abs(box.left + xOf(mark.at, box.width) - event.clientX) <= 4;
        }) || null;
      }
      function endNear(event) {
        var box = canvas.getBoundingClientRect();
        var one = nearest(at(event));
        return one && Math.abs(box.left + xOf(one.at, box.width) - event.clientX) <= 6 ? one : null;
      }
      canvas.addEventListener("mousedown", function (event) {
        from = { x: event.clientX, t: at(event), snap: event.altKey };
        var grabbed = player.tool === "playhead" ? near(event) : null;
        if (grabbed) drag = { id: grabbed.id, at: grabbed.at, moved: false };
      });
      canvas.addEventListener("mousemove", function (event) {
        canvas.classList.toggle("grab", player.tool === "playhead" && !!near(event));
        if (!drag) return;
        drag.at = at(event);
        drag.moved = drag.moved || Math.abs(event.clientX - from.x) >= 4;
        draw();
      });
      canvas.addEventListener("mouseleave", function () {
        if (drag) { drag = null; from = null; draw(); }
      });
      canvas.addEventListener("mouseup", function (event) {
        if (!from) return;
        var to = at(event);
        var still = Math.abs(event.clientX - from.x) < 4;
        if (drag && drag.moved) {
          var id = drag.id;
          window.studioMarkers.send("PATCH", "/markers/" + id, { at_ms: String(Math.round(to * 1000)) })
            .then(function () { drag = null; draw(); });
          from = null;
          return;
        }
        drag = null;
        if (player.tool === "loop") {
          if (still) {
            var end = endNear(event);
            if (!end) {
              say("No marker there: click near a marker, START or END to end a loop.");
            } else if (!loopFrom) {
              loopFrom = end;
              say("");
              status.textContent = "Now click the loop's other end.";
            } else {
              status.textContent = "";
              makeLoop(loopFrom, end);
              loopFrom = null;
            }
          }
        } else if (player.tool !== "playhead") {
          if (still) place(player.tool, to);
        } else if (transport && still) {
          if (span && (to < span.start || to >= span.end)) {
            setSpan(null);
            transport.setLoop(loop.checked ? { start: 0, end: length() } : null);
          }
          transport.seek(to);
        } else if (transport) {
          var next = { start: Math.min(from.t, to), end: Math.max(from.t, to), from: null, to: null };
          if (from.snap) { // Option-drag: each end on the marker nearest it
            var a = nearest(from.t);
            var b = nearest(to);
            var lo = a.at <= b.at ? a : b;
            var hi = lo === a ? b : a;
            next = lo.ref === hi.ref ? null : { start: lo.at, end: hi.at, from: lo, to: hi };
          }
          if (next) {
            setSpan(next);
            loop.checked = true;
            transport.setLoop(span);
            transport.seek(span.start);
          }
        }
        from = null;
        draw();
      });
    });

    // Zoom: the buttons, Cmd/Ctrl + wheel or a pinch (which the browser sends
    // as a wheel with ctrlKey) around the pointer; the wheel or a sideways
    // swipe pans when zoomed in, and scrolls the page when not.
    function button(name, act) {
      var found = root.querySelector(".zoom-" + name);
      if (found) found.addEventListener("click", function () { act(); found.blur(); });
    }
    button("in", function () { zoomBy(1 / STEP); });
    button("out", function () { zoomBy(STEP); });
    // Fit: the selection, 30 px clear of each edge, if there is one and it
    // is not what is in view already; else the whole tune.
    var PAD = 30;
    function fit() {
      var wave = lanes[0] && lanes[0].querySelector("canvas.wave");
      var width = wave ? wave.clientWidth : 0;
      var wanted = span && width > 2 * PAD
        ? Math.max(MIN_SPAN, (span.end - span.start) * width / (width - 2 * PAD)) : 0;
      var start = (span ? (span.start + span.end) / 2 : 0) - wanted / 2;
      var clamped = Math.max(0, Math.min(length() - wanted, start));
      var there = Math.abs(viewSpan() - wanted) < 1e-3 && Math.abs(viewStart() - clamped) < 1e-3;
      if (wanted && wanted < length() && !there) {
        view.span = wanted;
        view.start = start;
      } else {
        view.span = 0;
        view.start = 0;
      }
      moved();
    }
    button("fit", fit);
    var tracks = root.querySelector(".tracks");
    tracks.addEventListener("wheel", function (event) {
      var wave = lanes[0] && lanes[0].querySelector("canvas.wave");
      if (!wave || !(length() > 0)) return;
      var box = wave.getBoundingClientRect();
      var lines = event.deltaMode === 1 ? 33 : 1; // Firefox counts lines
      if (event.ctrlKey || event.metaKey) {
        event.preventDefault();
        var fraction = Math.max(0, Math.min(1, (event.clientX - box.left) / box.width));
        zoomBy(Math.pow(STEP, (event.deltaY * lines) / 100), tOf(fraction));
      } else if (zoomed()) {
        var delta = (Math.abs(event.deltaX) > Math.abs(event.deltaY) ? event.deltaX : event.deltaY) * lines;
        event.preventDefault();
        moveTo(viewStart() + (delta / box.width) * viewSpan());
      }
    }, { passive: false });
    if (overview) {
      var grip = null; // where in the box the overview was grabbed, in seconds
      overview.addEventListener("mousedown", function (event) {
        var total = length();
        if (!(total > 0)) return;
        var box = overview.getBoundingClientRect();
        var t = ((event.clientX - box.left) / box.width) * total;
        var start = viewStart();
        grip = t >= start && t <= start + viewSpan() ? t - start : viewSpan() / 2;
        moveTo(t - grip);
        event.preventDefault();
      });
      window.addEventListener("mousemove", function (event) {
        if (grip === null) return;
        var box = overview.getBoundingClientRect();
        moveTo(((event.clientX - box.left) / box.width) * length() - grip);
      });
      window.addEventListener("mouseup", function () { grip = null; });
    }

    function place(kind, seconds) {
      window.studioMarkers.add([{ kind: kind, at_ms: Math.round(seconds * 1000) }]);
    }

    // Taps while playing: queued, less the tapping delay, and sent a second
    // after the first of them, on pause, or as the page goes.
    var taps = [];
    var tapTimer = 0;
    var delayBox = document.querySelector(".marker-tools input[name=tap_delay]");
    if (delayBox) {
      delayBox.value = localStorage.getItem("tapDelay") || delayBox.value;
      delayBox.addEventListener("change", function () {
        localStorage.setItem("tapDelay", delayBox.value);
      });
    }
    function flush() {
      clearTimeout(tapTimer);
      tapTimer = 0;
      if (!taps.length) return;
      var batch = taps;
      taps = [];
      window.studioMarkers.save(
        batch.map(function (tap) { return { kind: tap.kind, at_ms: tap.at_ms }; }),
        batch.map(function (tap) { return tap.row; })
      );
    }
    window.addEventListener("pagehide", flush);
    player.tap = function (kind) {
      if (!transport || !transport.playing) return false;
      var delay = (delayBox && parseInt(delayBox.value, 10)) || 0;
      var at = Math.max(0, Math.round(position() * 1000) - delay);
      var tap = { kind: kind, at_ms: at };
      tap.row = window.studioMarkers.pending(tap); // listed and drawn now, saved with the batch
      taps.push(tap);
      if (!tapTimer) tapTimer = setTimeout(flush, 1000);
      return true;
    };
    player.refresh = function () { readMarks(); draw(); };
    // A loop from the loops list: loop over it, from its start.
    player.loopOver = function (start, end) {
      if (!transport) return;
      setSpan({ start: start, end: end, from: null, to: null, saved: true });
      loop.checked = true;
      transport.setLoop(span);
      player.seekTo(start);
    };
    if (saveLoop) {
      saveLoop.addEventListener("click", function () {
        saveLoop.blur();
        if (!span) return;
        if (span.saved) { say("That is a loop already."); return; }
        // Any span: an end on no marker gets an off beat made there.
        say("");
        window.studioMarkers.attempt("POST", saveLoop.dataset.spanUrl, {
          start_ms: String(Math.round(span.start * 1000)),
          end_ms: String(Math.round(span.end * 1000))
        }, 1).then(function (html) {
          htmx.swap("#loops-list", html, { swapStyle: "outerHTML" });
          span.saved = true;
          document.body.dispatchEvent(new Event("undo-changed"));
        }).catch(function (failed) { say(failed.message); });
      });
    }

    playButton.disabled = true;
    playButton.addEventListener("click", function () {
      if (!transport) return;
      if (transport.playing) {
        transport.pause();
        flush();
        playButton.textContent = "play";
        cancelAnimationFrame(frame);
        draw();
      } else {
        transport.play();
        following = true;
        playButton.textContent = "pause";
        status.textContent = "";
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(tick);
      }
    });

    loop.addEventListener("change", function () {
      if (!transport) return;
      transport.setLoop(loop.checked ? span || { start: 0, end: length() } : null);
      draw();
    });

    volume.addEventListener("input", function () {
      if (transport) transport.setVolume(parseFloat(volume.value));
    });

    slider.addEventListener("input", function () {
      readout.textContent = Math.round(parseFloat(slider.value) * 100) + "%";
    });
    slider.addEventListener("change", function () {
      speed = Math.round(parseFloat(slider.value) * 100) / 100;
      load();
      var body = new URLSearchParams({ ratio: slider.value });
      fetch(speedUrl, { method: "POST", body: body })
        .then(function (response) {
          if (!response.ok) throw new Error(response.status);
          return response.json();
        })
        .then(function (answer) { readout.textContent = answer.text; changed(); })
        .catch(function () { say("The speed could not be saved."); });
    });

    pitch.addEventListener("change", load);

    // The strip. Moves are heard at once; gain and mute are saved when a
    // control is let go of, solo never.
    lanes.forEach(function (lane, i) {
      var strip = lane.strip;
      if (!strip.gain) return;
      strip.gain.addEventListener("input", function () {
        if (transport) transport.setGain(i, parseFloat(strip.gain.value));
      });
      strip.mute.addEventListener("change", function () {
        if (transport) transport.setMuted(i, strip.mute.checked);
        save(lane);
      });
      strip.solo.addEventListener("change", function () {
        if (transport) transport.setSolo(i, strip.solo.checked);
      });
      strip.gain.addEventListener("change", function () { save(lane); });
      // Heard and drawn as it is typed or nudged; saved when it is let go of.
      strip.shift.addEventListener("input", function () {
        var ms = parseInt(strip.shift.value, 10);
        if (isNaN(ms)) return;
        lane.dataset.offsetMs = ms;
        if (transport) transport.setShift(i, ms / 1000);
        draw();
      });
      strip.shift.addEventListener("keydown", function (event) {
        // Shift-arrow nudges by 10: the ms that are audible as a flam.
        if (!event.shiftKey || (event.key !== "ArrowUp" && event.key !== "ArrowDown")) return;
        event.preventDefault();
        var ms = (parseInt(strip.shift.value, 10) || 0) + (event.key === "ArrowUp" ? 10 : -10);
        strip.shift.value = Math.max(strip.shift.min, Math.min(strip.shift.max, ms));
        strip.shift.dispatchEvent(new Event("input"));
        strip.shift.dispatchEvent(new Event("change"));
      });
      strip.shift.addEventListener("change", function () { save(lane); });
    });

    function save(lane) {
      var strip = lane.strip;
      lane.dataset.gain = strip.gain.value;
      lane.dataset.muted = strip.mute.checked ? "1" : "0";
      var values = { gain: strip.gain.value, offset_ms: lane.dataset.offsetMs || "0" };
      if (strip.mute.checked) values.muted = "on";
      fetch(lane.dataset.describeUrl, {
        method: "PATCH", body: new URLSearchParams(values),
        headers: { "HX-Request": "true" }
      }).then(function (response) {
        if (!response.ok) throw new Error(response.status);
        changed();
      }).catch(function () { say("The mix could not be saved."); });
    }

    // The studio's keys (see the bottom of this file).
    player.toggle = function () { if (!playButton.disabled) playButton.click(); };
    player.seekTo = function (to) {
      if (!transport) return;
      if (span && (to < span.start || to >= span.end)) {
        setSpan(null);
        transport.setLoop(loop.checked ? { start: 0, end: length() } : null);
      }
      transport.seek(to);
      if (zoomed() && (to < viewStart() || to > viewStart() + viewSpan())) {
        view.start = to - viewSpan() / 4;
        view.start = viewStart();
        moved();
      }
      draw();
    };
    player.zoomIn = function () { zoomBy(1 / STEP); };
    player.zoomOut = function () { zoomBy(STEP); };
    player.fit = fit;
    player.restart = function () {
      if (!transport) return;
      transport.seek(0);
      if (zoomed()) { view.start = 0; moved(); }
      draw();
    };

    window.addEventListener("resize", draw);
    load();
  }

  function scan() {
    // A card swapped out takes its transport with it: close the context, or
    // the tune plays on with nothing on the page to stop it.
    players = players.filter(function (player) {
      if (player.root.isConnected) return true;
      player.close();
      return false;
    });
    document.querySelectorAll(".player").forEach(init);
  }

  // Look again after every settle as well as on load, for a player swapped in.
  document.addEventListener("DOMContentLoaded", scan);

  // The markers tools: one is picked, and the player's canvas acts by it.
  var TOOL_KEYS = { s: "section", p: "phrase", m: "bar", b: "beat", o: "offbeat", c: "cue", l: "loop" };
  function pick(tool) {
    document.querySelectorAll(".marker-tools .tool").forEach(function (button) {
      button.setAttribute("aria-pressed", button.dataset.tool === tool ? "true" : "false");
    });
    players.forEach(function (player) {
      player.tool = tool;
      player.root.dataset.tool = tool;
    });
  }
  document.addEventListener("click", function (event) {
    var button = event.target.closest && event.target.closest(".marker-tools .tool");
    if (!button) return;
    pick(button.dataset.tool);
    button.blur(); // so the keys go to the page, not to this button
  });

  // Space plays and pauses the page's player, Enter goes back to the start,
  // Esc picks the playhead, and a tool's letter taps its marker while playing
  // or picks the tool while stopped. Not while typing; and space and Enter
  // not on a button or a link, which they press.
  function typing(target) {
    return target.isContentEditable ||
      (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) && !target.readOnly);
  }
  document.addEventListener("keydown", function (event) {
    if (typing(event.target)) return;
    var player = players[0];
    if (!player) return;
    // Cmd or Ctrl with an arrow zooms: taken before the browser goes back.
    if ((event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey &&
        (event.key === "ArrowRight" || event.key === "ArrowLeft")) {
      event.preventDefault();
      if (event.key === "ArrowRight") player.zoomIn(); else player.zoomOut();
      return;
    }
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    var pressable = /^(BUTTON|A|SUMMARY)$/.test(event.target.tagName);
    if (event.key === " " && !pressable) {
      event.preventDefault();
      player.toggle();
    } else if (event.key === "Enter" && !pressable) {
      event.preventDefault();
      player.restart();
    } else if (event.key === "Escape") {
      pick("playhead");
    } else if (event.key === "+" || event.key === "=") {
      event.preventDefault();
      player.zoomIn();
    } else if (event.key === "-") {
      event.preventDefault();
      player.zoomOut();
    } else if (event.key === "0") {
      event.preventDefault();
      player.fit();
    } else if (TOOL_KEYS[event.key.toLowerCase()] && !event.shiftKey) {
      var kind = TOOL_KEYS[event.key.toLowerCase()];
      event.preventDefault();
      if (kind === "loop" || !player.tap(kind)) pick(kind);
    }
  });
  document.addEventListener("markers-changed", function () {
    players.forEach(function (player) { if (player.refresh) player.refresh(); });
  });
  document.addEventListener("loop-play", function (event) {
    players.forEach(function (player) {
      if (player.loopOver) player.loopOver(event.detail.start, event.detail.end);
    });
  });
  document.addEventListener("marker-seek", function (event) {
    players.forEach(function (player) { if (player.seekTo) player.seekTo(event.detail.at); });
  });
  document.addEventListener("htmx:afterSettle", scan);
})();
