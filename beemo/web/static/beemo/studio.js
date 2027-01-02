// <beemo-studio>: the root of the studio in Lit. It makes the set's one state
// (state.js) and its one keymap (keymap.js), and hands both to every part
// inside it by a property. `ready` is true once the state is loaded and the
// player can play. Undo and redo are its own keys: they fetch the state again
// in place of a reload, so the audio plays on.
//
// Until the lists move over, the old HTMX lists under the player still write
// on their own; a change they make reloads the state, so the lanes follow.
import { Keymap } from "./keymap.js";
import { StudioState } from "./state.js";
import "./player.js";

class BeemoStudio extends HTMLElement {
  connectedCallback() {
    this.ready = false;
    this.state = new StudioState(Number(this.getAttribute("group")));
    this.keymap = new Keymap();
    this.keymap.bind(["Meta+z"], () => this.state.undo());
    this.keymap.bind(["Shift+Meta+z"], () => this.state.redo());
    // The header's undo and redo buttons say what they would do next.
    this.state.addEventListener("written", () => document.body.dispatchEvent(new Event("undo-changed")));
    for (const part of this.querySelectorAll("beemo-player")) {
      part.state = this.state;
      part.keymap = this.keymap;
    }
    const player = this.querySelector("beemo-player");
    const loaded = this.state.load();
    const playable = player
      ? new Promise((resolve) => player.addEventListener("playable", resolve, { once: true }))
      : Promise.resolve();
    Promise.all([loaded, playable]).then(() => { this.ready = true; });
    this.reload = () => this.state.load();
    document.addEventListener("markers-changed", this.reload);
  }

  disconnectedCallback() {
    this.keymap.close();
    document.removeEventListener("markers-changed", this.reload);
  }
}

customElements.define("beemo-studio", BeemoStudio);
