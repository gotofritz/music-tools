// The studio's markers list: select rows, nudge them with the arrow keys,
// delete them, and edit a name or a time in place. Also the one way every
// marker write is sent, from here or from the canvas (mixer.js): a POST or a
// PATCH whose answer is the list, swapped in, or a refusal, shown in the
// page's problem slot.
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

  function picked() {
    return rows().filter(function (row) { return selected[row.dataset.id]; })
      .map(function (row) { return row.dataset.id; });
  }

  function show() {
    rows().forEach(function (row) {
      row.classList.toggle("selected", !!selected[row.dataset.id]);
      row.querySelectorAll("input").forEach(function (box) {
        if (document.activeElement !== box) box.readOnly = true;
      });
    });
  }

  function changed() {
    document.body.dispatchEvent(new Event("undo-changed"));
    document.dispatchEvent(new Event("markers-changed"));
  }

  // params: an object whose values are strings or arrays of strings.
  function send(method, url, params) {
    var body = new URLSearchParams();
    Object.keys(params).forEach(function (key) {
      [].concat(params[key]).forEach(function (value) { body.append(key, value); });
    });
    var problem = document.getElementById("problem");
    if (problem) problem.textContent = "";
    return fetch(url, { method: method, body: body, headers: { "HX-Request": "true" } })
      .then(function (response) {
        return response.text().then(function (html) {
          if (!response.ok) {
            var box = document.createElement("div");
            box.innerHTML = html;
            if (problem) problem.textContent = (box.textContent || "").trim() || "That did not go in.";
            return;
          }
          var old = list();
          if (old) {
            var holder = document.createElement("div");
            holder.innerHTML = html;
            var fresh = holder.firstElementChild;
            old.replaceWith(fresh);
            if (window.htmx) htmx.process(fresh); // its boxes' hx-patch
            show();
          }
          changed();
        });
      })
      .catch(function () { if (problem) problem.textContent = "The markers could not be saved."; });
  }

  document.addEventListener("click", function (event) {
    var row = event.target.closest && event.target.closest(".marker-row");
    if (!row) return;
    var box = event.target.closest("input");
    if (box && !box.readOnly) return; // editing it
    var id = row.dataset.id;
    if (event.shiftKey && last) {
      var all = rows();
      var from = all.findIndex(function (one) { return one.dataset.id === last; });
      var to = all.indexOf(row);
      all.slice(Math.min(from, to), Math.max(from, to) + 1)
        .forEach(function (one) { selected[one.dataset.id] = true; });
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

  document.addEventListener("dblclick", function (event) {
    var box = event.target.closest && event.target.closest(".marker-row input");
    if (!box) return;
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

  document.addEventListener("htmx:afterSettle", function () {
    show();
    document.dispatchEvent(new Event("markers-changed"));
  });
  show();

  window.studioMarkers = { send: send, list: list };
})();
