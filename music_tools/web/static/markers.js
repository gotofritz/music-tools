// The studio's markers list: select rows, nudge them with the arrow keys,
// delete them, and edit a name or a time in place. Also the one way every
// marker write is sent, from here or from the canvas (mixer.js): a POST or a
// PATCH whose answer is the list, swapped in, or a refusal, shown in the
// page's problem slot. A marker placed or tapped shows at once, before the
// save comes back.
//
// The boxes are read-only until double-clicked, so a click selects the row
// and the arrow keys nudge rather than move a caret. The selection is page
// state, kept by id across a redraw.
(function () {
  "use strict";

  var NUDGE = 10; // ms; shift: ten times that
  var selected = {};
  var last = null; // the row a shift-click runs from

  function list() { return document.getElementById("markers-list"); }


  function rows() {
    var box = list();
    return box ? Array.prototype.slice.call(box.querySelectorAll(".marker-row")) : [];
  }

  // Every row that can be picked: the markers, and START and END, which only
  // make loops. A row is kept in `selected` by its id, or by "start" or "end".
  function pickable() {
    var box = list();
    return box ? Array.prototype.slice.call(box.querySelectorAll(".marker-row, .marker-end")) : [];
  }

  function key(row) { return row.dataset.id || row.dataset.end; }

  function ends() {
    var chosen = {};
    if (selected.start) chosen.start = "true";
    if (selected.end) chosen.end = "true";
    return chosen;
  }

  function picked() {
    return rows().filter(function (row) { return selected[row.dataset.id]; })
      .map(function (row) { return row.dataset.id; });
  }

  function show() {
    filter();
    var create = document.querySelector(".markers-toolbar .create-loops");
    if (create) create.disabled = picked().length + Object.keys(ends()).length < 2;
    var detect = document.querySelector(".markers-toolbar .detect-bars");
    if (detect) detect.disabled = detect.hasAttribute("data-missing") || detecting ||
      picked().length + Object.keys(ends()).length !== 2;
    var retype = document.querySelector(".markers-toolbar .change-kind");
    if (retype) retype.hidden = picked().length < 2;
    var remove = document.querySelector(".markers-toolbar .delete-markers");
    if (remove) remove.disabled = !picked().length;
    clearable();
    pickable().forEach(function (row) {
      row.classList.toggle("selected", !!selected[key(row)]);
      row.querySelectorAll("input").forEach(function (box) {
        if (document.activeElement !== box) box.readOnly = true;
      });
    });
  }

  // The show boxes: a class on the list for each kind unticked hides its rows,
  // which stay for the canvas to draw. A hidden row is not selected, so a nudge
  // or a delete never reaches a marker out of sight.
  var KINDS = ["section", "phrase", "bar", "beat", "offbeat", "cue"];
  function filter() {
    var box = list();
    if (!box) return;
    KINDS.forEach(function (kind) {
      var tick = document.querySelector('.markers-toolbar input[name="show"][value="' + kind + '"]');
      box.classList.toggle("hide-" + kind, !!tick && !tick.checked);
    });
    rows().forEach(function (row) {
      if (box.classList.contains("hide-" + row.dataset.kind)) delete selected[row.dataset.id];
    });
  }
  document.addEventListener("change", function (event) {
    if (event.target.closest && event.target.closest(".markers-filter")) show();
    if (event.target.name === "manual" || event.target.name === "automatic") {
      delete event.target.dataset.wanted;
      clearable();
    }
  });

  // Delete markers: a box for each kind, greyed out while the list has none of
  // it, and the button greyed out until a box that can be used is ticked.
  function clearBoxes() {
    var form = document.querySelector(".markers-toolbar");
    if (!form) return [];
    var laid = rows().filter(function (row) { return row.hasAttribute("data-laid"); }).length;
    return [
      [form.querySelector('input[name="manual"]'), rows().length - laid > 0],
      [form.querySelector('input[name="automatic"]'), laid > 0]
    ].filter(function (pair) { return pair[0]; });
  }
  function clearable() {
    var any = false;
    clearBoxes().forEach(function (pair) {
      var box = pair[0];
      // A box greyed out shows unticked, so it never reads as on; it is ticked
      // again when there is something of its kind to clear.
      if (!pair[1] && box.checked) { box.dataset.wanted = "true"; box.checked = false; }
      if (pair[1] && box.dataset.wanted) { box.checked = true; delete box.dataset.wanted; }
      box.disabled = !pair[1];
      if (pair[1] && box.checked) any = true;
    });
    var button = document.querySelector(".markers-toolbar .clear-markers");
    if (button) button.disabled = !any;
  }

  function changed() {
    document.body.dispatchEvent(new Event("undo-changed"));
    document.dispatchEvent(new Event("markers-changed"));
  }

  function encode(params) {
    var body = new URLSearchParams();
    Object.keys(params).forEach(function (key) {
      [].concat(params[key]).forEach(function (value) { body.append(key, value); });
    });
    return body;
  }

  // A refusal's words, from the fragment the server answers with.
  function words(html) {
    var box = document.createElement("div");
    box.innerHTML = html;
    return (box.textContent || "").trim() || "That did not go in.";
  }

  // Put a fresh list in, keeping any failed rows (they stay until a reload).
  function replace(html) {
    var old = list();
    if (!old) return;
    var failed = Array.prototype.slice.call(old.querySelectorAll(".marker-row.failed"));
    var holder = document.createElement("div");
    holder.innerHTML = html;
    var fresh = holder.firstElementChild;
    old.replaceWith(fresh);
    if (window.keepScrolls) window.keepScrolls(); // back where it was scrolled (app.js)
    failed.forEach(insert);
    if (window.htmx) htmx.process(fresh); // its boxes' hx-patch
    show();
  }

  // A row into the list's table, in time order.
  function insert(row) {
    var box = list();
    if (!box) return;
    var body = box.querySelector("tbody");
    var at = parseInt(row.dataset.atMs, 10);
    var after = Array.prototype.find.call(body.children, function (one) {
      return parseInt(one.dataset.atMs, 10) > at;
    });
    body.insertBefore(row, after || null);
    var empty = box.querySelector(".empty");
    if (empty) empty.hidden = true;
  }

  function clock(ms) {
    return Math.floor(ms / 1000) + "." + ("00" + (ms % 1000)).slice(-3);
  }

  // One request, tried once more if it fails. Resolves with the answer's
  // HTML, or rejects with the reason.
  function attempt(method, url, params, tries) {
    return fetch(url, { method: method, body: encode(params), headers: { "HX-Request": "true" } })
      .then(function (response) {
        return response.text().then(function (html) {
          if (!response.ok) throw new Error(words(html));
          return html;
        });
      })
      .catch(function (failed) {
        if (tries > 1) return attempt(method, url, params, tries - 1);
        // A fetch that never got an answer says only "Failed to fetch".
        throw failed instanceof TypeError ? new Error("the app did not answer: is it still running?") : failed;
      });
  }

  // A marker write. The answer is the list; a refusal goes in the problem slot.
  function send(method, url, params) {
    var problem = document.getElementById("problem");
    if (problem) problem.textContent = "";
    return attempt(method, url, params, 1)
      .then(function (html) { replace(html); changed(); })
      .catch(function (failed) {
        if (problem) problem.textContent = failed.message || "The markers could not be saved.";
      });
  }

  // A marker placed or tapped, in the list (and so on the canvas) at once,
  // marked as not saved yet.
  function pending(tap) {
    var template = document.getElementById("marker-pending");
    if (!template || !list()) return null;
    var row = template.content.firstElementChild.cloneNode(true);
    row.dataset.atMs = String(tap.at_ms);
    row.dataset.kind = tap.kind;
    row.querySelector(".time").textContent = clock(tap.at_ms);
    row.querySelector(".kind").textContent = tap.kind;
    insert(row);
    document.dispatchEvent(new Event("markers-changed"));
    return row;
  }

  // Save markers already shown as pending, tried twice. If both fail, their
  // rows say why, in red.
  function save(taps, rows) {
    var box = list();
    if (!box || !taps.length) return;
    attempt("POST", box.dataset.addUrl, {
      kind: taps.map(function (tap) { return tap.kind; }),
      at_ms: taps.map(function (tap) { return String(tap.at_ms); })
    }, 2)
      .then(function (html) { replace(html); changed(); })
      .catch(function (failed) {
        rows.forEach(function (row) {
          if (!row) return;
          row.classList.remove("pending");
          row.classList.add("failed");
          row.title = failed.message;
          row.querySelector(".name").textContent = "not saved";
          row.querySelector(".kind").textContent = failed.message;
        });
        document.dispatchEvent(new Event("markers-changed"));
      });
  }

  function add(taps) { save(taps, taps.map(pending)); }

  document.addEventListener("click", function (event) {
    var row = event.target.closest && event.target.closest(".marker-row, .marker-end");
    if (!row || !key(row)) return; // not saved yet, or failed
    if (event.target.closest(".seek")) return; // the play icon: the playhead only
    var box = event.target.closest("input");
    if (box && !box.readOnly) return; // editing it
    var id = key(row);
    if (event.shiftKey && last) {
      var all = pickable();
      var from = all.findIndex(function (one) { return key(one) === last; });
      var to = all.indexOf(row);
      all.slice(Math.min(from, to), Math.max(from, to) + 1)
        .forEach(function (one) { if (key(one)) selected[key(one)] = true; });
    } else if (event.metaKey || event.ctrlKey) {
      if (selected[id]) delete selected[id]; else selected[id] = true;
      last = id;
    } else {
      selected = {};
      selected[id] = true;
      last = id;
    }
    if (box) box.blur();
    show();
  });

  // A read-only box takes no focus on a click, so the keys stay with the list.
  document.addEventListener("mousedown", function (event) {
    var box = event.target.closest && event.target.closest(".marker-row input");
    if (box && box.readOnly && event.detail < 2) event.preventDefault();
  });

  // A double-click on a box edits it; anywhere else on the row, the
  // playhead goes to the marker, playing on if it was.
  document.addEventListener("dblclick", function (event) {
    var box = event.target.closest && event.target.closest(".marker-row input");
    if (!box) {
      var row = event.target.closest && event.target.closest(".marker-row, .marker-end");
      if (row && row.dataset.atMs !== "") {
        document.dispatchEvent(new CustomEvent("marker-seek", { detail: { at: parseInt(row.dataset.atMs, 10) / 1000 } }));
      }
      return;
    }
    box.readOnly = false;
    box.focus();
    box.select();
  });

  document.addEventListener("focusout", function (event) {
    var box = event.target.closest && event.target.closest(".marker-row input");
    if (box) box.readOnly = true;
  });

  document.addEventListener("keydown", function (event) {
    var target = event.target;
    if (target.isContentEditable || (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) && !target.readOnly)) {
      return;
    }
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    var ids = picked();
    if (event.key === "Escape") { selected = {}; show(); return; }
    if (!ids.length || !list()) return;
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      var by = (event.key === "ArrowLeft" ? -1 : 1) * (event.shiftKey ? NUDGE * 10 : NUDGE);
      send("POST", list().dataset.nudgeUrl, { id: ids, by_ms: String(by) });
    } else if (event.key === "Delete" || event.key === "Backspace") {
      event.preventDefault();
      send("POST", list().dataset.deleteUrl, { id: ids });
      selected = {};
    }
  });

  // A box whose edit was refused goes back to what it said: the message is in
  // the problem slot, and the marker is unchanged.
  document.addEventListener("htmx:responseError", function (event) {
    var box = event.detail.elt;
    if (box && box.closest && box.closest(".marker-row")) box.value = box.defaultValue;
  });

  // Only the list's own swaps change the markers: the loops list, which asks
  // for itself on markers-changed, settles too.
  document.addEventListener("htmx:afterSettle", function (event) {
    if (!event.target || event.target.id !== "markers-list") return;
    show();
    document.dispatchEvent(new Event("markers-changed"));
  });

  // Create loops: one between each two selected markers next to each other,
  // answered with the loops list.
  document.addEventListener("click", function (event) {
    var button = event.target.closest && event.target.closest(".create-loops");
    if (!button) return;
    var problem = document.getElementById("problem");
    if (problem) problem.textContent = "";
    attempt("POST", button.dataset.loopsUrl, Object.assign({ id: picked() }, ends()), 1)
      .then(function (html) {
        htmx.swap("#loops-list", html, { swapStyle: "outerHTML" });
        document.body.dispatchEvent(new Event("undo-changed"));
      })
      .catch(function (failed) { if (problem) problem.textContent = failed.message; });
  });

  // Detect bars between the two markers picked, or delete markers: each
  // answered with the markers list. Detecting takes seconds, so the button says
  // so and takes no second press until the answer is in.
  var detecting = false;
  function toolbarSend(url, params) {
    var problem = document.getElementById("problem");
    if (problem) problem.textContent = "";
    return attempt("POST", url, params, 1)
      .then(function (html) {
        htmx.swap("#markers-list", html, { swapStyle: "outerHTML" });
        document.body.dispatchEvent(new Event("undo-changed"));
      })
      .catch(function (failed) { if (problem) problem.textContent = failed.message; });
  }
  var DETECT_FIELDS = ["with_beats", "offbeats", "phrases", "phrase_every"];
  document.addEventListener("submit", function (event) {
    var form = event.target.closest && event.target.closest(".markers-toolbar");
    if (!form) return;
    event.preventDefault();
    var button = form.querySelector(".detect-bars");
    if (!button || button.disabled) return;
    var params = Object.assign({ id: picked() }, ends());
    new FormData(form).forEach(function (value, key) {
      if (DETECT_FIELDS.indexOf(key) >= 0) params[key] = value;
    });
    var label = button.textContent;
    detecting = true;
    button.textContent = "detecting…";
    show();
    toolbarSend(form.dataset.detectUrl, params).then(function () {
      detecting = false;
      button.textContent = label;
      show();
    });
  });
  document.addEventListener("click", function (event) {
    var button = event.target.closest && event.target.closest(".markers-toolbar .clear-markers");
    if (!button || button.disabled) return;
    var params = {};
    clearBoxes().forEach(function (pair) {
      if (pair[1] && pair[0].checked) params[pair[0].name] = "true";
    });
    toolbarSend(button.form.dataset.clearUrl, params);
  });

  // The play icon: the playhead to the row's marker, playing on if it was.
  document.addEventListener("click", function (event) {
    var button = event.target.closest && event.target.closest(".marker-row .seek, .marker-end .seek");
    if (!button) return;
    var row = button.closest("tr");
    document.dispatchEvent(new CustomEvent("marker-seek", { detail: { at: parseInt(row.dataset.atMs, 10) / 1000 } }));
  });

  // Change type and delete, on the selected markers.
  document.addEventListener("click", function (event) {
    var retype = event.target.closest && event.target.closest(".markers-toolbar .retype");
    if (retype) {
      var holder = retype.closest(".change-kind");
      send("POST", holder.dataset.kindUrl, { id: picked(), kind: holder.querySelector("select").value });
      return;
    }
    if (event.target.closest && event.target.closest(".markers-toolbar .delete-markers") && list()) {
      send("POST", list().dataset.deleteUrl, { id: picked() });
      selected = {};
    }
  });

  function clear() { selected = {}; show(); }
  show();

  window.studioMarkers = {
    send: send, add: add, pending: pending, save: save, list: list, clear: clear, attempt: attempt
  };
})();
