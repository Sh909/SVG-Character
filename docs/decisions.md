# Decisions and session log

Decisions agreed with the user, the Inkscape review that informed them, and a
log of work sessions. Read together with `docs/project-spec.md` (original spec)
and `CLAUDE.md` (conventions and current status).

## Decisions approved by the user (2026-10-22)

| Topic | Decision |
|---|---|
| Project root | The current folder (`SVG Character/`), not a `character-editor/` subfolder. Inkscape sources moved to `reference/inkscape/` (git-ignored). |
| Transform box | **Inkscape style**: clicking an already selected object toggles scale ↔ rotate handles. |
| Modifiers | Shift = keep proportions / snap angle to 15° (spec), instead of Inkscape's Ctrl. Ctrl = draw from center, constrain move to one axis. |
| SVG node types | Read **and** write `sodipodi:nodetypes` so node types survive round trips with Inkscape. |
| Models | `dataclasses` (not pydantic). Pydantic may be used later only for MCP tool input schemas. |
| Path parsing | Own `d` parser (no `svgelements`): character tokenizer that handles compact numbers (`1.5.5`, `10-5`) and compact arc flags (`a10 10 0 0110 10`); S/T reflect control points; arcs converted to cubics on import. |
| Booleans | ~~QPainterPath~~ → **`skia-pathops`** (approved 2026-10-23): Qt flattens curves (a union of two circles gave 260 line segments), Skia keeps cubics (8). Behind a `BooleanBackend` interface in `core/geometry/boolean.py`. |
| Path model (2026-10-23) | Segment based: `Subpath` = start point + chain of `Line`/`Quadratic`/`Cubic` + `closed` + one `NodeType` per node. Closed subpaths keep the closing segment explicit. Quadratics are preserved. |
| Path storage (2026-10-23) | `.chrproj` stores a path as `{"d": ..., "node_types": ...}` (lossless absolute `d`, Inkscape nodetypes format where closed subpaths repeat the first node). |
| Qt package | `PySide6-Essentials` instead of `PySide6` (same modules we need, avoids WebEngine and add-ons). |
| Inkscape-like UI (2026-10-24, narrowed 2026-10-25) | The UI follows Inkscape's layout, shortcuts and tool behaviour so users need no relearning, **limited to the scope below** (not an Inkscape clone). Inkscape is **reference only** (GPL): own code and own icons, nothing copied. |
| Theme (2026-10-24) | macOS-like look (`ui/theme.py`: Fusion + palette + QSS, SF Pro / Segoe UI Variable, accent #007AFF), light or dark **following the system**. |
| Order of work (2026-10-24, revised 2026-10-25) | UI shell (done) → scope cleanup (done) → the in-scope tools and commands → phase 3 (skeleton) → frames and export. Unimplemented in-scope entries are shown disabled; out-of-scope ones are removed. |
| Text model (2026-10-26) | `Text` element: baseline origin `x, y`, `text` with newline-separated lines, font family / size / weight / italic, anchor, line height (× size, default 1.25), letter spacing; one `Style` per text. Glyph outlines come from an outliner registered by `render/` (core stays Qt-free). `.chrproj` type `"text"` (no format bump). SVG: Inkscape `<text xml:space="preserve">` + `<tspan sodipodi:role="line">`; mixed tspan styles → first one + warning. Optional "Export text as paths" (preference). |
| Clip / Mask (2026-10-26) | `clip` / `mask` fields on `Element` and `Group`: a detached node (element or group) in the owner's local coordinates (follows the owner, so it works with bones). Clip = vector clip of the fill area; mask = luminance times alpha (SVG). Set uses the topmost object on each other selected object (Inkscape default); Release puts it back above its owner. SVG `<clipPath>` / `<mask>` in `<defs>`. Approved with both clip and mask. |
| Skeleton model (2026-10-26) | The pose never changes the art: bound nodes are drawn with their bone's delta (posed world times inverse bind world); no stored binding offset. Several independent skeletons per document. Edit / pose modes (Ctrl+Tab); bone tool J, pose tool O. SVG export writes what is shown; the skeleton is saved only in `.chrproj`. Bones are immutable values; commands replace `Document.skeletons`. Pivot = Inkscape `transform-center`. |
| Animation (2026-10-26) | Animations at document level (one animation can move several skeletons). Bone keys (linear / step / ease in-out, shortest rotation, held ends) and visibility keys (step) for sprite swaps. Auto-key on by default; with it off changes stay pending until K. Export: PNG sequence, sprite sheet + Godot 4 SpriteFrames `.tres`, + Unity sliced `.png.meta`, + TexturePacker JSON; frames cropped to one common rectangle. |
| Pose offsets (2026-10-26) | The free pose and bone keys store offsets from the bind pose (position and rotation added, scale multiplied), as Spine does, so editing the rig at rest carries over to every key. `.chrproj` format 2; format 1 projects are migrated on load. |
| Ungroup a bound group (2026-10-26) | Each child is bound to the group's bone (the drawing keeps moving); undo restores the group binding. Chosen by default (the user did not pick); the alternative was refusing with a message. |
| Smooth interpolation (2026-10-26) | Clamped and TCB, one interpolation per key (from it to the next key, not Synfig's separate in / out). Clamped is the default for new keys (existing keys keep theirs). TCB parameters stored as optional `"tcb"` on bone keys (no format bump). Unlike Synfig, rotation is smoothed too. |
| Switch group (2026-10-26) | A flag on `Group` (not a new node type): shows one child (`active`, by id; topmost child by default). Chosen in the Layers panel (right click) and with Object → Next / Previous Switch Child (Alt+. / Alt+,). In pose mode with an animation every change is keyed (step), like visibility keys, regardless of auto-key; otherwise it sets the group's default child. Saved only in `.chrproj` (SVG export writes inactive children hidden). No format bump. Papagayo lip-sync import comes later as its own step. |
| Lip-sync import (2026-10-26) | Papagayo `.pgo` and Rhubarb Lip Sync (`.tsv` / `.xml` / `.json`). A dialog maps each phoneme to a switch child (filled in by name, case-insensitive, rest = X = closed) or "keep previous mouth". Keys start at the current frame (editable), converted to the animation's fps; the group's keys in that range are replaced, repeated mouths are not keyed again and the animation grows to fit. Sound is ignored (out of scope). |
| Opacity / colour tracks (2026-10-26) | Opacity, flat fill and flat stroke colour per object, interpolated like bones (clamped by default; colours per sRGB channel). Group opacity is a multiplier pushed into each element (no layer compositing; overlaps show through), matching how the canvas already treats groups. In pose mode with an animation these edits are always keyed (art unchanged); gradients, "no paint" and other style fields still edit the art. No format bump (new optional JSON keys). |
| Shortcuts (2026-10-24) | Inkscape defaults (`share/keys/inkscape.xml`): P pencil, * star, F1–F9 tool keys, +/- zoom, 1/3/4/5 zoom presets, Ctrl++/Ctrl+- union/difference, H/V flip, Ctrl+[/] rotate 90°, Esc deselect. Shift (not Ctrl) still keeps proportions. |

## Scope (approved 2026-10-25)

The app makes SVG assets for video games (characters, props, UI elements) and
animates them with 2D bones (poses per frame, PNG / sprite sheet export, later
CLI and MCP). It is **not an Inkscape clone**: a feature belongs in the app
only if it helps create or animate game assets.

- **Tools – kept**: Selector, Node, Rectangle, Ellipse, Star/Polygon, Spiral,
  Pen, Pencil, Gradient, Dropper, Measure, Zoom (done); Text (for UI
  elements), Paint Bucket, Eraser, Shape Builder (to do). Bone and pose tools
  come with phase 3.
- **Tools – removed**: 3D Box, Mesh, Calligraphy, Tweak, Spray, Connector,
  LPE Tool, Pages.
- **Menu commands – kept (to do)**: Align and Distribute, Transform dialog,
  Document Properties (page size), Combine, Break Apart, Simplify, Reverse,
  Stroke to Path, Division, Cut Path, Clip / Mask, Paste In Place, Preferences,
  Rename / Duplicate Layer, Text and Font.
- **Menu commands – removed**: XML Editor, Selectors and CSS, Print, Clones,
  Filters menu, Extensions menu, Path Effects, Put on Path, Flow into Frame,
  Convert to Text.
- The UI keeps Inkscape's layout (menus, bars, tabbed docks, palette, status
  bar), trimmed to this scope; skeleton, frames and export get their own
  panels.
- **Added to the scope later, at the user's request** (each approved when it was
  built; details in the session log):
  - Bones, poses, rigid and smooth (weighted) bindings, keyframed animation with
    the Synfig features (smooth interpolation, switch groups, lip-sync,
    opacity / colour tracks, keyframes), generated motion.
  - **Mesh deformation** (Mesh and Contour Mesh tools, 2026-11-06). The removed
    Inkscape "Mesh" above is the mesh *gradient* tool, which stays out; a mesh
    deformer is a different feature.
  - The AI layer (MCP server, CLI) and the live connection to the app.
  - Export panel with GIF, APNG, WebP and SVG frames besides PNG and sprite sheets.
  - Help ▸ Documentation, eight themes and sixteen languages.
- **Inkscape gap review (2026-12-10)**: the user asked whether to add what Inkscape has and the
  app lacks. Agreed: not everything, only what improves game assets.
  - **To add (proposed, confirm the design before coding)**: Gaussian **blur** and **drop shadow**
    on elements, `docs/blur-shadow-design.md`; it is the one exception to "Filters menu removed"
    (no filter editor, no other primitives). Then **variable-width strokes**, which is the Synfig
    "width tool" candidate already listed (it must follow bones and meshes).
  - **Stay out**: mesh gradients (barely supported by browsers and engines, and they clash with
    mesh deformation; radial gradients suffice for the Memoji look), Trace Bitmap (the known
    algorithm, Potrace, is GPL and the user would rarely use it), pattern / texture fills.
  - Already present, no work: Stroke to Path (Path menu, Ctrl+Alt+C).

## Structure changes vs. the spec (approved)

- `core/events.py` – Qt-free `Signal` for document/selection notifications.
- `core/selection.py` – selection lives in core (shared with CLI/MCP), not undoable.
- `core/session.py` – document + history + selection + settings + file path.
- `core/clipboard.py` – copy/paste/duplicate logic in core.
- `render/qt_path.py` – core ↔ Qt conversions (QPainterPath, QTransform, QColor).
- `render/geometry.py` – bounding boxes and hit testing (QtGui, headless).
- `tools/shape_base.py` – shared drag-to-create behaviour for shape tools.
- Tools never import QtWidgets; they get `PointerEvent`/`KeyEvent` and a `ToolContext`.
- Geometry `Rect` renamed `BBox` to avoid clashing with the `Rect` element.
- Created later than the spec planned, sometimes elsewhere: `tools/snapping.py` (not
  `ui/canvas/`, because tools use it), `ui/panels/layers_panel.py`, `bones_panel.py`; the
  spec's `color_panel.py` became `ui/panels/properties_panel.py` (Fill and Stroke) and the
  palette.
- The spec's `animation/` package was not needed: the model is `core/animation.py`, the
  editor state `core/rig.py` (removed as an empty package on 2026-11-07).

## Inkscape review (how each feature will be approached)

- **`d` attribute** – `inkex/paths/path.py` splits with a regex per command; ours is a real tokenizer (see table above).
- **Node types** – `src/ui/tool/node-types.h`: cusp, smooth, auto, symmetric. We implement corner/smooth/symmetric; model leaves room for auto.
- **Pen** – `src/ui/tools/pen-tool.h` state machine (POINT, CONTROL, CLOSE, STOP). Click = corner node, drag = symmetric node with handles, click first node closes, Enter/Esc finish, Backspace removes last node.
- **Pencil** – `pencil-tool.cpp`: drag tolerance, then Schneider's curve fitting (`bezier_fit_cubic_r`) with zoom-dependent tolerance. We implement Schneider (Graphics Gems 1990) ourselves; tolerance in screen px.
- **Node editing** – `src/ui/tool/path-manipulator.cpp`: insert = de Casteljau split at t=0.5; delete keeps shape by refitting; `weldNodes` joins, `breakNodes` splits. We implement these as pure commands in core (refit via `fitting.py`).
- **Selector** – `src/seltrans.cpp`: scale/rotate toggle, rotation snaps 12 per π (15°). Done in phase 1.
- **Window layout** – `share/ui/toolbar-tool.ui` (tool order and groups), `toolbar-commands.ui` (commands bar), `menus.ui`, `statusbar.ui` (style indicator, layer, message, X/Y, zoom, rotation), dock = tabbed notebook, palette strip at the bottom. Reproduced with Qt widgets; icons are our own SF-Symbols-like set (`ui/resources/icons`, generated SVGs with `currentColor`, tinted by `ui/icons.py`).
- **Booleans** – Inkscape uses livarot (`src/path/path-boolop.cpp`), too heavy; we use Skia PathOps. Result identity follows `src/path/path-object-set.cpp`: union/intersection/exclusion keep the bottom object; difference subtracts the top object from each other one.

## Session log

### 2026-10-22 – Phase 1 completed (commit `21e0e01`)

- Scaffolding: uv, pyproject, ruff, pytest/pytest-qt, `.vscode/`, `.gitattributes` (LF), git repo with repo-local identity (`Angel`, user's email).
- Core, commands/history, serializer, rendering, tools, main window – see `CLAUDE.md` status.
- 63 tests passing, ruff clean. App verified visually with screenshots on Windows.
- Issues found and fixed:
  - Moving `inkscape-master` failed halfway (folder held open by a shell); content verified complete in `reference/inkscape/`, empty leftovers removed.
  - Switching to `PySide6-Essentials` broke the install until reinstalling it (`uv sync --reinstall-package pyside6-essentials --reinstall-package shiboken6`).
  - Widget tests crashed if a bare `QGuiApplication` existed first → session fixture creates pytest-qt's `QApplication`.
  - Close prompt blocked tests → `QMessageBox` auto-answered in `tests/ui/conftest.py`.
  - Qt offscreen platform segfaults at exit when the clipboard owns `QMimeData` → clipboard cleared after each UI test (the real Windows app is fine).
  - Grid barely visible on the checkerboard → lighter checker, stronger grid lines.
- User environment notes: Python 3.14.8, uv 0.12.19; the **Ruff VS Code extension is not installed** (needed for format-on-save).

### 2026-10-23 – Phase 2, steps 1–5 (uncommitted, phase in progress)

- User has not tested phase 1 yet; asked to continue with phase 2.
- Bézier segments, path model, `d` parser/writer, `Path` element, unified
  rendering through `Element.outline()` (nonzero fill rule), object to path,
  pen tool with path/line/control overlays. 124 tests, ruff clean; pen
  overlays checked on a screenshot.
- Fixed: empty paths returned a (0,0,0,0) bbox.
- The canvas does not forward right clicks to tools, so the pen finishes with
  Enter/Esc, double click or clicking the last node.
- "Run Code" (Code Runner extension) on `__main__.py` failed: it used the
  global `C:\Python314` (no PySide6). `.vscode/settings.json` now points
  `code-runner.executorMap.python` at `.venv\Scripts\python.exe`.

### 2026-10-23 – Phase 2, node tool (uncommitted)

- `fitting.py`: Schneider curve fitting (also `fit_cubic_refined`, with
  Newton reparameterization, used when deleting nodes).
- `path_edit.py`: move nodes/handles, drag segment, node types, lines/curves,
  insert, delete with refit, break, join (weld or with segment). Untouched
  subpaths keep their quadratics.
- Node tool following Inkscape (see module docstring); node controls in the
  tool bar. Node shapes: diamond = corner, square = smooth/symmetric,
  circle = auto.
- Fixed: menu shortcuts (Delete/Backspace) took keys from tools, so Backspace
  in the pen deleted the selected object. The view now handles
  `ShortcutOverride` through `Tool.wants_key`. Double clicks reach tools as
  `PointerEvent.double_click`.
- 164 tests, ruff clean; node overlays checked on a screenshot.

### 2026-10-23 – Phase 2, pencil (uncommitted)

- Pencil tool (F6; Inkscape's P is taken by the polygon tool): samples the
  drag, fits with `fit_curve` using a tolerance in screen pixels
  (`ShapeSettings.pencil_smoothing`, default 4, editable in the tool bar),
  closes when released near the start, continues a selected path when started
  on one of its end nodes (closes it when ending on the other end).
- Open pen/pencil paths get no fill (`EditorSettings.drawn_path_style`), as
  in Inkscape.
- `fit_curve` estimates end tangents from the first five samples (a noisy
  first sample used to kink the curve).
- 172 tests, ruff clean; fitted stroke checked on a screenshot.

### 2026-10-23 – Phase 2, booleans (uncommitted)

- New dependency `skia-pathops` 0.9.2 (user approved; wheels for Python 3.14
  Windows/Mac/Linux).
- `core/geometry/boolean.py` (backend + PathData conversion, TrueType-style
  `qCurveTo` handled), `core/commands/path_cmds.py` (`boolean_nodes`).
- New **Path** menu: Object to Path, Union, Difference, Intersection
  (Ctrl+*), Exclusion (Ctrl+^). Inkscape's Ctrl++ / Ctrl+- for union and
  difference clash with our zoom shortcuts, so union/difference are menu-only
  for now (asked the user).
- Groups are not valid operands yet; empty results show a status message.
- 181 tests, ruff clean.

### 2026-10-23 – Phase 2, gradients and stroke style (uncommitted)

- `Style.fill` / `Style.stroke` are paints: `Color`, `LinearGradient` or
  `RadialGradient` (stops, spread, transform; coordinates in the element's
  local space like `userSpaceOnUse`). `Style.transformed` moves gradients when
  a transform is baked into geometry. New fields `stroke_linecap`,
  `stroke_linejoin`, `stroke_miterlimit`, `fill_rule`; old files load with
  defaults (no format version bump).
- Properties panel: fill kind None/Flat/Linear/Radial, stops editor, spread,
  fill rule, cap, join, miter limit. The stroke paint is still edited as a
  flat color in the panel (gradient strokes render and are stored).
- Gradient tool (G) modelled on Inkscape's.
- User answered "OK" to the union/difference shortcut question without
  choosing; they stay menu-only (Ctrl++ / Ctrl+- remain zoom).
- 201 tests, ruff clean; gradients checked on a screenshot.

### 2026-10-23 – Phase 2, groups and layers panel (uncommitted)

- `core/commands/structure_cmds.py`: `group_nodes` (group placed where the
  topmost object was, Inkscape style), `ungroup_nodes` (group transform pushed
  into children, folded into element geometry when possible),
  `reparent_nodes` (keeps world placement; two-phase MoveNode sequence, a
  first version got interleaved selections wrong), `add_layer`,
  `delete_layer` (at least one layer stays).
- Object menu: Group (Ctrl+G), Ungroup (Ctrl+Shift+G).
- Layers panel dock: tree with topmost first, selection sync both ways,
  current layer in bold (`Selection.layer_changed`), rename, show/lock
  columns, drag & drop through `reparent_nodes`, add/delete layer.
- 219 tests, ruff clean; panel checked on a screenshot.

### 2026-10-23 – Phase 2, snapping (uncommitted)

- `tools/snapping.py` (moved from the spec's `ui/canvas/snapping.py`: tools
  must not import `ui`). `Snapper` collects targets per drag: nodes, edges,
  bbox corners/midpoints/centers, page, grid (only while visible). Point
  targets beat line targets (a first version scored them together and edges
  next to corners always won, making corners hard to hit).
- Moved objects are excluded; the node tool excludes the moving nodes and
  their segments so nodes do not stick to their own start position.
- Used by select (move, scale), shape tools, pen clicks, node and handle
  drags. Not used by pencil or gradient tool.
- View → Snapping menu (% toggles), `SnapSettings` in the session.
- 229 tests, ruff clean; indicator checked on a screenshot.

### 2026-10-23 – Phase 2, SVG import/export – phase 2 completed

- `core/svg/attributes.py` (lengths with units, transform lists, CSS colors
  incl. names/rgb()/hsl(), style declarations), `importer.py`, `exporter.py`.
- Import: Inkscape layers (nested ones → groups), implicit layer for loose
  content, viewBox + preserveAspectRatio (document size in px, viewBox scale
  goes into the layer transforms), style cascade + inheritance like inkex,
  gradients with `xlink:href` chains and both unit systems (bbox units become
  a gradient transform), `<use>` expanded into groups, warnings for the rest.
- Export: Inkscape layers, `sodipodi:nodetypes`, `sodipodi:insensitive`,
  `display:none`, gradients in `<defs>` (userSpaceOnUse), lossless numbers.
  Rect radii are written as stored (a missing one takes the other one, in SVG
  and in the model), which makes export → import lossless.
- UI: Open accepts `.svg`; Import SVG (Ctrl+I); Export SVG (Ctrl+Shift+E);
  unnamed objects show their id in the layers panel.
- Verified: export → import is lossless (test); QtSvg renders the export like
  our canvas (test); Inkscape 1.4.2 CLI renders the exports with a mean
  difference of 0.3–0.8/255 (antialiasing only); a file re-saved by Inkscape
  comes back with layers, lock, node types and quadratics intact.
- Phase 2 closed: 248 tests, ruff clean, app starts; committed.

### 2026-10-24 – Inkscape-like UI with macOS theme

- User asked for Inkscape's UI (same tools/options) with a macOS style;
  bones and frames postponed. Duplicate `inkscape-master/` at the root removed
  (identical to `reference/inkscape/inkscape-master/`).
- `ui/theme.py` (light/dark palettes + style sheet, follows
  `styleHints().colorScheme()` live), `ui/icons.py` (QIconEngine tinting SVGs
  with theme colors: normal/disabled/checked = accent), 75 own icons.
- `ui/toolbar.py`: `INKSCAPE_TOOLS` registry (24 tools, Inkscape order, groups,
  shortcuts); tool box wraps into two columns when the window is short;
  tool controls bar with selector controls (select all/deselect, rotate 90°,
  flip, z-order, X/Y/W/H with proportion lock), node buttons with icons and an
  Inkscape-style snap button (toggle + menu).
- `ui/actions.py`: Inkscape menus and commands bar; disabled placeholders for
  print, clones, paste in place, text, XML editor, align, transform, document
  properties, preferences, clip/mask, path ops, filters, extensions.
- `ui/bottom_bars.py`: palette (click fill, Shift+click stroke), style
  indicator, layer selector, editable zoom field. Docks renamed "Fill and
  Stroke" and "Layers and Objects", tabbed, without title bars.
- `ui/selection_ops.py`: selection bbox/style/rotate/flip helpers shared by the
  properties panel, the tool controls and the menus. View: zoom selection,
  zoom drawing, center page, show/hide bars.
- Qt gotcha: with a style sheet, `QAbstractSpinBox.NoButtons` collapses the
  inner line edit to 1 px; keep the buttons.
- 260 tests, ruff clean, app starts.

### 2026-10-24 – Inkscape tools, batch 1: Zoom, Dropper, Spiral, Measure

- Inkscape review: `ui/tools/zoom-tool.cpp` (click ×√2, Shift/right click out,
  rubber band zooms to area), `dropper-tool.cpp` (visible color, Shift = stroke,
  Alt = invert, drag = average in a circle; applies to the selection or the
  desktop style), `object/sp-spiral.cpp` + `spiral-tool.cpp`
  (point(t) = rad·t^exp at 2π·revo·t + arg; arg = drag angle − 2π·revo),
  `measure-tool.cpp` (length, angle, crossings with segment lengths).
- New element `Spiral` (`core/elements.py`, Inkscape's parameters; outline =
  cubic Hermite, 16 segments per turn); `.chrproj` type `"spiral"` (additive,
  no format bump); SVG export as `<path sodipodi:type="spiral">`, import back.
  Verified with Inkscape 1.4.2: re-saving keeps the parameters, and its render
  (regenerated from them) differs from ours by 0.74/255 on average.
- `ToolContext.zoom_at` / `zoom_to` (view requests), `Tool.context_click`
  (right button; only the zoom tool uses it), `OverlayLabel` / `OverlayTick`.
- `core/selection_style.py` (moved from `ui/selection_ops.py` so tools can
  set styles); `render/sample.py` (average visible color over the page color).
- Icon cursors for zoom and dropper (`_ICON_CURSORS` in `ui/canvas/view.py`).
- 279 tests, ruff clean.

### 2026-10-24 – Session end

- State: Inkscape-like UI (commit `e5d3586`) and tools batch 1 (commit
  `da95c77`) done; 279 tests, ruff clean, working tree clean.
- Open question asked to the user: what to do next among (1) Text tool,
  (2) splitting the "Fill and Stroke" panel, (3) tools batch 2. The user
  answered "you will do that" and asked to save and stop, i.e. all three are
  approved as upcoming work; the order was not chosen.

### 2026-10-25 – Scope review

- The user pointed out that some features are not needed (XML editor,
  Selectors and CSS): the app is not an Inkscape clone, it is for creating
  SVG game assets and animating them with bones. The docs were reviewed and
  the "Scope" section added; the user chose which pending tools and menu
  commands to keep, to keep the trimmed Inkscape layout, and to finish the
  in-scope tools before phase 3.
- Docs updated (CLAUDE.md, decisions.md, README.md, architecture.md).
- Scope cleanup done: `INKSCAPE_TOOLS` renamed `TOOLS` (16 tools: 3D Box,
  Mesh, Calligraphy, Tweak, Spray, Connector, LPE Tool and Pages removed);
  Print, Clones, XML Editor, Selectors and CSS, Path Effects, text on path /
  flowed text placeholders and the Filters / Extensions menus removed from
  menus and the commands bar; 13 unused icons deleted. 279 tests, ruff clean.

### 2026-10-25 – Implementing the disabled entries ("implement the icons not available yet")

- Path menu (commit `e220f09`): `core/geometry/path_ops.py` (break apart,
  `split_islands`, Bézier intersections by subdivision, `cut_subpaths`,
  `simplify` = Schneider refit between corners > 30°), `boolean.stroke_outline`
  (Skia stroker, conics → quads), commands in `path_cmds.py` (`PathOpError`
  base of `BooleanError`): Stroke to Path (fill+stroke → group "fill"/"stroke"),
  Division, Cut Path (cutter deleted, uncrossed objects unchanged), Combine
  (topmost identity), Break Apart (every subpath, Inkscape 1.4 style), Simplify
  (0.002 × selection diagonal; skipped if not fewer nodes), Reverse.
  `MainWindow.path_command` runs them. Inkscape shortcuts (Ctrl+K, Ctrl+Shift+K,
  Ctrl+L, Ctrl+/, Ctrl+Alt+/, Ctrl+Alt+C).
- Paste In Place, Rename Layer, Duplicate Layer (commit `6f5dbef`;
  `duplicate_layer`, `rename_node` in `structure_cmds.py`).
- Dialogs as hidden dock tabs (commit `3161a98`): Align and Distribute
  (`core/align.py`, `ui/panels/align_panel.py`, 18 generated icons; uses
  geometric bboxes), Transform (`ui/panels/transform_panel.py`, operations in
  `ui/selection_ops.py`), Document Properties (`ui/panels/document_panel.py`:
  size, background, grid, "Resize to Drawing or Selection" Ctrl+Shift+R with
  margin, uses the new visual bbox `geometry.node_bbox(visual=True)`).
  `_show_dock` keeps the dock width (Qt widened it to fit all tab titles).
- Started tools batch 2 (WIP commit): `OverlayRegion`/`RegionKind` (translucent
  filled overlay) in `tools/base.py` + `ui/canvas/overlays.py`;
  `path_ops.contains_point`, `fracture` (pieces keyed by the topmost operand),
  `component_at`, `region_at` (vector paint bucket). Smoke-tested, no tests or
  tools yet. 304 tests, ruff clean.
- Inkscape review done for the three tools:
  - Shape Builder (`booleans-tool.cpp`, `booleans-builder.cpp`): selection is
    fractured into pieces; drag over pieces unites them (Shift = delete);
    each release is a task; Enter (or switching to selector/node) commits:
    if any union was built only the built pieces are kept, else all remaining
    pieces; originals deleted; Esc cancels. Pieces take the style of the
    topmost source. (Inkscape also handles holes and images: skipped.)
  - Paint Bucket (`flood-tool.cpp`): Inkscape traces a bitmap; ours uses
    `region_at` on fill areas and stroke outlines (vector, exact). Result:
    new path on top of the current layer with the default fill, no stroke;
    Shift+click unions with the selection; Ctrl+click sets the clicked
    object's fill; refuse "area is not bounded" when the region touches the
    page edge. Optional grow/shrink via `stroke_outline`.
  - Eraser (`eraser-tool.cpp`): modes Delete (remove touched objects) and Cut
    (default; subtract the round-capped stroke outline of the drag, width in
    screen px; selected objects only if there is a selection; filled shapes →
    difference + `split_islands`; open/unfilled paths → `cut_subpaths` and drop
    pieces inside the eraser).

### 2026-10-26 – Tools batch 2: Shape Builder, Paint Bucket, Eraser

- Tests for the region geometry (`tests/core/test_regions.py`).
- Commands in `path_cmds.py`: `painted_areas` (world fill and stroke areas),
  `shape_builder_nodes` (pieces replace their sources, top first, like
  Division), `bucket_region` (fills and strokes of visible elements bound the
  area; empty space reaching the page edge raises "Area is not bounded"),
  `grow_region` (union/difference with a round stroke band), `erase_nodes`
  (cut or delete). `_world_outline` / `_selected_elements` made public
  (`world_outline`, `selected_elements`) since tools use them.
- Tools: `tools/shape_builder_tool.py` (`booleans`; re-fractures when the
  selection or document changes; pending steps applied on Enter or when
  leaving the tool; Ctrl+Z claimed with `wants_key` while steps exist),
  `paint_bucket_tool.py` (`paintbucket`, icon cursor "bucket"),
  `eraser_tool.py` (`eraser`, brush outline shown while hovering).
- Settings in `ShapeSettings`: `bucket_grow`, `eraser_width`, `eraser_cut`;
  tool controls: Grow/shrink by, eraser Mode + Width, Shape Builder Apply /
  Reset. 324 tests, ruff clean.
- Not done (as in the design): Shape Builder holes/images handling, bucket
  "close gaps", eraser pressure.

### 2026-10-26 – Preferences

- The user said "continue" after the proposal, taken as approval of its
  contents: snap distance, pencil smoothing, eraser width, simplify threshold,
  paste offset; saved with QSettings.
- `EditorSettings.simplify_threshold` / `paste_offset` (core);
  `ui/preferences.py` (`PREFERENCES` table with dotted attribute paths,
  `load_preferences`, `save_preferences`, `reset_preferences`; values clamped,
  invalid ones ignored); `ui/panels/preferences_panel.py` docked like the
  other dialogs, applies and saves on change, refreshes tool controls
  (`ToolControls.sync_settings`); preferences also saved on close since tool
  controls edit pencil smoothing and eraser width. Simplify (Ctrl+L) and
  Paste (Ctrl+V) read the new settings.
- Tests: `tests/conftest.py` points QSettings at a temporary INI file per
  test (they wrote to the real registry before). 328 tests, ruff clean.

### 2026-10-26 – Text tool, Text and Font

- The user approved the proposed text model and both extras (letter spacing,
  export text as paths); see the decisions table.
- `core/text.py` (`TextLayout`, `TextAnchor`, outliner registry, box
  fallback), `Text` in `core/elements.py` (folds moves and uniform scales into
  position / size), serializer decodes enums; `render/qt_text.py` (shaping at
  a 100 px reference size, cached outlines, `TextMetrics` for caret and
  click position), `qt_path.from_qpainter_path`.
- SVG import (`_text` in `importer.py`: whitespace rules, line height from a
  number / length / % or from tspan positions, flowed text and textPath
  warned) and export (`exporter.py`, `text_to_path` option).
- `tools/text_tool.py` (T): text created on the first typed character,
  one undo step per editing session (`text-edit-<id>` merge key), empty text
  deleted on finish, claims typing keys and Space with `wants_key`
  (`KeyEvent.text` added; canvas maps arrows / Home / End). Selecting a text
  and switching to T, or double-clicking it with the selector, edits it.
  Tool controls: font, size, B / I, alignment, line and letter spacing.
- `ui/panels/text_panel.py` (Ctrl+Shift+T): Apply / Set as default.
  Preferences got check boxes (`Preference.is_bool`).
- Tests: the offscreen platform has no fonts on Windows, so
  `tests/conftest.py` registers Arial (or DejaVu Sans) and the `fonts`
  fixture skips glyph tests when none exists. 352 tests, ruff clean.
- Not done: per-character styles, selecting a range of text with the mouse
  or Shift+arrows, kerning / font-variant controls.

### 2026-10-26 – Clip and Mask

- The user approved the model and asked for both clip and mask; the third
  question (each object separately or grouped) was not answered, so the
  Inkscape default (each object separately) was used.
- `core/clipping.py`: `clip_area` (own clip intersected with the groups'),
  `masks_for`, `node_area`, `all_nodes` (ids of clip subtrees are refreshed by
  `clone_with_new_ids`), `transform_properties` (when an element folds a
  transform into its geometry its clip / mask get the compensating transform;
  used by `transform_nodes`, paste and ungroup). Ungrouping a group with a
  clip or mask is refused (its children would lose it).
- Commands in `core/commands/clip_cmds.py`; Object ▸ Clip / Mask menus.
- Rendering (`render/painter.py`): clip with `setClipPath`; masks paint the
  element and each mask into images over the device rect it covers, turn
  the mask into luminance times alpha (gray over black → `Format_Alpha8`) and
  compose with `DestinationIn`. Same code for the canvas and PNG export.
  Bounding boxes and hit tests use the clipped area; the canvas refreshes all
  elements of a changed group.
- SVG: export `clipPath` (userSpaceOnUse) / `mask` in `<defs>`; import both
  unit systems, `transform` on the clip element, missing targets warned.
- 362 tests, ruff clean. `_todo()` placeholders: none left in the menus.
- Limitations: masks on groups are applied per child (approximation when
  children overlap); clips can only be edited by releasing them; mask
  region (`x/y/width/height`) is ignored.

### 2026-10-26 – Phase 3: skeleton

- Proposal approved: the pose does not modify the drawing, several
  independent skeletons, J / O / Ctrl+Tab, export what is shown.
- Step 1 (`741b686`): `core/skeleton/` model, FK, poses, bindings, project
  format (`Document.skeletons`, old files load with none), `core/rig.py`,
  `skeleton_cmds.py`.
- Step 2 (`658c150`): `RigState`; posed canvas items, PNG and SVG; bone
  diamonds (`tools/bones.py`, `OverlayBone`); Skeleton menu.
- Steps 3–4 (`825b136`): bone tool, pose tool, tool / mode switching
  (`POSE_MODE_TOOLS` in `main_window.py`), posed hit testing.
- Step 5 (`95ccc44`): pivot field, selector center handle, snap target,
  Inkscape `transform-center-x/y` (offset from the geometric bbox center,
  y up).
- Step 6 (`d1e4585`, fix `411da44`): Bones panel, Bind / Unbind actions. A
  crash was found and fixed: rebuilding the tree inside `itemChanged`
  deleted the edited item; rebuilds from tree edits are deferred.
- 392 tests, ruff clean.

### 2026-10-26 – Phase 4: animation and export

- Proposal approved: animations at document level, auto-key on by default,
  visibility keys included, export for Godot and Unity.
- Step 1 (`63fe92d`): `core/animation.py`, `animation_cmds.py`, `RigState`
  animation state, `Display` replacing the bare pose deltas in rendering,
  SVG export, canvas and hit testing; removing bones drops their tracks.
- Steps 2–3 (`193e08c`): timeline dock and view, playback (QTimer in the
  panel, `RigState.playing`), Animation menu (`,` `.` K, Auto-Key,
  Ctrl+Alt+T), Space in the pose tool, entering pose mode from anywhere
  switches to the pose tool.
- Step 4 (`431f09f`): `export/sprites.py` (probe pass for the area, exact
  common crop of the final frames, sheet packing, Godot / Unity / JSON
  writers), `render_region`, Export Animation dialog (Ctrl+Shift+X).
- Not verified inside Godot or Unity from here: the `.tres` follows the Godot
  4 text format with relative texture paths; the `.meta` follows Unity's
  TextureImporter layout (sprite rects with y from the bottom). Ask the user
  to try both.
- 414 tests, ruff clean.

### 2026-10-26 – Code review

- mypy (run once with `uvx`, not a project dependency) over all of `src/`
  and a manual review of the code written this session. Fixed:
  - Object to Path, Path menu commands, the eraser and the Shape Builder
    dropped the clip, mask and pivot of the objects they replace
    (`clipping.attachments`; extra pieces get copies with fresh ids).
  - Dragging a timeline key over other keys deleted them (the drag now
    rebuilds from the press-time animation, `Animation.with_key_moved`).
  - Shortening an animation left the current frame past its end.
  - Reparenting a bone kept its animation keys relative to the old parent
    (now converted so the bone stays put at its keys).
  - Godot `.tres` broke with quotes in animation names (escaped).
  - Widgets hid Qt methods (`size`, `x`, `y` on the text panel, properties
    panel and tool controls; renamed to `font_size`, `x_box`...).
  - The canvas refreshed each item several times per change.
- Regression tests in `tests/core/test_review_fixes.py` and the timeline
  tests. 425 tests, ruff clean.
- The user then chose: poses and bone keys become offsets from the bind
  pose (format 2, see below), and ungrouping a bound group passes the
  binding to each child.

### 2026-10-26 – Offsets from the bind pose (format 2)

- `Pose.offsets` and `BoneKey.offset` store an offset from the bone's bind
  transform (position and rotation added, scale multiplied:
  `bone.apply_offset` / `offset_from`), as Spine does: moving or aiming a
  bone at rest carries over to the free pose and every key. Commands keep
  taking local transforms (`set_pose_bone`, `set_bone_key`, `pose_bone`)
  and convert; `RigState.pending` holds offsets.
- `FORMAT_VERSION` 2; `serializer._poses_to_offsets` migrates format 1
  files (absolute poses and `"local"` keys → `"offset"`).
- Ungroup passes a bound group's binding to each child
  (`structure_cmds._pass_bindings`), so the drawing keeps following the
  bone; undo restores the group binding.
- Tests: keys follow bind edits, format 1 migration, ungroup bindings
  (`tests/core/test_review_fixes.py`). 428 tests, ruff clean.

### 2026-10-26 – Synfig review

- The user asked what SVG Character could take from Synfig. Sources cloned
  in `reference/synfig/` (git-ignored, GPL: reference only, never copy).
- Recommended, in this order (each needs a design approved by the user
  before coding; none is approved yet):
  1. **Clamped and TCB interpolation** (`synfig/interpolation.h`,
     `waypoint.h`: tension / continuity / bias, in / out per waypoint).
     Open: clamped only or also TCB; separate in / out interpolation.
  2. **Switch group** (`synfig/layers/layer_switch.*`): one visible child
     chosen by an animatable name (mouths, hands, eyes). Follow-up:
     Papagayo `.pgo` lip-sync import (`valuenode_animatedfile.cpp`,
     `listimporter.cpp`). Open: new node type or `Group` flag; UI.
  3. **Opacity and fill / stroke colour tracks** (Synfig animates any
     parameter, `valuenode_animated`); path-shape keys (morphing) later.
     Open: storage in `Animation`, auto-key on property edits, timeline rows.
  4. **Keyframes with lock past / future** (`synfig/keyframe.*`,
     `synfig-studio/src/gui/workarea.h`): named animation-wide marks,
     retime by dragging, locks key the neighbouring keyframes. Open:
     format change, default lock state.
  5. **Weighted bindings / deformation** (`synfig/bone.*` widths,
     `valuenode_boneinfluence.*`, `boneweightpair.h`,
     `layers/layer_skeletondeformation.*`, `layer_meshtransform.*`): own
     phase with a design doc first (data model, weights, per-frame deformed
     geometry for canvas / render / SVG / hit testing, format bump).
- Later candidates, one proposal at a time: dynamic bones baked into keys
  (`valuenode_dynamic.*`), time offset / speed per group
  (`layer_pastecanvas` `time_offset` / `time_dilation`, `layer_timeloop`),
  Lottie export (`synfig-studio/plugins/lottie-exporter`), width tool
  (`widthpoint.*`, `states/state_width.*`), onion skin
  (`synfig-studio/src/gui/canvasview.cpp`).
- Not taken from Synfig (out of scope): the general linkable value-node
  system, fractals, distortions, motion blur, stroboscope, particles,
  sound layers, brush / sketch tools.

### 2026-10-26 – Synfig feature 1: smooth interpolation

- Synfig reviewed: `valuenode_animatedinterface.cpp` builds Hermite curves
  between waypoints; TCB tangents from tension / continuity / bias,
  clamped tangents flatten at extremes; in / out interpolation per waypoint;
  angles are excluded from TCB / clamped there.
- The user chose: clamped and TCB, one interpolation per key, clamped by
  default.
- `core/animation.py`: `Interpolation.CLAMPED` / `TCB`, `SMOOTH`,
  `DEFAULT_INTERPOLATION`, `BoneKey.tension` / `continuity` / `bias`
  (`"tcb"` in JSON when not zero), `_smooth_offset` (cubic Hermite per
  channel, own implementation: Steffen's monotone slope for clamped,
  Kochanek-Bartels for TCB with frame-spacing aware slopes; slope 0 at the
  track's first and last keys; a non-smooth key after a smooth one is
  reached with the previous key's curve).
- `animation_cmds.set_key_tcb`; re-keying keeps a key's interpolation and
  TCB values (`replace`). Timeline: menu entries (checked current), "TCB
  Settings…" dialog (`TcbDialog`), rounded-square key marker (dot = TCB).
- 432 tests, ruff clean.

### 2026-10-26 – Synfig feature 2: Switch group

- Synfig reviewed: `layers/layer_switch.cpp` is a paste-canvas group with an
  animatable "active layer name" (or depth when the name is empty); only
  that sublayer renders; clicks select the switch (children lock).
- The user chose: flag on Group, Layers panel + menu / shortcuts, always key
  in pose mode with an animation, lip-sync later.
- Model: `Group.switch`, `Group.active`, `Group.active_child_id(override)`,
  `Node.is_switched_on(active)` and `Node.is_shown()`
  (`is_effectively_visible` and the painter's no-display path use them, so
  edit mode and tools such as snapping, eraser or node editing skip hidden
  children).
- Animation: `SwitchKey(frame, child)`, `switch_tracks` (JSON
  `"switches"`), `switch_at`; track handling generalized with
  `TRACK_FIELDS`, `Animation.tracks(kind)`, `with_key`, `without_key`
  (`delete_key` and `with_key_moved` use them). `Display.switches`
  (`RigState.display`, `animation_display`).
- `core/commands/switch_cmds.py`: `set_switch`, `show_in_switch`,
  `step_switch` (Layers panel order, wraps), `switch_of`.
- UI: Object → Switch Group / Next / Previous Switch Child (Alt+. / Alt+,;
  a selected child is replaced by the newly shown one), Layers panel
  context menu and greyed inactive children (stored child, not the
  animated one), timeline "⇄" rows with tooltips naming the shown child.
- Note: entering pose mode clears the object selection (existing
  behaviour), so in pose mode switch groups are picked in the Layers panel.
- 437 tests, ruff clean.

### 2026-10-26 – Lip-sync import

- Synfig reviewed: `valuenodes/valuenode_animatedfile.cpp` parses Papagayo
  `.pgo` (rest at each word end and before the first phoneme), TSV and
  Rhubarb XML into time → name and shows the sublayer with that name.
- The user chose: Papagayo + Rhubarb, a mapping table dialog, keys from the
  current frame.
- `core/lipsync.py` (own parsers: `parse_pgo`, `parse_rhubarb_tsv` / `_xml`
  / `_json`, `read_lipsync` by extension, `default_mapping`),
  `switch_cmds.import_lipsync`, `ui/lipsync_dialog.py` (`LipSyncDialog`),
  Animation → Import Lip-sync… (needs a selected switch group or child and
  an active animation; enters pose mode afterwards).
- 442 tests, ruff clean.

### 2026-10-26 – Synfig feature 3: opacity and colour tracks

- Synfig reviewed: any parameter can be animated (`valuenode_animated`),
  colours channel by channel.
- The user chose: group opacity as a per-element multiplier, always key in
  pose mode with an animation, clamped by default.
- `core/animation.py`: `PropertyKey` (float or `Color`, interpolation, TCB),
  `opacity_tracks` / `fill_tracks` / `stroke_tracks`, `PROPERTY_KINDS`,
  `INTERPOLATED_KINDS`, `property_at`; track handling fully generic
  (`TRACK_FIELDS`, JSON keys, `with_key` / `without_key`, frame moves);
  bones and properties share `_between` / `_smooth` (bone rotations
  unwrapped first).
- `rig.Display`: `opacity`, `fills`, `strokes`, `style(element, inherited)`.
  Painter, canvas items and SVG export draw the displayed style.
- Commands: `key_properties`; `set_key_interpolation` / `set_key_tcb` take
  a `kind`. `selection_style.set_selection_style` keys animatable edits
  while animating; `shown_style` feeds the properties panel and the style
  indicator (refreshed on rig changes).
- Timeline: "◐ name · property" rows with the interpolation menu and TCB
  settings.
- 448 tests, ruff clean.

### 2026-10-27 – AI connection review

- The user asked whether the architecture suits an AI (Claude or other)
  connecting to create assets. Answer: yes, keep it; no rewrite. Strong
  points: Qt-free `core/`, `Session` as the single entry point, every edit
  a `Command` in `History` (AI edits are undoable and show in the UI),
  stable node ids, immutable skeletons / animations, JSON `.chrproj`,
  headless rendering (the AI can look at a PNG preview).
- Missing (`cli/` and `mcp_server/` are empty): a high-level, JSON-schema
  API for an AI (create shape, set style, add bone, bind, pose, key,
  export; names as well as ids), a compact text summary of the document,
  PNG previews, and the connection mode (headless on files first; live in
  the running app later, marshalling calls to the Qt main thread).
- AIs draw complex art poorly from coordinates whatever the architecture;
  the value is in structure, rigging, animation, batch edits and export.
- The user said to finish Synfig feature 4 first and add the MCP layer
  afterwards.

### 2026-10-27 – Synfig feature 4: keyframes with lock past / future

- Synfig reviewed: `synfig/keyframe.h` (time + description + active flag,
  no values), `synfigapp/actions/keyframeset.cpp` (moving an active
  keyframe scales the waypoints between the previous and next keyframes),
  `waypointsetsmart.cpp` (with `MODE_ANIMATE_PAST` / `FUTURE`, both on by
  default in `canvasinterface.cpp`, adding a waypoint first adds one at the
  previous / next keyframe with the old value), `keyframeduplicate.cpp`,
  `keyframeremove.cpp` (removes the waypoints at its time too).
- The user chose: retime (scale) keys when dragging, both locks on by
  default, locks saved as an app setting (not in the document), plus
  names, active flag, duplicate and jumps.
- Decisions taken on the way: deleting a keyframe offers "Delete Keyframe"
  (mark only) and "Delete Keyframe and Its Keys" (Synfig's behaviour).
  Without a previous active keyframe, frame 0 is the fixed anchor; after
  the last keyframe keys shift (the animation grows). A keyframe cannot be
  dragged past another one. Keys squeezed onto one frame keep the moved
  key, then an unmoved one, then the later one. Rounding: .5 rounds up.
  Lip-sync import ignores the locks. `[` / `]` jump between keyframes
  (Synfig's keys; unused here, Inkscape uses them to rotate).
- `core/animation.py`: `Keyframe`, `KeyframeLocks` / `NO_LOCKS`,
  `Animation.keyframes`, `sampled_key`, `keyframe_at`,
  `neighbour_keyframes`, `with_keyframe` / `without_keyframe`,
  `with_locks`, `keyframe_range`, `with_keyframe_moved`,
  `with_keyframe_duplicated`. No format bump (optional `"keyframes"`).
- `RigState.keyframe_locks` / `set_keyframe_locks`. `animation_cmds`:
  `rest_key`, `locked`, `add_keyframe`, `set_keyframe`, `remove_keyframe`,
  `move_keyframe`, `duplicate_keyframe`; `set_bone_key`,
  `set_visibility_key`, `key_properties` take `locks`; `pose_bone`,
  `key_bones`, switch keys and style keying pass the rig's locks.
- Timeline: ruler triangles + dashed lines, drag (one undo step), double
  click rename, right-click menus, "+ Keyframe", "Lock ◀" / "Lock ▶"
  (`QSettings` `animation/keyframe_lock_*`). Animation menu: Add Keyframe,
  Previous / Next Keyframe, Lock Past / Future Keyframe.
- Fixed on the way: initialising the lock actions fired their signal and
  turned the future lock off (now synced with signals blocked).
- `test_playback_loops_and_stops` is timing sensitive (waits to see frame
  2 at 120 fps); it failed once on a busy machine and passed on reruns.
- 462 tests, ruff clean.

### 2026-10-27 – Bone links, selecting bones with objects, pose handles

- User requests: show where an unconnected bone hangs from (Blender's
  relationship line); select bones and objects together for Bind to Bone;
  a visual rotate indicator on the selected bone in pose mode.
- The user chose: Selector + Shift (click a bone = only that bone,
  Shift+click toggles bones / objects, an object click or rubber band
  without Shift deselects the bone, Esc clears both) with Ctrl+P for Bind
  to Bone (free: Print was removed); the selector's rotate arrow past the
  bone's tip, plus a four-way move arrow on a root bone's origin.
- `tools/bones.bone_overlays` adds `OverlayBoneLink` (child origin → parent
  tip, when farther than `LINK_MIN_DISTANCE`), drawn dashed under the
  bones. `HandleKind.MOVE` (four-way arrow). `PoseTool.handle_at` /
  `overlays`: handles 14 px past the tip (rotate) and on the root origin
  (move), draggable, red when hovered. `SelectTool` picks bones with
  `bone_at` (bones win over art under them) and highlights the hovered one.
- The user asked what the Shape Builder is for (answered in chat: Inkscape
  1.3's tool to build shapes from the regions where selected shapes
  overlap).
- 465 tests, ruff clean.

### 2026-10-27 – Bone tool: G / R and the bone menu

- User requests: in the bone tool, G moves the bone and, with snapping on,
  its head sticks to another bone's tail; R offers rotating around the
  head or the tail; right click a bone for options such as unparenting
  (then the dashed link is gone).
- The user chose: snapping the head onto a tail and confirming makes the
  bone a connected child of that bone (position only when that bone is in
  another skeleton); menu with Clear Parent, Connect to Parent, Set
  Parent, Rename / Delete (plus Move and Rotate).
- Tools cannot use QtWidgets, so `ToolContext` got `show_menu`
  (`MenuItem` / `SEPARATOR` in `tools/base.py`, built as a `QMenu` at the
  pointer by `MainWindow._show_tool_menu`) and `ask_text`
  (`QInputDialog`).
- `skeleton_cmds.connect_bone` (reparent if needed, rekey animations, head
  on the parent's tip, direction kept). `SnapKind.BONE_TIP`.
- `BoneTool`: modal "grab" / "rotate" driven by hover moves (no button
  held); the confirming press's release is ignored; Esc / right click
  undo the merged edits. G / R are claimed only with a bone selected and
  no modifiers (otherwise they stay the gradient / rectangle shortcuts).
  A grabbed bone's own children are no snap targets.
- 470 tests, ruff clean.

### 2026-11-06 – AI layer: MCP server and CLI (headless)

- The user chose: headless first and live later, all the tools, `mcp` as a
  normal dependency. They also said to carry on rather than fix anything from
  manual testing first. Design and findings: `docs/ai-layer-design.md`.
- `chareditor/api/`: `EditorApi` (62 tools, marked `@tool`, in `project_tools`,
  `art_tools`, `rig_tools`, `animation_tools`, `editor`), refs by id or unique
  name, `summary.py`. `mcp_server/server.py` publishes them with async handlers;
  `cli/main.py` has `info`, `render`, `svg`, `export`.
- New in existing code: `History.transaction` (one undo step, rollback on
  error), `render/bones.py` (bones in previews), and the native Qt platform on
  Windows in `ensure_gui_application` (offscreen has no fonts there).
- Not done: registering the server in the user's Claude config (a command is in
  the README).

### 2026-11-06 – AI layer: live mode

- The user said to continue without testing the headless mode first, so a real
  AI client has not used either mode yet.
- Implemented with a same-user `QLocalServer` instead of the approved plan's
  loopback port with a token: no port, no token, no thread marshalling, and one
  server registration for both modes. Details: "Live mode" in
  `docs/ai-layer-design.md`. `api/live.py` (wire format, blocking client),
  `ui/live_server.py`, `Router` in `mcp_server/server.py`, Edit ▸ Allow AI
  Connection (off by default), `show_in_app`.

### 2026-11-06 – Testing the running app, and fixes

- The user asked to open the app, test it and fix what was found. A real window
  was driven with real events: every menu entry in 15 states (with undo / redo
  compared to the serialized document) and random mouse and keyboard sessions.
  Regressions: `tests/ui/test_qa_regressions.py`.
- Fixed: `_from_skia` choked on contours with no on-curve point, which skia writes
  for circles (paint bucket failed with any circle in the document; stroke to path
  failed on one). `_show_dock` counted the timeline when keeping the dock width, so
  opening a panel from the menu squeezed the canvas to almost nothing. The pose tool
  stayed active and kept posing after leaving pose mode from outside (open, new,
  `show_in_app`). Unreadable project files raised past the app and the CLI
  (`document_from_dict` now reports them all as `ProjectFormatError`; non-string
  values in text fields are read as text, non-finite numbers refused).
- Small screens: the timeline controls are in two rows (minimum window width 1513 →
  811 px), the timeline shows at least 5 rows, all panels scroll, the tool box uses as
  many columns as it needs (up to 4) and dock tabs keep their full titles.
- AI tools: `@tool` refuses NaN and infinity; `EditorApi.call` checks argument types
  with pydantic because calls in a `batch` skip the MCP schema; `StyleSpec` and
  `BoneOffset` forbid unknown fields (a typo like `rotaton` silently keyed the rest
  pose); too large images raise `ImageTooBigError`.

### 2026-11-06 – Two decisions: step keys and arrow keys

- The user approved both recommendations.
- Visibility and switch keys act from their frame on: before the first one the object
  shows as the art stores it (`_held` returns None, `sampled_key` too). Before, the
  first key also ruled the frames before it, so animations saved earlier look different
  there, on purpose and with no migration. Bone and property tracks are curves and
  still hold their nearest key. Duplicating a keyframe before the first key now keys
  what it shows (`rest_key`), so closing a loop works; the locks already did this.
- Arrow keys move the selection with the Selector, as in Inkscape (`select-tool.cpp`,
  reimplemented): step 2 (`EditorSettings.arrow_step`, in Preferences), Shift ten
  times, Alt one screen pixel (`ToolContext.pixel_size`), locked objects stay. Presses
  in a row on one selection are one undo step (`merge_key` with the ids). The node tool
  does not move nodes with arrows, unlike Inkscape.

### 2026-11-06 – The AI layer tried by real AI clients

- The user asked to leave the Godot check for the end, try the AI layer and go on with
  weighted bindings. An independent Claude (`claude -p`, Sonnet, only the editor's
  tools, temporary MCP config; the user's Claude config is untouched) was given requests
  like a user's. Headless: built, rigged, animated and exported a robot, 13 turns,
  $0.28. Live on a real window: added a hat and a nod, 6 turns, $0.16, no errors, one
  Ctrl+Z undid it all.
- What it showed: the first run left a jump in its loop and reported none, having looked
  at 3 of 12 frames. So there is a new tool, `render_animation` (frames side by side,
  always with the first and last), and the instructions ask to look before claiming.
  `set_node` wrongly said a pivot is what a posed object turns around; posing never uses
  it. `create_animation` now spells out frame numbers and that loops do not interpolate.
- Reported and not done: a loop cannot interpolate from its last key back to the first,
  so a smooth loop repeats a frame; no moving preview from `show_in_app`.

### 2026-11-06 – Synfig feature 5: weighted bindings

- The user approved `docs/weighted-bindings-design.md`: automatic weights first, and every
  bone of the skeleton by default.
- `core/skeleton/skinning.py` (weights by distance at rest, subdivision, linear blend, no
  Qt), `Binding.kind = SMOOTH` and `bones`, `bind_nodes_smooth`, `rig.skinned_outlines`,
  `Display.deformed` (outlines in the element's LOCAL coordinates, so its transform, stroke
  and colours keep working), painter, canvas items, hit testing, SVG export. Skeleton ▸ Bind
  Smooth to Skeleton (Ctrl+Alt+P), Bones panel, AI tool `bind_smooth`. No format bump: the
  fields are additive.
- Checked: a real window (a tentacle over four bones, an arm with a rigid hand), eight
  deliberate breaks all caught by tests, and an independent Claude that made a one-shape
  snake with a travelling wave, no tool errors, 11 turns, $0.32.
- Limits: sharp bends past about 120 degrees pinch; gradients, clips and masks do not bend;
  stroke width is constant; a part can be pulled by a nearby limb's bones unless `bones`
  limits them (no UI for that yet, only the AI tool); no manual weights.

### 2026-11-06 – Panels, gradient stops, Blender bones, Mesh tool

- The user asked for six things after trying the app, and chose every recommended option:
  panels that close, room for the arrow of Enable Snapping, gradient stops on the canvas in the
  style of Inkscape, more Blender-style bone operations (edit, pose and typed values, not
  selecting several bones), a timeline that can change height, and a mesh deformation tool
  for lasting deformation or animation, whose stroke follows the deformed edge.
- Causes found: the separator was 1 px, the theme hid the dock close icon, the title bars
  were blanked, the gradient panel snapped back silently with nothing selected and lost the
  stops between linear and radial, and opening an open panel narrowed it.
- Scope: `CLAUDE.md` kept Inkscape's mesh out. It now says mesh *gradients*: a mesh deformer is
  a different feature, and the user asked for it. Design: `docs/mesh-deform-design.md`.
- Checked: real windows with real keys and mouse, the menu sweep and random sessions with the
  new tool, eleven deliberate breaks of the mesh (two got through, and the tests were
  strengthened until they were caught), and an independent Claude that made a waving flag.
- Mesh points following bones with weights (as in Spine), and selecting several bones, are left
  for later, as the user chose.

### 2026-11-06 – Object menu and gradients through meshes

- The user asked for a right-click menu with Group and Ungroup, a mesh deforming grouped objects
  as one (it already did; now there is a test of the whole flow), and meshes bending gradients.
- Found by the tests: Qt does not smooth clip paths, and Qt keeps only one of two gradient stops
  at one offset, so hard stops were always drawn as a blend, mesh or not. Fixed in
  `make_brush_for`.

### 2026-11-06 – Contour mesh and Export panel

- Contour mesh: done and checked. Design in `docs/mesh-deform-design.md`.
- Export: the user chose Pillow as a dependency, a frame range plus a number of images, and one
  dockable panel like Inkscape's that replaces Export SVG and the Export Animation dialog.
  Inkscape's `export-single.cpp` was the model for the areas and "hide all except selected".
- Formats added beyond the GIF and frames the user named: APNG and WebP (full transparency, which
  GIF lacks) and SVG frames.
- Found: libwebp's animated encoder crops frames and can leave the alpha flag off, so some readers
  paint the clear canvas black; `animated._mark_alpha` sets it.
- Found by looking at the panel in a real window, not by its tests: wider than its dock, with
  buttons and fields cut off, and an animation's fitted area showing zeros.
- Found by an independent Claude that made a floating ghost and exported it: spreading images
  over a loop kept the last frame, which nearly repeats the first, so the loop stuttered. A loop
  now leaves out the end of the range and one that plays once keeps both ends. Also dithered
  GIFs, which came out in stripes, and export_sprites reports the frames it used.
- Checked: real windows, 22 deliberate breaks of the export (one got through and got a test), the
  menu sweep, random sessions, and 180 random combinations in the panel's real controls.

### 2026-11-06 – Motion generators, closed loops, smaller SVG

- That AI's wishes, and the user said to add them all: generators of motion, relative moves on mesh
  keys, a loop whose last key goes on to its first, and tools to look into an exported file.
- Choices made without asking, as defaults the user can overrule: `close_loop` is off unless asked
  for, so existing projects play as before, but a generated motion over a whole loop turns it on.
  Directions are angles on the page. Generate Motion keys every 2 frames by default.
- `_closed` copies two keys to each side, not one: a curve's slope at a key needs its neighbours
  and the outermost keys get none, which a test caught as a flat spot at the join.
- SVG: from about 400 KB to 80 KB a shape. Reimporting showed hairlines between bands, in any
  viewer that ignores crispEdges, so opaque bands got a thin outline of their colour.
- Checked: real window, 16 deliberate breaks (two got through and got tests), and an independent
  Claude that made a ghost, a flag and a plant in one batch, with no point worked out by hand.
- Fixed from its report: GIF delays alternate so the total keeps the duration (12 x 170 ms made
  2.04 s of 2 s), a sway curves instead of leaning, `export_svg` with `only` fits like `export_png`,
  `get_animation` narrows by track and frame (a motion's keys came to 105 000 characters) and shows
  `close_loop`.
- Asked for by that AI, not done: comparing frames with numbers, choosing the exact export file
  name (a scene's animation named alike gives `escena_escena.gif`), and real SVG gradients when a
  mesh leaves one straight. For the user to decide.

### 2026-11-06 – Documentation window

- Help ▸ Documentation (`ui/documentation_window.py`, commit `00c5cbc`): a window of its own
  with a list of topics, search and history over 35 Markdown pages in `ui/resources/docs` on
  every tool, panel, menu, guide and shortcut, listed in `TOPICS`.
- `tests/ui/test_documentation.py` fails when a tool, tool control, menu entry, shortcut or
  panel option is missing from the pages, so a new one cannot be forgotten. The README was
  brought up to date at the same time.
- Later translated into the fifteen other languages (see "Themes and languages").

### 2026-11-06 – Timeline keys

- The user chose: Space plays, Left and Right go to keyframes, Ctrl+Left and Ctrl+Right to frames.
  They replace `,` `.` `[` `]`, which are free now.
- Who wins, following the rule the app already had (a tool or field in use claims its keys): the
  Selector with objects selected, a mesh tool with points selected and a text being typed keep the
  plain arrows, and number and text fields their keys. Ctrl+arrows reach the timeline from any
  tool but a text being typed. Nothing changes the frame during a drag or a modal G / R / S / E.
- Space keeps panning: a tap plays when it is let go, and a drag while it is held pans.
- With focus in a list such as Layers, Left and Right go to the timeline, not to collapsing items.

### 2026-11-06 – Themes and languages

- English text is its own key; a language is a JSON catalog, and a missing key falls back to English.
- Changing language restarts the app, because widgets are built with their text. The theme is live.
- Asian menus use the `Name(&F)` mnemonic form. Keys and commands stay in English inside the
  translated pages (`Ctrl+S`, `Left`, `Space`), as the app shows them.
- Translations were written by Claude and checked by tests against the catalogs and the real window,
  **not reviewed by native speakers**: wording may be unnatural, and is the first thing to review.
- Four more themes after the first four, as the user asked: in the manner of Windows 95, XP, 7 and
  macOS Big Sur. Own style sheets and glyphs, no artwork of those systems. Only the app's inside
  changes: the window frame is the system's. Their names are not translated.
- Found on the way: marking texts had dropped an `else:` in the documentation search, so it always
  said "Nothing found"; an AST comparison of all sources before and after showed no other lost
  control flow. The dock chrome timer could fire on a deleted window.
- At the user's request the old test suite was not re-run for this work: only the new tests and the
  dock tests, whose code changed. Run `uv run pytest` before relying on the whole.

### 2026-11-07 – Themes, languages, Export panel and meshes tried in real windows

- The user asked to go through themes, languages, the Export panel and meshes. Driven with scripts
  in real (native) windows, with their own QSettings organization so the user's settings stay
  untouched: screenshots of every theme (window, menu, Preferences, Export, dialogs), every
  language through every tool and panel, every export format through the panel's real controls,
  and the Mesh / Contour Mesh tools with real mouse and key events.
- Fixed:
  - No theme marked a checked `QPushButton`, so the export area chosen (Page / Drawing /
    Selection / Custom) looked like the others. `QPushButton:checked` in the common sheet and in
    each desktop look.
  - The four flat themes styled the combo drop-down and the spin buttons without an arrow, so Qt
    drew none: combos looked like text fields. Arrows now come from the theme glyphs tinted with
    `secondary_text` (`theme_retro.tinted_glyph`, copies in the temporary folder, because style
    sheets only read image files).
  - Unchecked boxes were nearly invisible in the flat themes and in XP / 7 / Big Sur (Fusion's
    box): bordered indicators, accent fill with a check when checked.
  - Windows XP's default button cut its text ("Senerate", "ɔK"): the 2 px border now takes the
    padding's room.
  - At the first start the side panels kept the 260 px minimum, and in ten languages Fill and
    Stroke hid behind a horizontal scroll bar; clicking a tab shows another panel without
    widening the column. `MainWindow._fit_side_docks` fits the column to the widest tab.
  - Restarting to change language now reopens the project file (`relaunch(path)`).
- Checked and fine: every export format from the panel (files, frame counts, GIF timing, Godot /
  Unity / JSON data), the animated GIF frames, menus and dialogs in every theme, translated
  windows (German, Greek, Japanese, Korean looked at), the mesh flow (grid, drag, nudge, undo /
  redo, Apply refusing a bent gradient with a clear message, contour points, Apply to a path,
  keying in pose mode).
- Then changed, as the user chose:
  - White text on the accent was below WCAG's 4.5 in Dark (3.65), Light / Big Sur (4.02) and
    Windows 7 (4.26). A slightly darker `ThemeColors.selection` (`highlight`) now goes under
    `accent_text` (selections, highlighted menu entries, the default button, checked boxes); the
    accent stays for links, active tool icons and focus borders, which in Dark would lose
    contrast against the dark background if it were darker (links 4.66 → 3.68).
  - APNG files are written as `.png` (an APNG is a PNG that animates; many viewers and engines do
    not open `.apng`). An APNG and a sheet exported to the same folder share the name
    `<base>_<animation>.png`, so the second overwrites the first.
  - WebP and APNG delays alternate between whole milliseconds like GIF's hundredths
    (`animated.frame_delays_ms`): 24 frames at 12 fps last 2 s, not 1.992 s.
- Still noted: disabled text in Light is faint (1.83 against the window).
- Documentation: the help pages Export (APNG named `.png`, one folder each with a sheet) and
  Preferences (the restart reopens the project) in all 16 languages, README and
  `architecture.md` updated.
- Tests: `test_appearance.py` (glyphs and arrows in every theme, a checked push button and an
  unchecked box seen in pixels, side panels fit at first start in every language, restart
  reopens the project). They fail on the old code. Whole suite: 1894 passed after the changes below.

### 2026-12-10 – Owl mascot, Inkscape gap review

- The user is planning a paid 2D science puzzle game for the App Store (maths, physics,
  chemistry: gravity and moving-piece puzzles). Its mascot is **Athena's owl**, blue and
  Memoji-like: `examples/puzzles/owl.py` (10 bones: root, body, head, gaze, brows, tufts, wings),
  `examples/puzzles/owl_animations.py` (idle, think, celebrate, oops), spec in
  `docs/owl-style.md`. Written in a cloud session whose Linux VM had no network to install
  PySide6, so it was previewed with a stand-in renderer only, **never run in the editor**.
- The user asked for an Inkscape plugin: there is no Inkscape connector. Advised the app's own
  MCP server in Claude Desktop (`claude_desktop_config.json`, `mcpServers.chareditor`:
  `uv --directory <repo> run chareditor-mcp`) plus Edit ▸ Allow AI Connection.
- Inkscape gap review: see the new bullet at the end of "Scope".

### 2026-12-10 – Release readiness review

Checked whether others can build the releases on Windows, Linux and macOS, and fixed:
- Licence: MIT (`LICENSE`, `license` in `pyproject.toml`). Qt and PySide6 are LGPLv3 and their
  wheels carry no licence text: `packaging/licenses/` holds LGPL-3.0 and GPL-3.0 (from gnu.org),
  `packaging/THIRD-PARTY-NOTICES.txt` lists every bundled component; `build.py` gathers them with
  the Python and wheel licences into `build/licenses`, which goes into every release (inside the
  bundle as data, and next to the binary in the Windows `.zip` and Linux `.tar.gz`). The Windows
  release is now a `.zip` so the licences go with the `.exe`. About shows the licence.
- macOS: `LSMinimumSystemVersion` 14.0, as the PySide6 6.12 wheels require (was 12.0).
- Linux: the spec dropped everything under `/usr/lib`, `libpython` included, so a build with a
  distro's Python could not start; `libpython` is now kept and `build.py` warns about a distro
  Python (it ties the binary to that glibc). `build-linux-wsl.sh` runs on native Linux too and
  uses `.python-version` (it forced 3.12).
- Windows on ARM cannot `uv sync` (no skia-pathops wheel); documented, the x64 build runs there.
- `.github/workflows/release.yml`: lint, tests and builds on Windows, Linux and macOS arm64 for
  `v*` tags or by hand. Not run yet (no remote): check its first run.

### 2026-12-10 – Ready for GitHub

- The user chose to publish everything, the fitness characters and the owl included, under the
  MIT licence. Personal paths of the user's Mac were removed from the docs; outputs the user
  keeps outside the repository are described, not linked.
- The public repository starts from a fresh single commit; the earlier 91-commit history stays
  only in the local branch `history-backup` (never push it: push `main` alone).

### Next session – start here

**Latest (2026-12-10), read this first:**

1. Run `uv run python examples/puzzles/owl_animations.py` and look at the previews in
   `examples/puzzles/owl/` with the user. Check the parts the stand-in renderer could not:
   bone `x` / `y` offsets (`root`, `gaze`, `brow_*`, in the parent's space), wing and brow
   rotation signs, the eye covers hiding the eyes, and that the exports are not cropped
   during the celebrate jump. Fix and update `docs/owl-style.md`.
2. Then, in this order, asking the user before each: **onion skin**, **IK** (both already
   proposed below), **blur and drop shadow** (`docs/blur-shadow-design.md`: go through the
   design with the user first), **variable-width strokes** (Synfig width tool).
3. Next game assets after the owl (ask first): atoms with faces (H, O, C) for a molecule puzzle,
   and gravity puzzle pieces (ball, ramp, spring, block, goal).

**Latest (2026-11-19, later):** all 75 exercises also exist with the Memoji-like character on an
athletic body (`memoji_fitness.py`), as APNGs and `.chrproj` projects in the
user's `Memoji` output folder (outside the repository); checked frame by frame by
`build_all.py --check` and reviewed by eye. The flat set in the parent folder was built before
the solver fixes (joint easing, pelvis, shoe contact): rebuild it with `--style flat` if the user
wants it too (its short cartoon arms leave some grips short; `--check` lists them).

**Latest (2026-11-19):** the 75 exercise animations from the user's screenshots
(kept outside the repository) are done in the flat style, as transparent APNGs in the
user's output folder (one per type, left / right as one), built by
`examples/fitness/build_all.py` with a new side-view character and pose solver; see the last
section of `docs/character-style.md`. The user has not reviewed them yet: ask which ones to redo.

**Where we stopped (2026-11-18), read this first:** work moved to a Mac (Apple silicon) and to
an **exercise character for the user's iOS fitness app**.

- The app runs from source on macOS (`uv` in `~/.local/bin`), and `packaging/build.py` makes a
  macOS `.app` (zipped; ad-hoc signed, not notarized). Not done yet: opening a `.chrproj` by
  double-click in Finder (needs a document type and `QFileOpenEvent`), an Intel build.
- Show Bones got a shortcut (`Ctrl+Shift+H`, Cmd on a Mac) and a Timeline check box, so the
  character or what is animated can be seen without the bones.
- Two saved character designs, both with the same 11 bones: the **flat iOS** one
  (`examples/fitness/character.py`, solid colours, the one the user said they will use for the app)
  and a **Memoji-like** one (`character_memoji.py`, big head, face, soft 3D gradients, which the user
  also likes). Style rules, palette, proportions and what was turned down (soft shading, iOS
  gradients, liquid glass): `docs/character-style.md`.
- One exercise done: **jumping jacks** (`examples/fitness/jumping_jacks.py` and
  `jumping_jacks_memoji.py`, outputs in `examples/fitness/jumping-jacks*/`, including transparent
  APNGs for iOS). The user's reference list also has crunches, Russian twist and mountain
  climbers: those are side views on the floor, which neither character has yet; ask how to do
  them (a side-view rig, or sprites swapped with a switch group) and which design to use.
- The scripts drive `EditorApi` directly, so they are also the template for the next exercises.

**Where we stopped (2026-11-06):** all planned phases are done and committed, awaiting user
testing. The last work: Help ▸ Documentation, timeline keys, eight themes, sixteen languages, the
documentation translated. MCP server, CLI, 78 tools. The user wants the Godot import checked last.

**Whole suite run (2026-11-07): 1834 passed.** The only failure was a test-order one:
`test_documentation_translations` leaves a closed window per language and test, and their deferred
deletes ran inside the next test's `waitUntil` (`test_export_panel`), which timed out.
`tests/ui/conftest.py` now deletes closed windows before each UI test.

The last thing proposed to the user, and not yet answered: run the whole suite, let them test by
hand, and then start with **onion skin**, followed by **IK**, the two most useful when animating
characters.

Themes, languages, the Export panel and meshes were tried in real windows on 2026-11-07 (entry
above); the user has not tried them by hand yet. Translations were not reviewed by native
speakers, Greek, Japanese and Korean most of all. Small known issue: long titles are cut with "…"
in the tree of the documentation window, which can be widened.

1. Talk to the user in Spanish. Ask how the AI layer goes with their own client
   (register it with the command in the README) and fix what they report: tool
   descriptions and error messages are what an AI reads, so improve those first.
   Everything else also still awaits manual testing: UI, tools, phases 1–4, review
   fixes, format 2, Synfig features 1–5 (weighted bindings included), Blender-style
   bone operations, the Mesh and Contour Mesh tools, gradients through meshes, the
   Export panel (GIF / APNG / WebP / SVG frames), Generate Motion and closed loops,
   the documentation window, themes and languages. Check especially the Godot (last,
   as the user asked) and Unity imports, opening a project saved before format 2, switch
   groups with Alt+. / Alt+,, a real Papagayo / Rhubarb file, keying
   opacity / colours in pose mode (objects are picked in the Layers panel
   there, because entering pose mode clears the selection), keyframe
   dragging / locks in the timeline, and the new bone UX: Shift+click
   bones with the selector then Ctrl+P, the pose handles, G (does the head
   snap / attach to tails comfortably with the 8 px snap distance?), R
   around head / tail, and the bone right-click menu. These were tested
   only with automated tests, not by hand in the running app.
2. Keep to the "Scope" section: no out-of-scope features without asking.
3. Check the live mode by hand: Edit ▸ Allow AI Connection, `connect_to_app`, edits
   appearing on the canvas, Ctrl+Z, and an AI edit while the pen has a path in
   progress (a known gap).
4. **Next, asking first:** onion skin, then IK (proposed above). After them the other later
   Synfig candidates (dynamic bones, time offset per group, Lottie export, width tool), one
   proposal at a time.
5. Still open from older plans (ask before starting each): the **Fill and
   Stroke panel** (Inkscape tabs Fill / Stroke paint / Stroke style, see
   `src/ui/dialog/fill-and-stroke.cpp`); Unity AnimationClip (`.anim`)
   export; editing several keys at once; true group opacity (layer
   compositing on the canvas); mesh points following bones and selecting
   several bones (left for later by the user).
6. For the user to decide, asked for by an AI that used the tools (see "Motion generators"):
   comparing frames with numbers, choosing the exact export file name, and real SVG gradients
   when a mesh leaves one straight.
7. Licence: MIT (chosen 2026-12-10). Release builds include Qt / PySide6 under the LGPLv3,
   whose texts ship in `licenses/` (see "Release readiness review"). Inkscape and Synfig are
   only a reference, no code is copied, so their GPL does not apply.
8. `reference/` is git-ignored. If `reference/synfig` is missing, restore
   it with `git clone --depth 1 https://github.com/synfig/synfig.git
   reference/synfig` (GPL: reference only, never copy code).
