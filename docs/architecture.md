# Architecture

## Layers

```
mcp_server/  MCP server over stdio (chareditor-mcp)                  (no QtWidgets)
cli/         Command line for build pipelines (chareditor-cli)       (no QtWidgets)
api/         EditorApi: @tool methods for an AI, JSON in and out     (no QtWidgets)
ui/          Qt widgets: main window, canvas view, panels, actions   (QtWidgets)
tools/       Tool state machines driven by PointerEvent/KeyEvent     (no QtWidgets)
export/      PNG / sprite sheets / engine files, GIF / APNG / WebP   (QtGui, Pillow)
render/      QPainter rendering, QPainterPath geometry queries       (QtGui only)
core/        Document model, commands, history, selection, I/O       (no Qt)
```

Dependencies point downwards only. `core/` is pure Python so the CLI and the MCP
server can drive the editor without Qt widgets; `render/` uses QtGui, which
also works with the `offscreen` platform. The one exception is the live AI
connection: `ui/live_server.py` serves the app's own session to `api/live.py`.

Boolean operations (`core/geometry/boolean.py`) use Skia's PathOps
(`skia-pathops`, no Qt) behind a `BooleanBackend` interface, so `core/` has
no Qt dependency at all.

Text needs a font engine: `core/text.py` holds the layout (`TextLayout`) and a
pluggable outliner; `render/qt_text.py` shapes glyphs with Qt and is installed
when `chareditor.render` is imported. Without it, texts get one box per line,
so headless code still has sensible bounds. Every other feature (rendering,
hit testing, bboxes, booleans, object to path) uses `Element.outline()` and
works for text unchanged.

## Document model (`core/document.py`, `core/elements.py`)

- Tree: `Document → Layer → Group → Element`. `Document` is itself a container
  node with id `"document"`, holding page size, background and grid spacing.
- Every `Node` has a stable `id`, `name`, `transform` (2D affine, SVG matrix
  convention), `visible`, `locked`. Elements add a `Style`.
- Shapes are parametric (`Rect`, `Ellipse`, `Star`, `Polygon`, `Spiral`);
  `Path` holds Bézier geometry. `Text` holds lines, font (family, size,
  weight, italic), anchor, line and letter spacing; one style per text.
- `Element.transformed_properties(t)` folds a transform into the geometry when
  the shape can represent it exactly (e.g. axis-aligned scale of a rect), so
  values stay clean; otherwise it goes into `transform`.
- Models are mutable `dataclasses` (`kw_only=True`, `eq=False`); identity is the id.

Clips and masks (`core/clipping.py`) are detached nodes stored in the
`clip` / `mask` fields of elements and groups, in the owner's local
coordinates, so they move (and later animate) with it. Rendering applies an
element's own clip / mask and those of its groups.

## Skeletons (`core/skeleton/`, `core/rig.py`)

- `Document.skeletons`: independent `Skeleton` values (bones, current pose,
  bindings, visibility). Immutable: commands replace the list through
  `SetProperties` on the document, so undo and drag merging come for free.
- `Bone.bind` is the rest transform relative to the parent's origin; a child
  at its parent's tip sits at `(length, 0)`. `Pose` stores offsets from the
  bind transform for some bones (animation keys too), so later edits of the
  rig carry over. `Skeleton.world_transforms(posed)` is the FK.
- The art always stays in the bind pose. A rigid `Binding(node, bone)` poses
  the node (and its subtree) with `delta = posed_world(bone) @
  inverse(bind_world(bone))`, applied at draw time: canvas items
  (`SceneSync.display`), `paint_document(display=...)`, SVG export and posed
  hit testing. Edit mode shows the rest pose; `RigState` (in the session)
  holds the mode, bone visibility and the selected bone.
- Elements and groups have a `pivot` (local rotation center), used by the
  selector and as a snap target for joints.
- Smooth bindings (`Binding.kind = SMOOTH`, optional `bones`): several bones
  bend one outline. `core/skeleton/skinning.py` (no Qt) subdivides long edges
  and weighs each point by its distance to the bones at rest (linear blend
  skinning); weights are never stored. `rig.skinned_outlines` gives the bent
  outlines in the element's local coordinates, so its transform, stroke and
  colours keep working. Design: `docs/weighted-bindings-design.md`.
- `core/skeleton/bone_ops.py` holds the Blender-style bone operations
  (extrude, duplicate, length, switch direction, subdivide, symmetrize);
  `tools/modal_input.py` the typed values and axis locks of G / R / S / E.

## Meshes (`core/mesh.py`, `core/gradient_bands.py`)

- `Element.mesh` / `Group.mesh` hold an immutable `Mesh` (a grid of control
  points over the box at rest) or `PointMesh` (points placed by hand or along
  the contour, a thin-plate spline). Both store offsets from rest; a group's
  mesh deforms everything inside it as one.
- The art is never changed: `Element.shown_outline` returns the deformed
  outline, and Apply bakes it into a path. The mesh shows in edit mode too.
  Order: mesh first, then bones (the mesh shapes a piece, the bones carry it).
- Gradients bend through a mesh by drawing them as thin flat bands
  (`gradient_bands.py`), also in SVG export.
- Commands in `mesh_cmds.py`; tools `tools/mesh_tool.py` (Shift+M) and
  `tools/contour_tool.py` (Shift+K). Design: `docs/mesh-deform-design.md`.

## Display (`core/rig.py`)

`Display` is what is shown at one moment, without touching the art: pose deltas
per node, visibility overrides, switch choices (`switches`), animated opacity /
fill / stroke (`style(element)`), mesh overrides and deformed outlines
(`deformed`, from meshes and smooth bindings). `RigState.display(doc)` builds it
for the editor and `animation_display` for any frame (export). The canvas,
painter, hit testing, PNG / SVG export and the AI previews all draw through it.
`isolated` / `outside_of` hide everything but some nodes (export "only selected").

## Animation (`core/animation.py`, `export/`)

- `Document.animations`: immutable `Animation` values (fps, length, loop,
  `close_loop`, keyframes and tracks per kind: bones `BoneKey`, visibility
  `VisibilityKey`, switches `SwitchKey`, opacity / fill / stroke
  `PropertyKey`, meshes `MeshKey`; `TRACK_FIELDS`, `Animation.tracks(kind)`).
  Bone, property and mesh tracks are curves (linear, step, ease, clamped,
  TCB) that hold their nearest key; visibility and switch keys act from their
  frame on. With `close_loop` the last keys go on to the first ones.
  `animation_cmds.py` (and `switch_cmds.py`, `mesh_cmds.py`,
  `motion_cmds.py`) replace the list through `SetProperties`.
- `core/motion.py` computes generated motions (wave, float, pulse, sway) as
  mesh or bone moves; `motion_cmds.py` keys them. `core/lipsync.py` reads
  Papagayo / Rhubarb files into switch keys.
- `RigState` (session) holds the active animation, current frame, auto-key,
  playback flag and pending (unkeyed) bone offsets. `RigState.display(doc)`
  returns a `Display` (pose deltas + visibility overrides) used by the
  canvas, rendering, SVG export and hit testing; `animation_display` gives
  the same for any frame without editor state (export).
- `pose_bone` is the one way to pose a bone: keys the active animation
  (auto-key), keeps the change pending, or edits the free skeleton pose.
- `export/sprites.py` renders frames headless (`ExportOptions`: area Page /
  Drawing / Selection / Custom, only selected, frame range and count,
  background), crops them to a common rectangle and writes images, PNG and SVG
  sequences, sprite sheets and engine files (Godot `.tres`, Unity `.meta`,
  TexturePacker JSON). `export/animated.py` writes GIF, APNG (named `.png`) and WebP with
  Pillow, with delays alternating between whole units so a file lasts what the animation
  lasts. The Export panel (`ui/panels/export_panel.py`), the CLI and the AI
  tools share them.

## AI layer and command line (`api/`, `mcp_server/`, `cli/`)

- `EditorApi` wraps one `Session`; its `@tool` methods (type hints + docstring)
  are published by `mcp_server/server.py` with async handlers, 78 tools in all.
  Refs are ids or unique names; `History.transaction` makes a call one undo step.
- Live mode: `connect_to_app` forwards calls over a same-user `QLocalSocket`
  (`api/live.py`) to `ui/live_server.py`, when Edit ▸ Allow AI Connection is on.
- `cli/main.py` (`info`, `render`, `svg`, `export`, `inspect`) reads projects
  through the same API. Design: `docs/ai-layer-design.md`.

## Commands and history (`core/commands/`)

- All document edits are `Command`s executed through `History.execute`, which
  provides undo/redo and clean-state tracking (unsaved changes).
- Primitives: `InsertNode`, `RemoveNode`, `MoveNode`, `SetProperties`;
  `CompoundCommand` groups them. Helpers build compounds for transform, delete
  and z-order.
- Continuous interactions execute one command per pointer move with the same
  `merge_key`; history merges them into one undo step until `end_merge()`.
- Commands mutate through `Document.insert_node / remove_node / move_node /
  set_properties`, which emit `Document.changed` (`DocumentChange`).
  `Document.batch()` coalesces notifications.

## Session (`core/session.py`)

`Session` = document + history + selection + editor settings + file path. The
UI holds one session; tools receive it through `ToolContext`. `EditorApi`
(`api/`) wraps one for the CLI and the MCP server, and the app's own session for
the live AI connection (`docs/ai-layer-design.md`).

## Tools (`tools/`)

- `Tool` receives `PointerEvent(pos in document coords, button, modifiers,
  pixel_size)` and `KeyEvent`. `pixel_size` (document units per screen pixel)
  lets tools use screen-space tolerances without knowing the view.
- Tools return `Overlay` descriptions (boxes, handles, rubber band); the canvas
  draws them in screen space. Tests drive tools directly with synthetic events.

## Canvas (`ui/canvas/`)

- Scene coordinates are document coordinates.
- `SceneSync` keeps one `ElementItem` per element. Items hold only the node id
  and read everything from the model when painting. Structural changes rebuild
  the items, property changes refresh only the affected ones.
- `CanvasView` handles zoom (wheel, anchored at the cursor), panning (middle
  button, Space+drag), background (checkerboard page), grid, page border and
  tool overlays, and converts Qt events into tool events.

## Themes and languages (`ui/theme.py`, `ui/theme_retro.py`, `core/i18n.py`, `ui/appearance.py`)

- A theme is a `ThemeColors` in `THEMES`. Palette and style sheet are built from it, and custom
  painting and icons read `theme.colors()` when they paint, so switching is live. A `Look` in
  `theme_retro.LOOKS` adds a font and a sheet for the shape of the controls, over the common sheet.
- `ThemeColors.highlight` (its `selection`, or the accent) goes under `accent_text`: selections,
  menu entries, the default button, checked boxes; it keeps WCAG AA (4.5). The accent itself stays
  for links, active icons and focus borders.
- A sheet that styles a combo's drop-down or a spin button must name its arrow, or Qt draws none.
  Style sheets read images only from files: `theme_retro.tinted_glyph` writes a glyph in a colour
  to the temporary folder once.
- At the first start `MainWindow._fit_side_docks` widens the side column to its widest tab, since
  clicking a tab does not widen it; translations make some panels wider.
- `tr(text)` looks up the English text in the catalog of the language (`core/i18n_data/<code>.json`)
  and falls back to it; `N_` marks module-level constants that callers pass to `tr`. `core` may use
  them, since they need no Qt. Widgets are built with their text, so a new language means a restart.
- `load_appearance` runs before `apply_theme` and before the window is built.

## Documentation window (`ui/documentation_window.py`)

Help ▸ Documentation shows the Markdown pages in `ui/resources/docs/<slug>.md`
(English) and `<code>/<slug>.md` (other languages), listed in `TOPICS`.
`tests/ui/test_documentation.py` fails when a tool, tool control, menu entry,
shortcut or panel option is missing from them, and
`tests/ui/test_documentation_translations.py` when a translation is missing or
differs in structure, links or keys.

## File format (`core/project/serializer.py`)

JSON `.chrproj` with `format`, `format_version` and the `document` tree.
Nodes are encoded generically from dataclass fields (`type` = `Node.TYPE`).
Unknown fields are ignored and missing fields use defaults; breaking changes
bump `FORMAT_VERSION` and add a migration in `_migrate`
(format 2: `_poses_to_offsets` turns format 1 absolute poses and keys into
offsets from the bind pose).

## Synfig-inspired features (all five done)

Plan and history in `docs/decisions.md`, "Synfig review".

- Clamped / TCB interpolation: **done**. `Interpolation.CLAMPED` / `TCB`
  evaluate a cubic Hermite per channel from the neighbouring keys
  (`_smooth_offset`; rotations unwrapped the shortest way; slope 0 at the
  first and last keys because the pose holds outside them).
- Switch group: **done**. `Group.switch` + `Group.active` (child id; the
  topmost child when missing). `Node.is_switched_on(active)` is the rule,
  used by `is_effectively_visible` / `is_shown` (edit mode, tools) and by
  `Display.shown` with `Display.switches` (animation overrides from
  `Animation.switch_at`), so the art never changes. Commands in
  `switch_cmds.py` key the choice in pose mode with an animation, else set
  `Group.active`.
- Lip-sync: **done**. `core/lipsync.py` reads Papagayo / Rhubarb files
  into `Cue(seconds, phoneme)`; `switch_cmds.import_lipsync` turns them
  into switch keys of the active animation through a phoneme → child
  mapping (`default_mapping` by name, edited in `ui/lipsync_dialog.py`).
- Opacity / colour tracks: **done**. `PropertyKey` tracks per node
  (`PROPERTY_KINDS`), evaluated with the same Hermite / linear code as
  bones (`animation._between`). `Display.opacity` / `fills` / `strokes`
  and `Display.style(element)` give the shown style; the painter
  (`paint_element_local(style=...)`), canvas items and SVG export use it.
  `selection_style.set_selection_style` is the single entry point for
  style edits, so it turns animatable ones into keys while animating.
- Keyframes: **done**. `Animation.keyframes` (`Keyframe`: frame, name,
  active; optional JSON key `"keyframes"`). Pure edits on `Animation`:
  `with_keyframe_moved` (retimes keys between the neighbouring active
  keyframes), `with_keyframe_duplicated`, `with_locks` (keys a track at
  the neighbouring keyframes with `sampled_key` before keying it).
  `RigState.keyframe_locks` (`KeyframeLocks`) is editor state; every
  command that keys a track calls `animation_cmds.locked` (with
  `rest_key` for tracks without keys).
- Weighted bindings: **done**, see "Skeletons" above (smooth bindings) and
  `Display.deformed`.

## Planned extensions (designed for, not implemented)

- **IK** would write rotations into a pose through `pose_bone`, so keys and
  locks work unchanged.
- **Onion skin** would draw neighbouring frames through `animation_display`.
- **Bézier easing handles** would be another `Interpolation`.
- **Mesh points following bones** (as in Spine) would weigh mesh points with
  `skinning.py` like smooth bindings weigh outline points.
