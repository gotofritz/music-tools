// <beemo-studio>: the root of the studio in Lit. It makes the set's one state
// (state.js), loads it, and hands it to every part inside it by a property.
// `ready` is true once the state is loaded and the player can play.
//
// Until the lists move over, the old HTMX lists under the player still write
// on their own; a change they make reloads the state, so the lanes follow.
import { StudioState } from "./state.js";
import "./player.js";

class BeemoStudio extends HTMLElement {
  connectedCallback() {
    this.ready = false;
    this.state = new StudioState(Number(this.getAttribute("group")));
    for (const part of this.querySelectorAll("beemo-player")) part.state = this.state;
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
    document.removeEventListener("markers-changed", this.reload);
  }
}

customElements.define("beemo-studio", BeemoStudio);
