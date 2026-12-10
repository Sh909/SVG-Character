# AI layer design (MCP server + CLI)

Status: **approved 2026-11-06; headless mode, live mode and CLI implemented.**
Background: "AI connection review" in `docs/decisions.md`;
what changed while implementing is in "Implementation notes" at the end.

## Goal

An AI (Claude or another MCP client) opens or creates a project, builds and
restyles art, rigs it, animates it, looks at the result and exports it for a
game. AIs draw complex art poorly from coordinates, so the priority is
structure, rigging, animation, batch edits and export over free drawing.

## Layers

```
MCP client ── stdio ──> mcp_server/server.py ─┐
shell ────────────────> cli/main.py ──────────┼─> api/ (EditorApi) ─> Session, commands,
running app ──────────> live bridge ──────────┘                       render/, export/
```

- **`chareditor/api/` (new)** holds one `EditorApi` around one `Session`. Its
  methods take and return plain JSON-able values, and all edits go through
  `session.execute(cmd)`. It imports no MCP or QtWidgets (pydantic only to check
  tool arguments, inside `batch` too, against the same types), so it can
  be tested on its own like the tools are.
- **`mcp_server/`** is a thin layer: it registers the API methods as tools, and
  the JSON schemas come from their type hints and docstrings.
- **`cli/`** is a thin `argparse` layer over the same API.
- `Session` gains nothing unless a real gap appears.

## How the AI refers to things

- **`ref` strings:** every parameter that names a node, bone, skeleton or
  animation accepts an id or an exact name. A name matching several objects is
  an error that lists their ids, so a wrong object is never guessed.
- **Coordinates:** document units, y down, always in world (page) coordinates
  when creating or moving objects. Parent transforms are handled by the API.
- **Angles:** degrees, clockwise on screen, as in the rest of the app.
- **Bone poses and keys:** offsets from the bind pose ("rotate the arm 30° from
  rest"), which is what the file format stores and how an animator thinks. The
  API converts them to the local transforms the commands take (`apply_offset`).
- **Colours:** `"#rrggbb"` or `"#rrggbbaa"`, `null` for none. Gradients are an
  object with `type`, coordinates and `stops`.
- **Results:** each edit returns the ids and names of what it created or
  changed. Errors are returned as tool errors with the message the UI would
  show (`StructureError`, `SkeletonError`, `AnimationError`, ...).

## Tools (as planned; see "Implementation notes")

**Project:** `new_project(width, height)`, `open_project(path)` (`.chrproj` or
SVG; returns import warnings), `save_project(path?, overwrite=false)`, `undo()`,
`redo()`, `batch(calls)`.

`batch` runs several tool calls as one undo step and stops at the first error,
undoing what it did. It keeps a 30-part character from taking 30 round trips.

**Inspect:** `get_summary(detail)`, `get_node(ref)`,
`render_preview(animation?, frame?, show_bones?, region?, max_size=768)`.

**Create:** `create_rect`, `create_ellipse`, `create_polygon`, `create_star`,
`create_path(d)`, `create_text`, `add_layer`. Each takes `parent?`, `name?` and
the style fields. `create_path` uses SVG path data, the format AIs write best.

**Edit:** `set_style(refs, fill?, stroke?, stroke_width?, opacity?, cap?, join?, fill_rule?)`,
`set_geometry(ref, ...)`, `set_node(ref, name?, visible?, locked?, pivot?)`,
`transform(refs, translate?, rotate?, scale?, about?)`, `delete(refs)`,
`duplicate(refs)`, `reorder(refs, raise|lower|front|back)`, `group(refs)`,
`ungroup(refs)`, `reparent(refs, parent)`, `boolean(refs, op)`,
`to_path(refs)`, `align(refs, ...)`, `distribute(refs, ...)`,
`set_clip(ref, clip_ref)`, `set_mask(ref, mask_ref)`.

**Skeleton:** `create_skeleton(name)`,
`add_bone(skeleton, name, start, end, parent?, connect?)` (page coordinates, the
way the bone tool draws), `edit_bone(ref, ...)`, `remove_bones(refs)`,
`bind(refs, bone)`, `unbind(refs)`, `set_pose(bones)`, `reset_pose()`.

**Animation:** `create_animation(name, fps, length, loop)`,
`edit_animation(ref, ...)`, `delete_animation(ref)`,
`key_bones(animation, frame, bones, interpolation?)`,
`key_property(animation, frame, refs, opacity?, fill?, stroke?)`,
`key_visibility(animation, frame, refs, visible)`,
`key_switch(animation, frame, child)`, `delete_key(animation, kind, track, frame)`,
`set_interpolation(animation, kind, track, frame, mode, tension?, continuity?, bias?)`,
`set_keyframe(animation, frame, name?, active?)`, `remove_keyframe`, `move_keyframe`,
`make_switch(refs, on)`, `import_lipsync(animation, group, path, mapping?)`.

`key_bones` sets many bones at one frame in a single call:
`bones = {"arm_l": {"rotation": -30}, "hips": {"y": 4}}`.

**Export:** `export_svg(path)`, `export_png(path, animation?, frame?, scale)`,
`export_sprites(animations, folder, base_name, format, scale, fit_content, padding, spacing, columns)`
with `format` one of the existing `png`, `json`, `godot`, `unity` (later also `gif`, `apng`,
`webp` and `svg` frames, with `only`, frame ranges and `background`).

Left out on purpose: selection (an AI passes `refs` instead), interactive tools
(shape builder, eraser, paint bucket) and node-by-node path editing (the AI
replaces the path data). Keyframe locks stay off for AI edits unless requested.

## Document summary

`get_summary` returns a compact JSON tree, cheap to read on every step:

```json
{
  "page": [512, 512], "modified": true, "path": "hero.chrproj",
  "nodes": [
    {"id": "layer_1", "type": "layer", "name": "Body", "children": [
      {"id": "rect_3", "type": "rect", "name": "torso",
       "bbox": [200, 180, 110, 160], "fill": "#4a90d9", "bone": "spine"}
    ]}
  ],
  "skeletons": [{"id": "skel_1", "name": "Hero", "bones": [
    {"id": "bone_1", "name": "spine", "parent": null,
     "start": [256, 340], "end": [256, 180], "bound": ["rect_3"]}
  ]}],
  "animations": [{"id": "anim_1", "name": "walk", "fps": 12, "length": 24, "loop": true,
    "keyframes": [0, 12], "tracks": {"bone": 6, "opacity": 0, "switch": 1}}]
}
```

`detail` is `"outline"` (no style, no bone data) or `"full"`. Full geometry comes
from `get_node`, so long path data never fills the summary.

## Previews

`render_preview` returns a PNG as MCP image content, built on `render_region`
and `animation_display`.

- It is drawn over a neutral background, because transparency reads as black to
  many image consumers.
- `max_size` caps the longest side (768 px by default) to limit the cost in
  tokens.
- `show_bones` needs a small new painter in `render/`, since bones are only
  drawn by the canvas overlay today.

## Connection modes

1. **Headless (first):** the client starts `chareditor-mcp` over stdio. The
   server holds one session in memory on an offscreen `QGuiApplication` and
   works on files. The user opens the saved project in the app to see it. Files
   are written only by `save_project` and the export tools.
2. **Live:** after `connect_to_app`, `chareditor-mcp` forwards tool calls to the
   running app, which has its own `EditorApi` on its `Session`. Edits appear on
   the canvas and the user can Ctrl+Z them. See "Live mode" below; this replaces
   the first idea of a loopback port with a token.

## CLI

New `chareditor-cli` script, sharing `EditorApi`:

```
chareditor-cli info hero.chrproj
chareditor-cli render hero.chrproj -o out.png [--animation walk --frame 3 --scale 2]
chareditor-cli export hero.chrproj -o build/ --format godot [--animation walk]
chareditor-cli svg hero.chrproj -o hero.svg
```

Useful for game build pipelines. Editing stays in the MCP server.

## Safety

- stdio only in headless mode; no network port is opened.
- Paths are used as given, with the user's own permissions.
- `save_project` refuses to replace a file other than the open one unless
  `overwrite=true`. Exports replace their own outputs, as the export dialog does.
- `import_lipsync` and `open_project` only read data, never run anything.

## Dependencies

| Package | Why |
|---|---|
| `mcp` 2.3.0 (official SDK, MIT) | Protocol, stdio transport and tool schemas |

It brings about 30 transitive packages, including `pydantic` (as decided, used
only for tool schemas), `anyio`, `starlette`, `uvicorn` and `cryptography`.

## Implementation notes

The tool list above is the plan; the tools with their exact parameters are the
`@tool` methods in `src/chareditor/api/`. Differences and findings:

- **78 tools, not about 40** (76 `@tool` methods in `api/`, listed by
  `EditorApi.tool_names()`, plus `connect_to_app` and `disconnect_from_app` in
  `mcp_server/server.py`). Added because an AI needs them: `get_animation`
  (to read keys back), `delete_skeleton`, `move_key`, `duplicate_keyframe`,
  `show_switch_child`, `release_clip`, `render_animation`, `bind_smooth`, and for the live mode
  `show_in_app`, `connect_to_app` and `disconnect_from_app`. Added with later features: meshes
  (`create_mesh`, `create_contour_mesh`, `set_mesh`, `key_mesh`, `add_mesh_point`,
  `remove_mesh_points`, `apply_mesh`, `remove_mesh`), `generate_motion`, and `inspect_image` /
  `view_image` to look into exported files. `set_mask` became `set_clip(kind="mask")`.
- **`style` is one object** (`StyleSpec`) instead of separate parameters on every
  create tool, and **`"none"` means no paint** rather than `null`, because a
  missing parameter and `null` cannot be told apart in the tool schema.
- **Threads:** the SDK runs sync tools on worker threads, where Qt objects and
  the `Session` must not go. The handlers are therefore `async`, which run one at
  a time on the main thread's event loop. A test checks this.
- **Errors:** the SDK hides the text of unexpected exceptions from the client. The
  handlers turn `ValueError` and `OSError` into `ToolError`, so the AI reads why a
  call failed. Other exceptions stay hidden and are logged by the server.
- **Fonts:** Qt's offscreen platform has no fonts on Windows, so text would render
  as boxes. `ensure_gui_application` now uses the native `windows` platform there,
  which opens no window either. `QT_QPA_PLATFORM` still overrides it.
- **Undo:** `History.transaction` folds a block into one undo step and rolls it
  back on an exception. `batch` and multi-command tools use it.
- **`set_clip`** moves the clip object above its targets first, because
  `set_clip_nodes` takes the topmost object as the clip.
- **Checked by hand:** a script drove the real server over stdio to build, rig,
  animate and export a character, the previews and sprite sheet were inspected,
  and the desktop app's window opened the saved project.

## Live mode

```
MCP client ── stdio ──> chareditor-mcp ── QLocalSocket ──> ui/live_server.py ──> app's Session
                        (Router)          (JSON lines)     (Qt main thread)
```

- **Local socket, not a port with a token.** `QLocalServer` with `UserAccessOption`
  only accepts the same user and opens no network port, so there is no token to
  manage. Its signals run on the Qt main thread, so nothing needs marshalling. The
  client registers one server for both modes.
- **Opt-in.** Edit ▸ Allow AI Connection is off by default and the choice is saved
  (`ai/allow_connection`). The AI also has to call `connect_to_app`.
- **No silent fallback.** After losing the app, tools keep failing until
  `connect_to_app` or `disconnect_from_app`. Otherwise edits would land in the
  project in memory while the AI believes the user is watching. The project in
  memory survives a connect / disconnect.
- **The user's work comes first.** With `live=True`, `new_project` and `open_project`
  refuse to drop unsaved changes even with `discard_changes`. Calls wait while a
  mouse button is down or a modal dialog is open, and after 30 s are answered with
  a "busy" error. A tool bug answers with an error instead of reaching Qt.
- **One listener.** On Windows two processes can listen on one socket name, so
  `start()` first checks whether another window answers. A window that cannot
  listen unchecks its action without changing the saved choice.

Not covered: a call can arrive while a tool holds state without a button down (the
pen with a path in progress, bone tool G / R, text being typed). Those tools are not
told about the edit, as with any other change made outside them.

Tests run the client in its own process (`tests/ui/live_client_process.py`): Qt's
blocking socket waits keep Python's GIL, so a client in a thread of the test process
would starve the Qt thread. Real clients are always another process.

## Registering the server

```powershell
claude mcp add chareditor -- uv run --directory "C:\path\to\project" chareditor-mcp
```
