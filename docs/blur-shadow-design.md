# Blur and drop shadow – design proposal

Status: **proposed 2026-12-10, not approved yet.** The user agreed that blur and drop shadow are
the one part of Inkscape's Filters worth adding (soft shadows, glows, highlights for game
assets: the owl mascot, glowing atoms, "correct answer" effects). Confirm this design with the
user before coding, and only after onion skin and IK (see "Next session – start here" in
`docs/decisions.md`).

## Scope

- In: **Gaussian blur** on an element, and a **drop shadow** (offset, blur, colour, opacity).
  Both shown on the canvas, in PNG / sprite / GIF / APNG / WebP export, and in SVG export and
  import.
- Out (stays out, see "Scope"): the Filters menu, filter editor, any other filter primitive,
  filters on groups in the first step (see "Groups" below).

## Model

- A frozen value `Effects` in `core/` (no Qt): `blur: float = 0.0` (standard deviation in
  document units, Inkscape-like), `shadow: Shadow | None = None`.
- `Shadow` (frozen): `dx: float`, `dy: float`, `blur: float`, `color: Color` (with alpha as its
  opacity).
- New field on `Element`: `effects: Effects = field(default_factory=Effects)`. A default keeps old
  `.chrproj` files loadable: no `FORMAT_VERSION` bump. The serializer writes it only when it is
  not the default.
- Edits go through `SetProperties` like other style edits (one command, one undo step).

## Rendering (`render/`, QtGui only)

- QtGui has no blur (`QGraphicsBlurEffect` is QtWidgets, not allowed in `render/`). Draw the
  element into a transparent premultiplied `QImage` with a margin of 3 σ, blur it, and draw the
  image. Blur with Pillow (already a dependency): `ImageFilter.GaussianBlur`, converting
  through raw bytes; or a three-pass box blur if Pillow conversion is too slow (measure first).
- The shadow is the element's alpha, tinted with `color`, blurred, offset by (dx, dy) and drawn
  below the element.
- Blur happens in screen space after posing, mesh deformation and weighted bindings, so σ is
  scaled by the element's world transform (√|det| for a uniform measure; σx / σy from the axes
  if non-uniform scale makes a visible difference).
- Cache the blurred image per element, keyed by its displayed geometry, style, σ and zoom; drop it
  on document change. Check canvas speed with the owl and a 75-exercise project.

## Groups

Group opacity is currently pushed into children (a known limitation). Blurring a group needs true
group compositing, which is also the open item "true group opacity". First step: effects on
elements only; the UI and AI tools refuse groups with a clear message. Second step, if the user
wants it: layer compositing for groups, which fixes group opacity at the same time.

## Export

- `export/sprites.py`: `visible_area` and `fit_content` grow by the blur and shadow extent
  (3 σ + |offset|) so nothing is cut.
- SVG export: one `<filter>` per distinct effect in `<defs>`, `filterUnits="userSpaceOnUse"` with a
  region that covers the extent; `feGaussianBlur` for blur; for the shadow `feGaussianBlur` on
  `SourceAlpha`, `feOffset`, `feFlood` + `feComposite` for the colour, `feMerge` with
  `SourceGraphic` (works in browsers, Inkscape and librsvg; `feDropShadow` is less widely supported).
- SVG import: read those two patterns (and `feDropShadow`, and Inkscape's blur filter) into
  `Effects`; any other filter keeps today's warning.

## Animation

Later, if wanted: a `blur` property track (`PROPERTY_KINDS`), interpolated like opacity, for
glows that pulse. Not in the first step.

## UI

- Fill and Stroke / Properties panel: a **Blur** spin box (document units) like Inkscape's blur
  slider.
- Object menu: **Drop Shadow…** dialog (dx, dy, blur, colour, opacity, remove).
- Every new text through `tr` with entries in all 15 catalogs, and the documentation pages in all
  16 languages (`tests/core/test_i18n.py`, `tests/ui/test_documentation*.py`).

## AI layer

- `set_effects(refs, blur=None, shadow=None, clear_shadow=False)` and effects in `get_node` /
  inspection output; docstrings say units and limits (elements only).

## Tests

- core: `Effects` defaults, serializer round trip, old projects load.
- render: a blurred square has soft edges and keeps its centre colour; the shadow is offset and
  tinted; the area grows by 3 σ.
- export: sprite frames are not cropped; SVG export → import round trip keeps the values; the SVG
  renders in librsvg the same as on the canvas (within a tolerance).
- ui / tools: the panel control and the dialog execute one command each; undo restores.
