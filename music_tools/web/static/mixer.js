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
(function () {
  "use strict";

  var BUCKETS = 1000;

  // A set is played in mono at half the CD rate: decoded PCM is the budget,
  // and eight four-minute stems at 44.1 kHz stereo is around 680 MB. A lone
  // file keeps its stereo and its rate.
  var SET_RATE = 22050;
  var LONE_RATE = 44100;

  // Seconds between labels on the time axis: the first that leaves room.
  var STEPS = [1, 2, 5, 10, 15, 30, 60, 120, 300];

  var players = [];

  // A write is an undo step: tell the undo buttons, as an HTMX write would.
  function changed() { document.body.dispatchEvent(new Event("undo-changed")); }

  function clock(seconds) {
    var whole = Math.max(0, Math.floor(seconds));
    var rest = whole % 60;
    return Math.floor(whole / 60) + ":" + (rest < 10 ? "0" : "") + rest;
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

    function position() {
      return transport ? transport.position() : 0;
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
        var left = (span.start / total) * width;
        ctx.fillRect(left, 0, (span.end / total) * width - left, height);
      }

      ctx.fillStyle = style.getPropertyValue("--wave") || style.color;
      var shift = shiftOf(lane);
      var own = lane.duration || total; // this file's length, from its peaks
      for (var x = 0; x < width; x++) {
        var t = (x / width) * total - shift; // tune time, in this file's seconds
        if (t < 0 || !(own > 0) || t >= own) continue;
        var peak = peaks[Math.min(peaks.length - 1, Math.floor((t / own) * peaks.length))];
        if (!peak) continue;
        var top = mid - peak[1] * mid;
        var bottom = mid - peak[0] * mid;
        ctx.fillRect(x, top, 1, Math.max(1, bottom - top));
      }

      if (total > 0) drawMarks(ctx, width, height, total, style);

      if (total > 0) {
        ctx.fillStyle = style.getPropertyValue("--playhead") || "#d33";
        ctx.fillRect(Math.round((at / total) * width), 0, 2, height);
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
      var step = STEPS[STEPS.length - 1];
      for (var i = 0; i < STEPS.length; i++) {
        if ((STEPS[i] / total) * width >= 48) { step = STEPS[i]; break; }
      }
      ctx.fillStyle = style.color;
      ctx.font = "11px sans-serif";
      ctx.textBaseline = "top";
      for (var s = 0; s <= total; s += step) {
        var x = Math.round((s / total) * width);
        ctx.fillRect(x, 0, 1, 4);
        if (x + 30 <= width) ctx.fillText(clock(s), x + 2, 4);
      }
      // The markers' names on a second row, each where its line is, skipped
      // where it would run into the one before.
      var right = -Infinity;
      ctx.fillStyle = style.getPropertyValue("--marker") || style.color;
      where().forEach(function (mark) {
        var x = Math.round((mark.at / total) * width);
        ctx.fillRect(x, 16, 1, height - 16);
        var w = ctx.measureText(mark.name).width;
        if (x + 2 > right && x + 2 + w <= width) {
          ctx.fillText(mark.name, x + 2, 17);
          right = x + 2 + w + 4;
        }
      });
      drawHead(ctx, Math.round((at / total) * width) + 1, height, style);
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

    var WEIGHT = { section: 3, phrase: 2, bar: 1, beat: 1, offbeat: 1 };
    function drawMarks(ctx, width, height, total, style) {
      var colour = style.getPropertyValue("--marker") || "#a63";
      where().forEach(function (mark) {
        var x = Math.round((mark.at / total) * width);
        ctx.fillStyle = colour;
        ctx.globalAlpha = mark.kind === "beat" ? 0.45 : mark.kind === "offbeat" ? 0.3 : 0.9;
        if (mark.kind === "offbeat") {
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
        return Math.max(0, Math.min(1, (event.clientX - box.left) / box.width)) * length();
      }
      function near(event) {
        var box = canvas.getBoundingClientRect();
        var total = length();
        if (!(total > 0)) return null;
        return marks.find(function (mark) {
          return mark.id && Math.abs(box.left + (mark.at / total) * box.width - event.clientX) <= 4;
        }) || null;
      }
      canvas.addEventListener("mousedown", function (event) {
        from = { x: event.clientX, t: at(event) };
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
        if (player.tool !== "playhead") {
          if (still) place(player.tool, to);
        } else if (transport && still) {
          if (span && (to < span.start || to >= span.end)) {
            span = null;
            transport.setLoop(loop.checked ? { start: 0, end: length() } : null);
          }
          transport.seek(to);
        } else if (transport) {
          span = { start: Math.min(from.t, to), end: Math.max(from.t, to) };
          loop.checked = true;
          transport.setLoop(span);
          transport.seek(span.start);
        }
        from = null;
        draw();
      });
    });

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
        span = null;
        transport.setLoop(loop.checked ? { start: 0, end: length() } : null);
      }
      transport.seek(to);
      draw();
    };
    player.restart = function () {
      if (!transport) return;
      transport.seek(0);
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
  var TOOL_KEYS = { s: "section", p: "phrase", m: "bar", b: "beat", o: "offbeat" };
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
    if (event.ctrlKey || event.metaKey || event.altKey || typing(event.target)) return;
    var player = players[0];
    if (!player) return;
    var pressable = /^(BUTTON|A|SUMMARY)$/.test(event.target.tagName);
    if (event.key === " " && !pressable) {
      event.preventDefault();
      player.toggle();
    } else if (event.key === "Enter" && !pressable) {
      event.preventDefault();
      player.restart();
    } else if (event.key === "Escape") {
      pick("playhead");
    } else if (TOOL_KEYS[event.key.toLowerCase()] && !event.shiftKey) {
      var kind = TOOL_KEYS[event.key.toLowerCase()];
      event.preventDefault();
      if (!player.tap(kind)) pick(kind);
    }
  });
  document.addEventListener("markers-changed", function () {
    players.forEach(function (player) { if (player.refresh) player.refresh(); });
  });
  document.addEventListener("marker-seek", function (event) {
    players.forEach(function (player) { if (player.seekTo) player.seekTo(event.detail.at); });
  });
  document.addEventListener("htmx:afterSettle", scan);
})();
