// The studio's one keymap (design.md, decision 3a). It listens on the document
// in the capture phase, so it sees every key before any control does. A key is
// let through only when focus is in a text box, the script editor or an open
// menu; otherwise a key bound here is handled and stopped, with its keyup too,
// so a focused button or toggle never sees Space or Enter.

const TYPING = [
  "input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]):not([readonly])",
  "textarea:not([readonly])",
  "select",
  "[contenteditable]:not([contenteditable=false])",
  "[role=listbox]",
  "[role=menu]",
].join(", ");

export class Keymap {
  constructor(target = document) {
    this.bindings = [];
    this.swallowed = new Set();
    this.target = target;
    this.down = (event) => this.press(event);
    this.up = (event) => this.release(event);
    target.addEventListener("keydown", this.down, true);
    target.addEventListener("keyup", this.up, true);
  }

  close() {
    this.target.removeEventListener("keydown", this.down, true);
    this.target.removeEventListener("keyup", this.up, true);
  }

  /** `keys` is a list of combinations such as "Space", "m", "Meta+z" or
   *  "Shift+Meta+z"; Meta also matches Ctrl. `action(event)` runs on each. */
  bind(keys, action) {
    for (const combo of keys) this.bindings.push({ ...parse(combo), action });
  }

  press(event) {
    if (event.isComposing || typing(event)) return;
    const binding = this.bindings.find((b) => matches(b, event));
    if (!binding) return;
    event.preventDefault();
    event.stopPropagation();
    this.swallowed.add(event.code);
    binding.action(event);
  }

  release(event) {
    if (!this.swallowed.delete(event.code)) return;
    event.preventDefault();
    event.stopPropagation();
  }
}

/** Whether focus is somewhere keys belong to, inside a shadow root or not. */
export function typing(event) {
  const origin = event.composedPath()[0];
  return !!(origin && origin.closest && origin.closest(TYPING));
}

function parse(combo) {
  const parts = combo.split("+");
  const key = parts.pop();
  return {
    key: key === "Space" ? " " : key.length === 1 ? key.toLowerCase() : key,
    meta: parts.includes("Meta"),
    shift: parts.includes("Shift"),
  };
}

function matches(binding, event) {
  const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
  if (key !== binding.key || event.altKey) return false;
  if (binding.meta !== (event.metaKey || event.ctrlKey)) return false;
  // Shift is part of the combination only where it is named; "+" needs it.
  return binding.shift ? event.shiftKey : !event.shiftKey || key === "+";
}
