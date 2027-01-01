# HTMX

Shared, and managed by frip: don't edit this file here.

HTML rendered by the server. No SPA, no Node, no JavaScript build.

- Answer with HTML fragments to swap, not JSON. The `HX-Request` header chooses between fragment and page.
- Fragment templates start with `_`.
- Every write is a form or an `hx-*` request, with a plain-form fallback where it costs nothing.
- An `id` appears once in an answer, also with fragments swapped out of band.
- Templates carry identity in `data-` attributes; CSS decides the look.
- Handwritten JavaScript only enhances what the server sends.

### Assets

- Vendor them all, HTMX and fonts included, with their licences. A page loads nothing from another host.
- If a font's licence forbids that, ask before linking to it.
