// The drill editor: check the script as it is typed, and render it in place.
//
// The page works without this: save is a form, render a link. What this
// adds: a debounced POST of the text to data-check-url, whose JSON answer
// redraws the error or the summary and the strip of passes under the text;
// and a render button that saves first, then fetches the rendered drill into
// the player, showing the server's sentence if it refuses.
(function () {
  "use strict";

  var WAIT = 300; // ms after the last keystroke before checking

  function clock(seconds) {
    var whole = Math.max(0, Math.round(seconds));
    var rest = whole % 60;
    return Math.floor(whole / 60) + ":" + (rest < 10 ? "0" : "") + rest;
  }

  function init(root) {
    if (root.dataset.ready) return;
    root.dataset.ready = "1";
    // The render link and its player sit in the studio's render slot, which
    // is swapped in with the editor when another drill is opened.
    var slot = document.getElementById("drill-render") || root;
    var form = root.querySelector(".drill-form");
    var text = form.querySelector("textarea");
    var problem = root.querySelector(".drill-problem");
    var summary = root.querySelector(".drill-summary");
    var warnings = root.querySelector(".drill-warnings");
    var strip = root.querySelector(".drill-strip");
    var render = slot.querySelector("a.render");
    // Shown once the drill has rendered, hidden again by an edit: it serves
    // the saved script, so only then is it the file that was heard.
    var download = slot.querySelector("a.download");
    var status = slot.querySelector(".drill-status");
    var audio = slot.querySelector("audio");
    var timer = 0;
    var asked = 0;
    var url = null;

    function show(answer) {
      var wrong = answer.problem || (answer.error && answer.error.text);
      problem.textContent = wrong || "";
      problem.hidden = !wrong;
      summary.hidden = !!wrong;
      var passes = answer.passes.filter(function (one) { return one.opens; }).length;
      summary.textContent = answer.passes.length
        ? passes + " passes, " + clock(answer.duration) + " before any speed change"
        : "Nothing to play yet";
      warnings.textContent = "";
      answer.warnings.forEach(function (warning) {
        var item = document.createElement("li");
        item.textContent = warning;
        warnings.appendChild(item);
      });
      strip.textContent = "";
      answer.passes.slice(0, 400).forEach(function (one) {
        var span = document.createElement("span");
        span.className = (one.silent ? "silent" : "sound") + (one.opens ? "" : " continued");
        span.style.flexGrow = one.length;
        strip.appendChild(span);
      });
      if (answer.error) markLine(answer.error.line, answer.error.column);
    }

    // Put the caret where the error is only when asked (ctrl/cmd-.), so
    // typing is never interrupted; the message says where anyway.
    var where = null;
    function markLine(line, column) { where = { line: line, column: column }; }
    text.addEventListener("keydown", function (event) {
      if (!where || event.key !== "." || !(event.ctrlKey || event.metaKey)) return;
      event.preventDefault();
      var lines = text.value.split("\n");
      var at = 0;
      for (var i = 0; i < where.line - 1 && i < lines.length; i++) at += lines[i].length + 1;
      at += where.column - 1;
      text.setSelectionRange(at, at);
    });

    function check() {
      var ask = ++asked;
      where = null;
      fetch(root.dataset.checkUrl, { method: "POST", body: new URLSearchParams({ source: text.value }) })
        .then(function (response) {
          if (!response.ok) throw new Error(response.status);
          return response.json();
        })
        .then(function (answer) { if (ask === asked) show(answer); })
        .catch(function () {
          if (ask !== asked) return;
          problem.textContent = "The script could not be checked.";
          problem.hidden = false;
        });
    }

    text.addEventListener("input", function () {
      if (download) download.hidden = true;
      clearTimeout(timer);
      timer = setTimeout(check, WAIT);
    });

    // Tab indents rather than leaving the box: blocks are indented.
    text.addEventListener("keydown", function (event) {
      if (event.key !== "Tab" || event.shiftKey) return;
      event.preventDefault();
      var start = text.selectionStart;
      text.setRangeText("    ", start, text.selectionEnd, "end");
      text.dispatchEvent(new Event("input"));
    });

    render.addEventListener("click", function (event) {
      event.preventDefault();
      status.textContent = "Saving…";
      var values = new URLSearchParams(new FormData(form));
      fetch(root.dataset.saveUrl, { method: "POST", body: values, headers: { "HX-Request": "true" } })
        .then(function (response) {
          if (!response.ok) return response.text().then(function (body) { throw new Error(plain(body)); });
          // A changed script was saved, which clears the markers' note.
          var note = root.querySelector(".drill-note");
          if (note && text.value !== text.defaultValue) note.remove();
          text.defaultValue = text.value;
          status.textContent = "Rendering…";
          return fetch(root.dataset.audioUrl);
        })
        .then(function (response) {
          if (!response.ok) return response.text().then(function (body) { throw new Error(plain(body)); });
          return response.blob();
        })
        .then(function (blob) {
          if (url) URL.revokeObjectURL(url);
          url = URL.createObjectURL(blob);
          audio.src = url;
          audio.hidden = false;
          if (download) download.hidden = false;
          status.textContent = "";
        })
        .catch(function (failed) {
          status.textContent = "";
          problem.textContent = failed.message || "The drill could not be rendered.";
          problem.hidden = false;
        });
    });

    // A refusal comes back as a page or a fragment; its words are what matter.
    function plain(html) {
      var box = document.createElement("div");
      box.innerHTML = html;
      var said = box.querySelector(".problem, #problem");
      return ((said || box).textContent || "").trim() || "The drill could not be rendered.";
    }
  }

  function scan() { document.querySelectorAll(".drill-editor").forEach(init); }

  // Opening a drill in the studio swaps the editor in: look again after it.
  scan();
  document.addEventListener("htmx:afterSettle", scan);
})();
