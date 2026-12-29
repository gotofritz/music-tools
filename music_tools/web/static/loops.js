// The studio's loops list (`_loops_list.html`): select rows, merge or delete
// them, and loop the player over one with a double-click. Every loop write
// answers with the list, swapped in; a refusal goes in the page's problem slot.
//
// Rows select as the markers list's do: a click selects one, Cmd-click
// (Ctrl-click off a Mac) adds or removes one, Shift-click a run. Selecting a
// loop lets go of any selected markers, and the other way round, so Delete
// knows which list it is for. The selection is page state, kept by id across
// a redraw.
(function () {
  "use strict";

  var selected = {};
  var last = null; // the row a shift-click runs from

  function list() { return document.getElementById("loops-list"); }

  function rows() {
    var box = list();
    return box ? Array.prototype.slice.call(box.querySelectorAll(".loop-row")) : [];
  }

  function picked() {
    return rows().filter(function (row) { return selected[row.dataset.id]; })
      .map(function (row) { return row.dataset.id; });
  }

  function show() {
    rows().forEach(function (row) {
      row.classList.toggle("selected", !!selected[row.dataset.id]);
    });
    var box = list();
    if (!box) return;
    var count = picked().length;
    var merge = box.querySelector(".merge-loops");
    var remove = box.querySelector(".delete-loops");
    if (merge) merge.disabled = count < 2;
    if (remove) remove.disabled = count < 1;
  }

  function clear() { selected = {}; last = null; show(); }

  function send(url, ids) {
    var problem = document.getElementById("problem");
    if (problem) problem.textContent = "";
    window.studioMarkers.attempt("POST", url, { id: ids }, 1)
      .then(function (html) {
        htmx.swap("#loops-list", html, { swapStyle: "outerHTML" });
        clear();
        document.body.dispatchEvent(new Event("undo-changed"));
      })
      .catch(function (failed) { if (problem) problem.textContent = failed.message; });
  }

  document.addEventListener("click", function (event) {
    if (!event.target.closest) return;
    var box = list();
    if (!box) return;
    if (event.target.closest(".merge-loops")) { send(box.dataset.mergeUrl, picked()); return; }
    if (event.target.closest(".delete-loops")) { send(box.dataset.deleteUrl, picked()); return; }
    var row = event.target.closest(".loop-row");
    if (!row) {
      if (event.target.closest(".marker-row")) clear(); // the markers' turn
      return;
    }
    var id = row.dataset.id;
    if (event.shiftKey && last) {
      var all = rows();
      var from = all.findIndex(function (one) { return one.dataset.id === last; });
      var to = all.indexOf(row);
      if (from < 0) from = to;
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
    if (window.studioMarkers) window.studioMarkers.clear();
    show();
  });

  // A double-click loops the player over the row's span.
  document.addEventListener("dblclick", function (event) {
    var row = event.target.closest && event.target.closest(".loop-row");
    if (!row) return;
    document.dispatchEvent(new CustomEvent("loop-play", {
      detail: {
        start: parseInt(row.dataset.startMs, 10) / 1000,
        end: parseInt(row.dataset.endMs, 10) / 1000
      }
    }));
  });

  document.addEventListener("keydown", function (event) {
    var target = event.target;
    if (target.isContentEditable || (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) && !target.readOnly)) {
      return;
    }
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    var ids = picked();
    if (event.key === "Escape") { clear(); return; }
    if (ids.length && (event.key === "Delete" || event.key === "Backspace")) {
      event.preventDefault();
      send(list().dataset.deleteUrl, ids);
    }
  });

  // The list redrawn (after a marker write, or a loop write): the selection
  // kept for the loops that are still there.
  document.addEventListener("htmx:afterSettle", function (event) {
    if (event.target && event.target.id === "loops-list") show();
  });
  show();
})();
