// Cells are text until they are clicked (or tabbed to). The box that replaces
// the text lives in a <template> beside it, so it is the server's own markup,
// hx-patch and all; this only swaps the two and tells HTMX about the new one.

function openCell(cell) {
  const box = cell.querySelector("template").content.firstElementChild.cloneNode(true);
  box._cell = cell;
  cell.replaceWith(box);
  if (window.htmx) {
    window.htmx.process(box);
  }
  box.focus();
  const end = box.value.length;
  box.setSelectionRange(end, end);
  grow(box);
}

// A notes box is as tall as its text, and never shorter than its two rows.
function grow(box) {
  if (box.tagName !== "TEXTAREA") {
    return;
  }
  box.style.height = "auto";
  box.style.height = `${box.scrollHeight}px`;
}

document.addEventListener("input", (event) => grow(event.target));

document.addEventListener("focusin", (event) => {
  const cell = event.target.closest && event.target.closest(".cell-text");
  if (cell) {
    openCell(cell);
  }
});

// Left alone, a box goes back to being text. One that changed is saved by
// `change`, which fires first, and the redraw that follows replaces it anyway.
document.addEventListener("focusout", (event) => {
  const box = event.target;
  if (box._cell && box.isConnected && box.value === box.defaultValue) {
    box.replaceWith(box._cell);
  }
});

// Escape puts back what the box had and leaves it, so nothing is saved.
document.addEventListener("keydown", (event) => {
  const box = event.target;
  if (event.key !== "Escape" || !box._cell) {
    return;
  }
  box.value = box.defaultValue;
  box.blur();
});

// A save redraws the day, and the box Tab moved on to is redrawn as text with
// it. Open that cell again, so Tab goes on to the next one rather than out.
let openId = null;
document.addEventListener("htmx:beforeSwap", () => {
  const box = document.activeElement;
  openId = box && box._cell ? box.id : null;
});
document.addEventListener("htmx:afterSettle", () => {
  const id = openId;
  openId = null;
  if (!id || document.getElementById(id)) {
    return;
  }
  const cell = [...document.querySelectorAll(".cell-text")].find((candidate) =>
    candidate.querySelector("template").content.getElementById(id)
  );
  if (cell) {
    openCell(cell);
  }
});

// Earlier days are <details>, collapsed on every load. One button flips them
// all, and its label says what the next click does. Days that arrive by "load
// more" are put in whatever mode the button is in now. Nothing is remembered.
function daysToggle() {
  return document.getElementById("toggle-days");
}

function setDays(open) {
  document
    .querySelectorAll("#history details.day")
    .forEach((day) => {
      day.dataset.seen = "";
      day.open = open;
    });
}

document.addEventListener("click", (event) => {
  const button = event.target.closest && event.target.closest("#toggle-days");
  if (!button) {
    return;
  }
  const open = button.dataset.state === "collapsed";
  button.dataset.state = open ? "expanded" : "collapsed";
  button.textContent = open ? "collapse all" : "expand all";
  setDays(open);
});

// The swap that brings a page of days replaces the button it came from, so
// the new days are found by not having been seen yet rather than by target.
// Only expanded mode has anything to do: the server draws them collapsed.
document.addEventListener("htmx:afterSwap", () => {
  const button = daysToggle();
  if (!button) {
    return;
  }
  document
    .querySelectorAll("#history details.day:not([data-seen])")
    .forEach((day) => {
      day.dataset.seen = "";
      if (button.dataset.state === "expanded") {
        day.open = true;
      }
    });
});

// A row of the picker is a start. The button in its name cell is the real
// control (keyboard, and no JavaScript); a click anywhere else on the row
// presses it.
document.addEventListener("click", (event) => {
  const row = event.target.closest && event.target.closest("tr.pick-row");
  if (!row || event.target.closest("button")) {
    return;
  }
  row.querySelector("button.row-start").click();
});

// The bars are a graph: the same length means the same time on every row. The
// server draws them against the longest group on the page it rendered; when a
// page of days is added or a day is redrawn after an edit, the longest on the
// whole of what is shown may have changed, so every bar is scaled again.
function rescaleBars() {
  const cells = [...document.querySelectorAll("#history .group-cell")];
  const longest = Math.max(0, ...cells.map((cell) => Number(cell.dataset.seconds)));
  cells.forEach((cell) => {
    const bar = cell.querySelector(".bar");
    if (bar) {
      bar.style.width = longest ? `${(100 * Number(cell.dataset.seconds)) / longest}%` : "0%";
    }
  });
}

document.addEventListener("htmx:afterSettle", rescaleBars);
document.addEventListener("DOMContentLoaded", rescaleBars);

// Adding or editing media is a small dialog. A button with `data-opens` shows
// the <dialog> it names as a modal; `data-closes` shuts the one it is in. A
// save that works redraws the list, and the dialog goes with it.
document.addEventListener("click", (event) => {
  const opener = event.target.closest && event.target.closest("[data-opens]");
  if (opener) {
    document.getElementById(opener.dataset.opens).showModal();
    return;
  }
  const closer = event.target.closest && event.target.closest("[data-closes]");
  if (closer) {
    closer.closest("dialog").close();
  }
});

// A refused save says why in the page's problem line, which is under the
// modal; the open dialog shows the same sentence in its own.
document.addEventListener("htmx:afterSettle", () => {
  const dialog = document.querySelector("dialog[open]");
  const problem = document.getElementById("problem");
  if (dialog && problem) {
    dialog.querySelector(".problem").textContent = problem.textContent;
  }
});

// HTMX will not send a form the browser finds invalid (an empty required
// name), and says nothing when it stops: the click just does nothing. Ask the
// browser to show its own message on the box that is wrong.
document.addEventListener("htmx:validation:halted", (event) => {
  event.target.reportValidity();
});

// The catalogue's columns. A click redraws the columns to its right, not the
// one clicked, so the chosen row is marked here.
document.addEventListener("click", (event) => {
  const link = event.target.closest && event.target.closest(".miller .item > a");
  if (!link) return;
  const item = link.parentElement;
  item.parentElement.querySelectorAll(".item.chosen").forEach((each) => {
    each.classList.remove("chosen");
  });
  item.classList.add("chosen");
});

// Dragging an exercise onto a module moves it there: the same request as the
// card's "move" form, so the server answers with the column it left.
document.addEventListener("dragstart", (event) => {
  const item = event.target.closest && event.target.closest("[data-exercise-id]");
  if (!item) return;
  event.dataTransfer.setData("text/x-exercise", item.dataset.exerciseId);
  event.dataTransfer.effectAllowed = "move";
});

function dropTarget(event) {
  const module = event.target.closest && event.target.closest("[data-module-id]");
  return module && event.dataTransfer.types.includes("text/x-exercise") ? module : null;
}

document.addEventListener("dragover", (event) => {
  const module = dropTarget(event);
  if (!module) return;
  event.preventDefault();
  module.classList.add("drop");
});

document.addEventListener("dragleave", (event) => {
  const module = dropTarget(event);
  if (module && !module.contains(event.relatedTarget)) module.classList.remove("drop");
});

document.addEventListener("drop", (event) => {
  const module = dropTarget(event);
  if (!module) return;
  event.preventDefault();
  module.classList.remove("drop");
  const exercise = event.dataTransfer.getData("text/x-exercise");
  htmx.ajax("POST", `/catalogue/exercises/${exercise}/move`, {
    target: "#exercises-column",
    swap: "outerHTML",
    values: { module_id: module.dataset.moduleId },
  });
});

// Picking another exercise in the finder while one is running: ask how the
// running line ends first. The row is a link to the same question as a page,
// for a browser with no JavaScript.
document.addEventListener("click", (event) => {
  const pick = event.target.closest && event.target.closest("[data-switch]");
  if (!pick) return;
  const dialog = document.getElementById("switch-dialog");
  if (!dialog) return;
  event.preventDefault();
  dialog.querySelector('input[name="exercise_id"]').value = pick.dataset.switch;
  dialog.querySelector(".switch-to").textContent = pick.dataset.name;
  dialog.showModal();
});

// Done beside a row with nothing running: the start that was never pressed.
// Ask how it ended. The link is the same question as a page without JavaScript.
document.addEventListener("click", (event) => {
  const pick = event.target.closest && event.target.closest("[data-done]");
  if (!pick) return;
  const dialog = document.getElementById("done-dialog");
  if (!dialog) return;
  event.preventDefault();
  dialog.querySelector('input[name="exercise_id"]').value = pick.dataset.done;
  dialog.querySelector(".done-with").textContent = pick.dataset.name;
  dialog.showModal();
});

// Cmd+Z (Ctrl+Z elsewhere) presses undo, and with Shift, redo — unless the
// focus is somewhere that has an undo of its own: a text box, a menu.
document.addEventListener("keydown", (event) => {
  if (event.key.toLowerCase() !== "z" || !(event.metaKey || event.ctrlKey) || event.altKey) {
    return;
  }
  const target = event.target;
  if (target.closest && target.closest("input, textarea, select, [contenteditable]")) {
    return;
  }
  const button = document.querySelector(event.shiftKey ? "[data-redo]" : "[data-undo]");
  if (!button || button.disabled) {
    return;
  }
  event.preventDefault();
  button.click();
});

// A scroll box keeps its place through a redraw. A write answers with fresh
// markup, and a fresh list would start at the top: every element with an id
// that is scrolled is remembered by that id, and the new element with the same
// id is put back there after each swap. HTMX swaps call this by themselves; a
// script that puts in markup of its own calls window.keepScrolls() after.
(function () {
  var scrolled = {};
  document.addEventListener("scroll", function (event) {
    var box = event.target;
    if (box && box.id) scrolled[box.id] = box.scrollTop;
  }, true);
  function keepScrolls() {
    Object.keys(scrolled).forEach(function (id) {
      var box = document.getElementById(id);
      if (box && box.scrollTop !== scrolled[id]) box.scrollTop = scrolled[id];
    });
  }
  document.addEventListener("htmx:afterSwap", keepScrolls);
  window.keepScrolls = keepScrolls;
})();

// The running card's clock: the server draws the time, this counts it on from
// the moment it was drawn, so the page needs no clock of its own to agree with.
(function () {
  const seconds = (text) => text.split(":").reduce((total, n) => total * 60 + Number(n), 0);
  const two = (n) => String(n).padStart(2, "0");
  const format = (s) => {
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), rest = s % 60;
    return h ? `${h}:${two(m)}:${two(rest)}` : `${two(m)}:${two(rest)}`;
  };
  const tick = () => {
    document.querySelectorAll('[data-readout="elapsed"]').forEach((el) => {
      if (!el.dataset.base) {
        el.dataset.base = String(seconds(el.textContent.trim()));
        el.dataset.at = String(Date.now());
      }
      const now = Number(el.dataset.base) + Math.floor((Date.now() - Number(el.dataset.at)) / 1000);
      const text = format(now);
      if (el.textContent !== text) el.textContent = text;
    });
  };
  tick();
  document.addEventListener("htmx:afterSettle", tick);
  setInterval(tick, 1000);
})();
