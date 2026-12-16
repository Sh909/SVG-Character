# CLAUDE.md

Editor for game-ready SVG assets (characters, props, UI elements) animated with
2D bones (Python 3.12+, PySide6).

**Product focus**: this is *not* an Inkscape clone. Inkscape is the model for
layout, shortcuts and tool behaviour, but only features that help create game
assets and animate them with bones belong in the app (see "Scope" in
`docs/decisions.md`). Do not add Inkscape features outside that scope (XML
editor, CSS selectors, print, clones, filters, extensions, path effects,
text on path / flowed text, 3D box, mesh gradients, connector, …) without asking.

Read first when resuming work:
- `docs/project-spec.md` – the user's original spec (Spanish), phases 1–3.
- `docs/decisions.md` – approved decisions, Inkscape review, session log and **"Next session – start here"**.
- `docs/architecture.md` – design. `README.md` – user docs and shortcuts.

## Working agreement

- Talk to the user in **Spanish**. Code, comments, docs, commit messages: **English**.
- Work one phase at a time, in small steps; after each step the app starts and tests pass.
- At the end of a phase: run all tests and ruff, summarize, update the status
  below, commit, and wait for the user to test before starting the next phase.
- Ask before important or ambiguous decisions (dependencies, file format, tool behaviour).
- Inkscape sources live in `reference/inkscape/` (git-ignored, GPL). Use them as
  a reference for algorithms and behaviour only: **never copy code**; ask first
  if copying ever seems necessary. Before implementing a tool, review how
  Inkscape does it and summarize the approach.
  The installed Inkscape's Python `inkex` is at
  `C:\Program Files\Inkscape\share\inkscape\extensions\inkex` (2geom and
  share/extensions are not in the source copy; they are submodules).
- Synfig sources live in `reference/synfig/` (git-ignored, GPL; shallow clone
  of github.com/synfig/synfig: `git clone --depth 1
  https://github.com/synfig/synfig.git reference/synfig`). Same rule: reference for animation features
  only, never copy code. Feature plan in `docs/decisions.md`, "Synfig review".

## Commands

```powershell
uv sync                         # install / update the environment
uv run chareditor               # run the app (F5 in VS Code also works)
uv run chareditor-mcp           # MCP server over stdio (headless)
uv run chareditor-cli --help    # inspect, render and export projects
uv run pytest                   # all tests (headless; QT_QPA_PLATFORM=offscreen set in conftest)
uv run pytest tests/core -q     # a subset
uv run ruff check .             # lint
uv run ruff format .            # format
```

## Conventions

- Layout: `src/chareditor/` (package), `tests/` mirrors it (`core/`, `tools/`, `ui/`).
- `core/` must not import Qt. `render/` and `tools/` may use QtGui but never QtWidgets.
- Every document edit goes through a `Command` executed by `History`
  (`session.execute(cmd)`). UI code, tools and the future MCP server never
  mutate the model directly. Drags use one `merge_key` and call `history.end_merge()` on release.
- Canvas items are views only (node id + read from model).
- Tools are tested with synthetic `PointerEvent`s (see `tests/tools/`).
- Models: mutable `dataclasses(kw_only=True, eq=False)`; transforms/colors/styles are frozen.
- Apply transforms to nodes with `clipping.transform_properties` (keeps clips,
  masks and pivots in place when an element folds the transform into its geometry).
- Poses and animation keys are offsets from the bind pose (format 2); commands
  take local transforms and convert (`offset_from`).
- Skeletons are immutable values: edit with `Skeleton` methods and execute the
  commands in `skeleton_cmds.py`; never mutate `doc.skeletons` in place. The
  art is never posed: use `RigState.display(doc)` (a `Display`) to draw or
  hit-test it as shown; animations are immutable values too
  (`animation_cmds.py`), and bones are posed only through `pose_bone`.
- Geometry: `Transform` uses the SVG matrix convention; `A @ B` applies B first.
- Type hints everywhere (ruff `ANN` rules enforced in `src/`). Line length 100.
- New node fields need defaults (keeps old `.chrproj` files loadable). Breaking
  format changes bump `FORMAT_VERSION` in `core/project/serializer.py`.
- SVG (phase 2): read and write `sodipodi:nodetypes` to keep node types when
  round-tripping with Inkscape.
- Planned tools have a `ToolSpec` in `TOOLS` (`ui/toolbar.py`);
  implementing the `Tool` (same `name`) and listing it in `MainWindow` enables
  its button. Disabled placeholders come from `_todo()` in `ui/actions.py`.
  Only in-scope features get a placeholder.
- AI tools live in `api/`: a `@tool` method with type hints and a docstring (its
  text is what the AI reads) is published by the MCP server automatically. They
  take and return JSON-able values and raise `ApiError` (or another `ValueError`).
  MCP handlers must stay `async`: sync tools would leave the Qt thread. Tools see
  `self.live` when the session is the user's open app: never drop their work there.
- Shortcuts follow Inkscape where possible; the user chose Shift (not Ctrl) for
  "keep proportions" / "snap 15°". Clicking a selected object toggles
  scale/rotate handles (Inkscape style).

## Test gotchas

- `uv run python -` and anything else that reads stdin hang the shell here: write scripts to files
  and add `< /dev/null`.
- `tests/ui/test_appearance.py` flushes deferred deletes in its fixture: `theme.refresh` repaints
  every live widget, and closed windows would otherwise make each test slower than the last.
- Tests share pytest-qt's `QApplication` (session fixture in `tests/conftest.py`);
  creating a bare `QGuiApplication` first would crash widget tests.
- `tests/conftest.py` redirects QSettings to a temporary INI file per test and
  registers a system font (offscreen Qt on Windows has none); glyph tests use
  the `fonts` fixture.
- Live-connection tests need the client in another process
  (`tests/ui/live_client_process.py`): Qt's blocking socket waits keep the GIL, so
  a client thread in the test process starves the Qt thread and hangs.
- `tests/ui/conftest.py` auto-answers `QMessageBox` and clears the clipboard
  after each test (Qt's offscreen clipboard segfaults at exit otherwise). It also deletes the
  windows earlier tests closed before each test: their deferred deletes would otherwise run
  inside the next `waitUntil` (dozens after the translation tests) and time it out.

## Status

- **Phase 1 – editor basics: done** (awaiting user testing).
  Canvas (zoom/pan/checkerboard/grid/rulers), rect/ellipse/polygon-star tools,
  selection with move/scale/rotate box, fill/stroke/opacity, properties panel,
  undo/redo, copy/paste/duplicate/delete, z-order, `.chrproj` save/open,
  unsaved-changes prompt.
- **Phase 2 – paths and SVG: done** (awaiting user testing).
  Bézier model (`core/geometry/bezier.py`, `path.py`: `Subpath` = start +
  segments + closed + node types), `d` parser/writer (`core/svg/path_data.py`),
  `Path` element (`.chrproj` stores `{"d", "node_types"}`), object to path,
  pen (B), pencil (F6, Schneider fitting in `fitting.py`), node tool (N, pure
  ops in `path_edit.py`), booleans via `skia-pathops` (`boolean.py`,
  `commands/path_cmds.py`), gradients + caps/joins/miter/fill rule
  (`core/style.py`, gradient tool G), group/ungroup and reparenting
  (`commands/structure_cmds.py`), layers panel, snapping (`tools/snapping.py`,
  not `ui/canvas/` because tools use it), SVG import/export
  (`core/svg/importer.py`, `exporter.py`, `attributes.py`; File menu).
  Tools can claim keys over menu shortcuts with `Tool.wants_key`.
- **Inkscape-like UI with macOS theme: done** (awaiting user testing).
  Inkscape layout (menus, commands bar, tool controls, tool box with
  unimplemented tools disabled, tabbed docks, palette, status bar; trimmed to
  the app's scope on 2026-10-25: 16 tools, no Filters/Extensions menus),
  `ui/theme.py` (follows system light/dark), own tinted SVG icons
  (`ui/icons.py`, `ui/resources/icons/`), Inkscape default shortcuts,
  `ui/selection_ops.py` shared selection helpers. Inkscape is reference only
  (no copied code or icons).
- **Inkscape tools batch 1: done** – Zoom (Z), Dropper (D), Spiral (I, new
  `Spiral` element saved as an Inkscape spiral), Measure (M).
- **Disabled entries being implemented (2026-10-25)**: done – Path menu
  (`core/geometry/path_ops.py`, `path_cmds.py`), Paste In Place, Rename /
  Duplicate Layer, Align and Distribute (`core/align.py`), Transform and
  Document Properties dialogs (dock tabs in `ui/panels/`).
- **Inkscape tools batch 2: done** (2026-10-26) – Shape Builder (X), Paint
  Bucket (U, vector regions), Eraser (Shift+E, cut / delete modes).
- **Preferences: done** (2026-10-26) – `ui/preferences.py` + docked panel,
  saved with QSettings.
- **Text: done** (2026-10-26) – `Text` element (`core/text.py`, outliner
  installed by `render/qt_text.py`), SVG `<text>`/`<tspan>`, text tool (T),
  Text and Font dock, "Export text as paths" preference.
- **Clip / Mask: done** (2026-10-26) – `core/clipping.py`, `clip_cmds.py`,
  mask rendering in `render/painter.py`, SVG `clipPath` / `mask`. All in-scope
  menu entries and tools are now implemented.
- **Phase 3 – skeleton: done** (2026-10-26, awaiting user testing).
  `core/skeleton/` (immutable `Bone`, `Pose`, `Binding`, `Skeleton` with FK),
  `Document.skeletons` (several independent skeletons), `core/rig.py`
  (pose deltas, `RigState` in the session: edit / pose mode, show bones,
  selected bone), `skeleton_cmds.py` (replace the skeleton list through
  `SetProperties`). The pose never changes the art: in pose mode the canvas,
  PNG rendering and SVG export draw bound nodes with `delta @ world`. Bone
  tool (J), pose tool (O), Pose Mode (Ctrl+Tab), Skeleton menu, Bones panel
  (Ctrl+Shift+J), editable pivot (`pivot` field, selector center handle,
  Inkscape `transform-center`).
- **Phase 4 – animation and export: done** (2026-10-26, awaiting user
  testing). `core/animation.py` (document-level `Animation`: bone keys with
  linear / step / ease, visibility keys), `animation_cmds.py` (`pose_bone`:
  auto-key / pending / free pose; `key_bones` = K), `rig.Display` (pose
  deltas + visibility overrides, replaces bare deltas everywhere),
  `ui/panels/timeline_panel.py` (bottom dock, playback), Animation menu,
  `export/sprites.py` + `ui/panels/export_panel.py` (PNG sequence, sprite sheet +
  Godot `.tres` / Unity `.meta` / TexturePacker JSON).
- **Code review + format 2: done** (2026-10-26) – review fixes
  (`tests/core/test_review_fixes.py`), poses and keys stored as offsets from
  the bind pose (format 1 migrated on load), ungrouping a bound group binds
  its children. 428 tests, ruff clean.
- **Synfig feature 1 – smooth interpolation: done** (2026-10-26, awaiting
  user testing). Clamped (Steffen monotone slopes, default for new keys) and
  TCB (Kochanek-Bartels, per-key tension / continuity / bias) Hermite curves
  in `core/animation.py`; `set_key_tcb`; timeline menu + TCB dialog.
- **Synfig feature 2 – Switch group: done** (2026-10-26, awaiting user
  testing). `Group.switch` / `active`, `Node.is_switched_on()` (also used by
  `is_effectively_visible`), `Display.switches`, `SwitchKey` /
  `Animation.switch_tracks` (generic `tracks(kind)`, `with_key`,
  `without_key`), `switch_cmds.py`, Object menu (Alt+. / Alt+,), Layers
  panel context menu, timeline "⇄" rows.
- **Lip-sync import: done** (2026-10-26, awaiting user testing).
  `core/lipsync.py` (Papagayo `.pgo`, Rhubarb `.tsv` / `.xml` / `.json`,
  `default_mapping`), `switch_cmds.import_lipsync`, `ui/lipsync_dialog.py`,
  Animation → Import Lip-sync….
- **Synfig feature 3 – opacity / colour tracks: done** (2026-10-26, awaiting
  user testing). `PropertyKey`, `opacity_tracks` / `fill_tracks` /
  `stroke_tracks` (`PROPERTY_KINDS`), one generic curve evaluation for bones
  and properties, `Display.style(element)` (group opacity multiplies),
  `paint_element_local(style=...)`, `key_properties`; style edits in pose
  mode with an animation are keyed in `selection_style.set_selection_style`.
- **Synfig feature 4 – keyframes: done** (2026-10-27, awaiting user
  testing). `Keyframe` / `Animation.keyframes` (name, active), retiming
  drag (`with_keyframe_moved`), duplicate, lock past / future
  (`KeyframeLocks` in `RigState`, saved with QSettings; every keying
  command goes through `animation_cmds.locked`), timeline ruler marks and
  menus, `[` / `]` jumps.
- **Bone UX (2026-10-27, awaiting user testing)**: dashed links from
  unconnected bones to their parent's tip, the selector picks bones
  (Shift+click with objects, then Bind to Bone = Ctrl+P), pose-mode rotate /
  move handles on the selected bone; bone tool G (grab, head snaps and
  attaches to another bone's tail) / R (rotate around head or tail) and a
  right-click bone menu (`ToolContext.show_menu` / `MenuItem`). 470 tests
  passing.
- **AI layer: done** (2026-11-06, tried by an independent Claude, headless and live). `api/`
  (`EditorApi`, `@tool` methods, refs by id or unique name, `History.transaction`
  for one undo step), `mcp_server/server.py` (`chareditor-mcp`, stdio, 78 tools),
  `cli/main.py` (`chareditor-cli`: info, render, svg, export). Live mode:
  `connect_to_app` forwards calls over a same-user `QLocalSocket` (`api/live.py`)
  to `ui/live_server.py`, on when the user turns on Edit ▸ Allow AI Connection.
  Design and findings: `docs/ai-layer-design.md`.
- **Testing the running app + fixes: done** (2026-11-06). Bugs found by driving a
  real window, listed in `docs/decisions.md`; `tests/ui/test_qa_regressions.py`.
- **Step keys and arrow keys: done** (2026-11-06). Visibility and switch keys act only
  from their frame on; arrow keys move the selection (Selector).
- **Synfig feature 5 – weighted bindings: done** (2026-11-06, awaiting user testing).
  `core/skeleton/skinning.py` (automatic weights by distance at rest, never stored),
  `Binding.kind = SMOOTH`, `rig.skinned_outlines`, `Display.deformed` (outlines in the
  element's local coordinates), Skeleton ▸ Bind Smooth (Ctrl+Alt+P), `bind_smooth`. Design:
  `docs/weighted-bindings-design.md`.
- **Panels, gradient stops, Blender bones, Mesh tool: done** (2026-11-06, awaiting user
  testing). `ui/dock_chrome.py` (tabs and title bars close panels; layout saved with
  `saveState`), gradient stops on the canvas (`Session.selected_stop`: the palette colours
  it), `core/skeleton/bone_ops.py` + `tools/modal_input.py` (E, Shift+D, S, Alt+F, Subdivide,
  Symmetrize; G / R / S in pose, Alt to clear, copy / paste pose; typed values, X / Y).
  `core/mesh.py`, `Element.mesh` / `Group.mesh`, `shown_outline`, `mesh_cmds.py`,
  `tools/mesh_tool.py` (Shift+M), `Animation.mesh_tracks`, AI tools `create_mesh`, `set_mesh`,
  `key_mesh`. Design: `docs/mesh-deform-design.md`. 973 tests passing.
- **Object menu, gradients through meshes: done** (2026-11-06, awaiting user testing). Right
  click (`Tool.context_click` default, `MainWindow._show_object_menu`);
  `core/gradient_bands.py` (see `docs/mesh-deform-design.md`).
- **Contour mesh: done** (2026-11-06, awaiting user testing). `PointMesh` (thin-plate spline) in
  `core/mesh.py`, `tools/contour_tool.py` (Shift+K), `mesh_cmds.py` (`add_mesh_point`,
  `remove_mesh_points`, `contour_mesh`), AI tools `create_contour_mesh`, `add_mesh_point`,
  `remove_mesh_points`; `set_mesh` / `key_mesh` take `index`.
- **Export panel: done** (2026-11-06, awaiting user testing). `ui/panels/export_panel.py` replaces `ui/export_dialog.py` (tabs Image and Animation,
  areas Page / Drawing / Selection / Custom, only selected), `export/sprites.py` (`ExportOptions`
  area, selection, frame range and count, background; `export_image`, `visible_area`),
  `export/animated.py` (Pillow: GIF, APNG, WebP), SVG frames, `rig.isolated` / `outside_of`, SVG
  `area` / `omit`, AI tools and CLI take `only`, ranges and `background`. New dependency: Pillow.
- **Motion generators, closed loops: done** (2026-11-06, awaiting user testing). `core/motion.py`,
  `motion_cmds.py`, `ui/motion_dialog.py` (Animation ▸ Generate Motion…), AI tool
  `generate_motion`; `Animation.close_loop` (Timeline: Close); `key_mesh(relative=True)`; AI tools
  `inspect_image`, `view_image`, CLI `inspect`.
- **Documentation window: done** (2026-11-06, awaiting user testing). Help ▸ Documentation,
  `ui/documentation_window.py`, pages in `ui/resources/docs/*.md` listed in `TOPICS`.
  `tests/ui/test_documentation.py` fails when a tool, tool control, menu entry, shortcut or panel
  option is missing from them: a new one needs its documentation.
- **Timeline keys** (2026-11-06): Space plays (a tap; held and dragged, it pans), Left / Right keyframes, Ctrl+Left / Ctrl+Right frames. A tool that needs them claims them with `wants_key`.
- **Themes and languages: done** (2026-11-06, awaiting user testing). Preferences ▸ Appearance:
  eight themes (`ui/theme.py`, live; Windows 95 / XP / 7 and macOS Big Sur add a font and a sheet
  for the shape of the controls in `ui/theme_retro.py`, with own glyphs in `resources/theme`) and 16 languages (`core/i18n.py`, `core/i18n_data/<code>.json`,
  `ui/appearance.py`; changing language restarts the app). Documentation in every language:
  `ui/resources/docs/<code>/<slug>.md`. Translated by Claude, not reviewed by native speakers.
  Stay in English on purpose: AI tools and CLI, history labels (Undo / Redo omit the step name
  outside English), default names (`Layer 1`), file filters, internal parser errors; Qt's own
  buttons in Greek, Norwegian and Romanian (Qt ships no catalog). A new interface text goes
  through `tr` (`N_` for module-level constants) and needs an entry in all 15 catalogs:
  `tests/core/test_i18n.py` fails otherwise. A new or changed documentation page needs all 15
  translations with the same structure, links and keys, and the catalog's own words:
  `tests/ui/test_documentation_translations.py` fails otherwise. Windows are deleted by a deferred
  delete: `QTimer.singleShot` and signals into a window take the window as context or a bound
  method, never a lambda.
- **Docs review** (2026-11-07): `docs/architecture.md`, the Scope and Next sections of
  `docs/decisions.md`, `docs/ai-layer-design.md` and the README brought up to date with the code;
  the empty `chareditor/animation/` package removed.
- **Themes, languages, Export panel, meshes tried in real windows** (2026-11-07): checked push
  buttons, combo / spin arrows (`theme_retro.tinted_glyph`), visible check boxes, XP default
  button, side panels fit at first start in every language (`_fit_side_docks`), restart reopens
  the project; `ThemeColors.selection` / `highlight` under white text (WCAG AA), APNG named `.png`,
  WebP / APNG delays that keep the duration. Details in `docs/decisions.md`.
- **App icon and releases** (2026-11-07): `resources/app-icon.svg` (liquid glass: white running sign pictogram with spine, neck and limb bones, `icons.app_icon`,
  own Windows AppUserModelID); `packaging/` builds one-file executables with PyInstaller
  (2026-11-08: Windows `.exe`, Linux binary in a `.tar.gz`; dev dependency; Linux through WSL,
  no host libraries: glibc 2.34+). `relaunch` restarts the executable itself when frozen and sets
  `PYINSTALLER_RESET_ENVIRONMENT` so the new one-file instance unpacks its own copy.
- **macOS** (2026-11-18): runs from source on macOS (Apple silicon; uv in `~/.local/bin`), all
  tests pass there. Generic CSS families resolve through `qt_text.family_font` (Qt has no
  `sans-serif` family on macOS); `.vscode` has no Windows-only interpreter path.
  `packaging/build.py` on a Mac makes `dist/Character Editor.app` (folder build inside the
  bundle, `.icns` from the SVG, ad-hoc signed, not notarized) zipped with `ditto`.
- **Fitness character** (2026-11-18): the user's iOS fitness app uses one exercise character in
  a flat iOS style with solid colours, chosen after trying gradients and liquid glass. Spec:
  `docs/character-style.md`; code: `examples/fitness/character.py`, one script per exercise
  (`jumping_jacks.py` first). New exercises follow the spec; ask before changing the style.
  A second saved design, Memoji-like (`character_memoji.py`, `jumping_jacks_memoji.py`), which
  the user also likes; ask which design before a new exercise. 2026-11-19: 75 exercises as
  transparent APNGs (side view `character_side.py`, solver `posing.py`, catalogue
  `exercises.py`, `build_all.py`); later the same 75 with the Memoji-like character
  (`memoji_fitness.py`, `--style memoji`, anatomy checked by `--check`). Where we stopped:
  `docs/decisions.md`, "Next session – start here".
- **Owl mascot** (2026-11-27, not yet run in the editor): the user's science puzzle game (maths,
  physics, chemistry) uses Athena's owl, blue and Memoji-like. Spec: `docs/owl-style.md`; code:
  `examples/puzzles/owl.py` (10 bones) and `owl_animations.py` (idle, think, celebrate, oops;
  writes `examples/puzzles/owl/`). Written in a session without PySide6 and previewed with a
  stand-in renderer: run it and check bone offsets (`x` / `y` in the parent's space) and the
  previews before building on it.
- **Conquest game art** (2026-12-10, step 1 awaiting approval): the user's real-time "send your
  troops" conquest game in the genre of LandGrabbers (mechanics only; the art is an original "toy
  diorama" style, never copied). Art direction, palette and asset list: `docs/conquest-game-style.md`
  (section 10 = what is made). `examples/conquest/`: `palette.py`, `footman.py`, `house.py`,
  `build_preview.py` (writes `out/`). Next, once approved: forest biome, then the other buildings.
- **Inkscape gap review** (2026-12-10): add blur + drop shadow (design to approve:
  `docs/blur-shadow-design.md`) and later variable-width strokes; mesh gradients, Trace
  Bitmap and patterns stay out. Details at the end of "Scope" in `docs/decisions.md`.
- **Release readiness** (2026-12-10): MIT licence (`LICENSE`, the user's choice); release builds
  carry `licenses/` (gathered by `packaging/build.py`: Qt / PySide6 LGPLv3 + GPLv3 texts in
  `packaging/licenses/`, `THIRD-PARTY-NOTICES.txt`, Python and wheel licences); Windows ships a
  `.zip` (exe + README + licences); macOS minimum 14.0 (PySide6 6.12 wheels); the Linux spec
  keeps `libpython` and `build.py` warns about a distro Python; `build-linux-wsl.sh` also runs
  on native Linux and follows `.python-version`; `.github/workflows/release.yml` (tests + builds
  on `v*` tags, untested until pushed). About shows the licence.
- **Next** (details in `docs/decisions.md`, "Next session – start here", read it first): the whole
  suite passes (1894, 2026-11-07); user testing by hand (Godot / Unity imports especially, Godot last, as the user asked); then, asking
  first, onion skin and IK, the later Synfig candidates, Fill and Stroke panel tabs.
- Known limitations of the mesh: clips and masks do not deform; Apply refuses bent gradients;
  smooth bones do not bend gradients; stroke width is constant; reverse, simplify and break apart drop the mesh (apply it first); the node tool
  edits nodes at rest; mesh points cannot follow bones yet.
- Known limitations of weighted bindings: bends past about 120 degrees pinch; gradients,
  clips and masks do not bend; stroke width is constant; no manual weights; choosing the
  bones is only in the AI tool.
- Known limitations of the Synfig features: group opacity is a per-element
  multiplier (overlaps show through while fading); gradients are not
  animated; the Layers panel greys switch children by the stored child, not
  the animated one; lip-sync sound is not played.
- Known limitations of phase 4: no onion skin, no Bézier easing handles, keys
  edited one at a time, Unity export makes sliced sprites but no
  AnimationClip yet.
- Known limitations of phase 3: a group clip does not follow a bound child
  that moves away from the group; rotating bones of non-uniformly scaled
  parents can skew; no IK yet.
- Known limitations of phase 2: no flowed text/images/filters/patterns/
  markers/dashes on import (reported as warnings); group opacity is pushed into
  children; the
  stroke paint is edited as a flat color in the panel; "join" only works on two
  end nodes of the same path.
- Known limitations of phase 1: no skew handles,
  group opacity/style not supported yet, paste offsets by +10 instead of
  pasting at the cursor.
