// The studio's drills pulldown (`_drill_list.html`): open and close it, keep
// its selection, and follow the selection with the editor. HTMX does the
// requests; this only decides which.
//
// The menu opens on its button and stays open until the button again, Esc,
// or a click anywhere else on the page.
// A click selects one drill, Cmd-click (Ctrl-click off a Mac) adds or removes
// one, Shift-click selects the run from the last one clicked. On one drill the
// editor loads it and the address names it; on none or several the editor goes.
// A double-click turns an option into its rename box. The selection is page
// state, kept by id across a redraw of the pulldown.
(function () {
  "use strict";

  var selected = {};
  var last = null; // the option a shift-click runs from
  var loaded = null; // the drill in the editor, or null
  var asked = 0; // editor loads asked for: only the last is drawn

  function box() { return document.getElementById("drill-list"); }
  function menu() { return document.getElementById("drill-menu"); }

  function options() {
    var list = box();
    return list ? Array.prototype.slice.call(list.querySelectorAll(".drill-option")) : [];
  }

  function picked() {
    return options().filter(function (one) { return selected[one.dataset.id]; });
  }

  function isOpen() { var list = menu(); return !!list && !list.hidden; }

  function setOpen(open) {
    var list = menu();
    if (!list) return;
    list.hidden = !open;
    box().querySelector(".drill-toggle").setAttribute("aria-expanded", open ? "true" : "false");
  }

  // The button's words, the delete form's ids, the options' marks.
  function show() {
    var list = box();
    if (!list) return;
    var chosen = picked();
    options().forEach(function (one) {
      one.setAttribute("aria-selected", selected[one.dataset.id] ? "true" : "false");
    });
    list.querySelector(".drill-toggle").textContent =
      chosen.length === 1 ? chosen[0].querySelector(".drill-rename").defaultValue
        : chosen.length ? chosen.length + " drills" : "no drill";
    var form = list.querySelector(".delete-drills");
    form.querySelectorAll('input[name="id"]').forEach(function (one) { one.remove(); });
    chosen.forEach(function (one) {
      var id = document.createElement("input");
      id.type = "hidden";
      id.name = "id";
      id.value = one.dataset.id;
      form.insertBefore(id, form.firstChild);
    });
    form.querySelector("button").disabled = !chosen.length;
  }

  // The editor follows the selection: one drill, or none at all.
  function follow() {
    var chosen = picked();
    var want = chosen.length === 1 ? chosen[0].dataset.id : null;
    if (want === loaded) return;
    loaded = want;
    var open = document.getElementById("drill-open");
    if (open) open.value = want || "";
    var url = "/studio/" + box().dataset.group + (want ? "?drill=" + want : "");
    history.pushState({}, "", url);
    var ask = ++asked;
    fetch(url, { headers: { "HX-Request": "true", "HX-Target": "studio-editor" } })
      .then(function (response) { return response.ok ? response.text() : null; })
      .then(function (html) {
        // Only the last ask is drawn: clicks can come quicker than answers.
        if (html === null || ask !== asked) return;
        htmx.swap("#studio-editor", html, { swapStyle: "outerHTML" });
      });
  }

  function pick(option, event) {
    var id = option.dataset.id;
    if (event.shiftKey && last) {
      var all = options();
      var from = all.indexOf(last);
      var to = all.indexOf(option);
      if (from < 0) from = to;
      if (!(event.metaKey || event.ctrlKey)) selected = {};
      all.slice(Math.min(from, to), Math.max(from, to) + 1).forEach(function (one) {
        selected[one.dataset.id] = true;
      });
    } else if (event.metaKey || event.ctrlKey) {
      if (selected[id]) delete selected[id]; else selected[id] = true;
      last = option;
    } else {
      selected = {};
      selected[id] = true;
      last = option;
    }
    show();
    follow();
  }

  function rename(option) {
    var link = option.querySelector("a");
    var input = option.querySelector(".drill-rename");
    link.hidden = true;
    input.hidden = false;
    input.focus();
    input.select();
  }

  function unrename(input) {
    input.value = input.defaultValue;
    input.hidden = true;
    input.closest(".drill-option").querySelector("a").hidden = false;
  }

  // What the server drew, before any click: the drill it opened.
  function read() {
    selected = {};
    options().forEach(function (one) {
      if (one.getAttribute("aria-selected") === "true") selected[one.dataset.id] = true;
    });
    var open = document.getElementById("drill-open");
    loaded = open && open.value ? open.value : null;
  }

  document.addEventListener("click", function (event) {
    var list = box();
    if (!list) return;
    if (!list.contains(event.target)) {
      if (isOpen()) setOpen(false); // a click anywhere else closes it
      return;
    }
    if (event.target.closest(".drill-toggle")) {
      setOpen(!isOpen());
      return;
    }
    var option = event.target.closest(".drill-option");
    if (!option || event.target.closest(".drill-rename")) return;
    event.preventDefault(); // the link is for no JavaScript
    pick(option, event);
  });

  document.addEventListener("dblclick", function (event) {
    var option = event.target.closest && event.target.closest(".drill-option");
    if (option && box() && box().contains(option)) rename(option);
  });

  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    var input = event.target.closest && event.target.closest(".drill-rename");
    if (input) { unrename(input); return; } // Esc leaves the box, the menu stays
    if (isOpen()) setOpen(false);
  });

  document.addEventListener("focusout", function (event) {
    var input = event.target.closest && event.target.closest(".drill-rename");
    if (input && input.value === input.defaultValue) unrename(input);
  });

  // A rename redraws the pulldown: open it again, with the page's selection.
  document.addEventListener("htmx:afterSettle", function (event) {
    if (!event.target || event.target.id !== "drill-list") return;
    var ids = options().map(function (one) { return one.dataset.id; });
    Object.keys(selected).forEach(function (id) { if (ids.indexOf(id) < 0) delete selected[id]; });
    last = null;
    setOpen(true);
    show();
  });

  // Back and forward: the page the address names.
  window.addEventListener("popstate", function () { if (box()) location.reload(); });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", read);
  else read();
})();
