<p align="center">
  <img src="src/chareditor/ui/resources/app-icon.svg" alt="SVG Character icon" width="112" height="112">
</p>

<h1 align="center">SVG Character</h1>

<p align="center">
  <b>Create SVG game art and animate it with 2D bones.</b><br>
  Characters, props and UI elements → GIF, APNG, WebP, PNG/SVG frames and sprite sheets for Godot and Unity.
</p>

<p align="center">
  <a href="https://angel909sh.itch.io/svg-character"><img alt="Download on itch.io" src="https://img.shields.io/badge/download-itch.io-fa5c5c?logo=itchdotio&logoColor=white"></a>
  <a href="https://sh909.github.io/svg-character/"><img alt="Website" src="https://img.shields.io/badge/website-sh909.github.io-7d16b3"></a>
  <a href="https://github.com/Sh909/SVG-Character/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/Sh909/SVG-Character"></a>
  <a href="https://github.com/Sh909/SVG-Character/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/Sh909/SVG-Character/actions/workflows/tests.yml/badge.svg?branch=main"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-3776ab?logo=python&logoColor=white">
  <img alt="Windows, Linux, macOS" src="https://img.shields.io/badge/platforms-Windows%20%7C%20Linux%20%7C%20macOS-555">
  <img alt="16 languages" src="https://img.shields.io/badge/languages-16-2ea44f">
</p>

<p align="center">
  <img src="examples/fitness/jumping-jacks/jumping-jacks_jumping_jacks.gif" alt="A character doing jumping jacks, rigged with bones and exported as a GIF" height="300">
  &nbsp;&nbsp;
  <img src="examples/fitness/jumping-jacks-memoji/jumping-jacks-memoji_jumping_jacks.gif" alt="A memoji-style character doing jumping jacks, exported as a GIF" height="300">
</p>
<p align="center"><sub>Both animations were drawn, rigged and exported with SVG Character (<code>examples/fitness</code>).</sub></p>

SVG Character (the app is also called *Character Editor*, package `chareditor`) is a desktop editor
for creating SVG assets for video games and animating them with 2D bones. Built with Python and
PySide6 (Qt 6). It is not a general-purpose vector editor: it only includes what game asset
creation and bone animation need.

## Features

- **Draw:** shapes, Bézier paths, boolean operations, gradients, text, layers, clip and mask.
- **Rig:** 2D bones with rigid and smooth (weighted) bindings, mesh deformation.
- **Animate:** keyframes, timeline and generated motion.
- **Export:** GIF, APNG, WebP, PNG and SVG frames; sprite sheets for Godot, Unity and TexturePacker (JSON).
- **Automate:** an MCP server lets an AI create, rig, animate and export art; a command line renders projects in build pipelines.
- **Feels like Inkscape:** same layout and shortcuts, eight themes and sixteen languages, with built-in documentation for every tool.

## Download

Ready-to-run builds for **Windows**, **Linux** and **macOS (Apple silicon)** are on the
[Releases page](https://github.com/Sh909/SVG-Character/releases/latest); Windows and Linux are also on
[itch.io](https://angel909sh.itch.io/svg-character). To run it from source on Windows, Linux or macOS, see
[Setup and run](#setup-and-run) below.

**How to use it:** Help ▸ Documentation in the app has a page for every tool, panel and menu.

---

The interface follows Inkscape's layout and shortcuts so Inkscape users feel at
home: menus, commands bar, tool controls bar, tool box, docked dialogs as tabs,
color palette and status bar. It has eight themes (by default it follows the system
light/dark setting) and speaks sixteen languages: see "Themes and languages" below.

## Requirements

- Python 3.12+ (`.python-version` asks for 3.14; uv downloads it when it is missing)
- [uv](https://docs.astral.sh/uv/)
- Windows 10/11 x64, Linux x86_64 / aarch64 with glibc 2.34+, or macOS 14+ (Apple silicon or
  Intel): the platforms PySide6 6.12 has wheels for. Windows on ARM cannot install the
  dependencies (skia-pathops has no wheel for it); it runs the x64 release build through
  emulation.

## Setup and run

```powershell
uv sync                 # creates .venv and installs dependencies
uv run chareditor       # start the app (optionally: uv run chareditor file.chrproj)
uv run python -m chareditor
```

In VS Code, press **F5** ("Run chareditor").

Runs on Windows, Linux and macOS (Apple silicon and Intel, macOS 14 or newer). On macOS without uv, install it with
`curl -LsSf https://astral.sh/uv/install.sh | sh` (it goes to `~/.local/bin`; open a new terminal
afterwards); `uv sync` then downloads a suitable Python by itself.

## Using it from an AI (MCP)

`chareditor-mcp` lets an MCP client such as Claude create art, rig it, animate
it, look at previews and export it. To add it to Claude Code:

```powershell
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

By default the server has no window and works on one project in memory. Nothing is
written until the AI calls `save_project` or an export tool; open the saved
`.chrproj` in the app to see the work.

To watch the AI work instead, turn on **Edit ▸ Allow AI Connection** in the app
(it stays off until you do) and ask the AI to connect (`connect_to_app`). It then
edits the document you have open: changes appear on the canvas and Ctrl+Z undoes
them, with one undo history shared by both of you. While connected:

- The AI cannot discard your unsaved changes when opening or starting a project,
  but it can save the project, and its `undo` may undo your last edit.
- Its calls wait while you drag or have a dialog open; after 30 seconds it is told
  to try again.
- Only programs running under your own user account can connect. One window at a
  time can accept the connection.

## Command line

`chareditor-cli` reads projects for build pipelines; it does not edit them.

```powershell
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

`export` formats: `gif`, `apng`, `webp`, `png`, `svg`, `json` (TexturePacker), `godot`, `unity`.
Use `chareditor-cli <command> --help` for all the options.

## Development

```powershell
uv run pytest                 # tests (Qt runs headless/offscreen)
uv run ruff check .           # lint
uv run ruff format .          # format
```

VS Code tasks (`Terminal → Run Task`): *Run app*, *Tests*, *Lint*, *Format*.

## Building releases (itch.io)

PyInstaller builds one release per platform in `dist/`. It cannot cross-compile: build each one
on its own system (or in WSL for Linux, from Windows). After `uv sync`:

```powershell
uv run python packaging/build.py                       # Windows: dist/CharacterEditor-<ver>-windows.zip
bash packaging/build-linux-wsl.sh                      # Linux:   dist/CharacterEditor-<ver>-linux.tar.gz
wsl.exe -d Ubuntu -- bash packaging/build-linux-wsl.sh # the same Linux build, from Windows
uv run python packaging/build.py                       # macOS:   dist/CharacterEditor-<ver>-macos-<arch>.zip
```

The GitHub Actions workflow `.github/workflows/release.yml` runs the tests and builds Windows,
Linux and macOS (Apple silicon) releases when a `v*` tag is pushed or when it is started by hand;
the files are attached to the run as artifacts.

On Linux, use `build-linux-wsl.sh` (it works on a Linux machine too) rather than calling
`build.py` directly: it builds with a uv-managed Python, while a distro's Python ties the binary
to that distro's glibc (`build.py` warns when it sees one). The `.tar.gz` holds
`CharacterEditor/CharacterEditor` (the binary), `README.txt`, `LICENSE.txt`, `licenses/` and the
icon. The build ships no libraries of the build machine except `libpython`
(`packaging/CharacterEditor.spec`), so it needs glibc 2.34 or newer (Ubuntu 22.04, Debian 12,
Fedora 35, SteamOS 3) and the usual Qt xcb packages listed in `packaging/README.txt`.

The Windows `.zip` holds `CharacterEditor\CharacterEditor.exe`, `README.txt`, `LICENSE.txt` and
`licenses\`. Windows and Linux are one-file builds: they unpack into a temporary folder at every
start (a few seconds).

On a Mac the build makes `dist/Character Editor.app` and zips it (arm64 on Apple silicon, x86_64
on Intel; each runs only on its own architecture, macOS 14 or newer). The bundle holds a folder
build, so it starts without unpacking; the licences are in `Contents/Resources/licenses`. It is
signed ad hoc, not with an Apple Developer ID: on another Mac, Gatekeeper blocks the first start
until the user right-clicks it and chooses Open (or allows it in System Settings ▸ Privacy &
Security).

The releases contain the editor only: `chareditor-cli` and `chareditor-mcp` run from the source
code (`uv run ...`).

## Themes and languages

Edit ▸ Preferences ▸ Appearance chooses the theme (Light, Dark, Midnight, Sand, Windows 95,
Windows XP, Windows 7, macOS Big Sur; it changes at once) and the language of the menus, panels
and documentation (the app restarts to change it and opens the project again): English,
Spanish, Portuguese, Italian, French, German, Greek, Dutch, Danish, Norwegian, Polish, Czech,
Romanian, Russian, Japanese and Korean. The AI tools and the command line stay in English.

To add an interface text, wrap it in `tr()` (`N_()` for a module-level constant) and add it to every
`src/chareditor/core/i18n_data/<code>.json`. Documentation pages are in
`src/chareditor/ui/resources/docs`, with one folder per language. The tests fail when a translation
is missing or differs in structure, links or keys.

## Keyboard shortcuts

| Action | Shortcut |
|---|---|
| Selector / Node / Rectangle / Ellipse / Star / Spiral | S, F1 / N, F2 / R, F4 / E, F5 / *, Shift+F9 / I, F9 |
| Pen / Pencil / Gradient / Dropper / Measure / Zoom | B, Shift+F6 / P, F6 / G, Ctrl+F1 / D, F7 / M / Z, F3 |
| Shape Builder / Paint Bucket / Eraser / Text | X / U, Shift+F7 / Shift+E / T, F8 |
| Text and Font / Preferences | Ctrl+Shift+T / Ctrl+Shift+P |
| Bone / Pose tool, Pose Mode, Show Bones, Bones panel | J / O, Ctrl+Tab, Ctrl+Shift+H, Ctrl+Shift+J |
| Bind to Bone (objects + Shift+clicked bone) | Ctrl+P |
| Bind Smooth to Skeleton (several bones bend one shape) | Ctrl+Alt+P |
| Mesh tool (deform with a grid of points) | Shift+M |
| Contour Mesh tool (deform with points you place) | Shift+K |
| Previous / next frame, insert key, timeline | Ctrl+Left / Ctrl+Right, K, Ctrl+Alt+T |
| Previous / next keyframe | Left / Right |
| Play / pause (hold and drag to pan), export animation | Space, Ctrl+Shift+X |
| Undo / Redo | Ctrl+Z / Ctrl+Shift+Z, Ctrl+Y |
| Cut / Copy / Paste / Paste in place / Duplicate | Ctrl+X / Ctrl+C / Ctrl+V / Ctrl+Alt+V / Ctrl+D |
| Delete | Delete, Backspace |
| Select all / Deselect | Ctrl+A / Esc |
| Group / Ungroup | Ctrl+G / Ctrl+Shift+G, Ctrl+U |
| Next / previous switch child | Alt+. / Alt+, |
| Raise / Lower / To top / To bottom | PgUp / PgDown / Home / End |
| Rotate 90° CW / CCW, Flip horizontal / vertical | Ctrl+] / Ctrl+[, H / V |
| Object to path / Stroke to path | Ctrl+Shift+C / Ctrl+Alt+C |
| Union / Difference / Intersection / Exclusion | Ctrl++ / Ctrl+- / Ctrl+* / Ctrl+^ |
| Division / Cut path | Ctrl+/ / Ctrl+Alt+/ |
| Combine / Break apart / Simplify | Ctrl+K / Ctrl+Shift+K / Ctrl+L |
| Zoom in / out | + / -, mouse wheel |
| Zoom 1:1 / selection / drawing / page / center page | 1 / 3 / 4 / 5 / Ctrl+4 |
| Fill and Stroke / Layers and Objects | Ctrl+Shift+F / Ctrl+Shift+L |
| Align and Distribute / Transform / Document Properties | Ctrl+Shift+A / Ctrl+Shift+M / Ctrl+Shift+D |
| Resize page to selection (or drawing) | Ctrl+Shift+R |
| Add layer | Ctrl+Shift+N |
| Pan | Middle mouse drag, Space + drag |
| Grid / Rulers | # / Ctrl+R |
| Snapping on/off (magnet button, right of the tool controls bar) | % |
| New / Open / Save / Save as | Ctrl+N / Ctrl+O / Ctrl+S / Ctrl+Shift+S |
| Import SVG / Export panel | Ctrl+I / Ctrl+Shift+E |

Modifiers while dragging: **Shift** keeps proportions (shapes, scale handles)
or snaps angles to 15° (rotation, polygon tool); **Ctrl** draws shapes from the
center and constrains moves to one axis. Clicking an already selected object
toggles the scale/rotate handles (as in Inkscape).

Arrow keys move the selection with the Selector, by the step set in Preferences
(2 by default); **Shift** moves ten times as far and **Alt** one screen pixel.
Presses in a row are one undo step. With nothing selected, or with any tool that is not using
them, Left and Right go to the keyframes.

Pen tool: click adds a corner node, drag adds a smooth (symmetric) node;
click the first node to close, click the last node (or double-click), Enter or
Esc to finish an open path; Backspace removes the last node; Shift snaps the
segment or handle angle to 15°.

Pencil tool: drag to draw; the stroke is smoothed into Bézier curves (the
"Smoothing" value is in screen pixels). Release near the start to close the
path; start on an end node of the selected path to continue it. Open paths
drawn with the pen or pencil have no fill.

Path menu (as in Inkscape): booleans keep the bottom object's style; Division
cuts the objects below into filled pieces along the top one, Cut Path splits
their outlines into open pieces without fill (both delete the top object);
Combine joins objects into one path with the top object's style, Break Apart
puts every subpath in its own path; Stroke to Path turns a stroke into a filled
shape (fill and stroke become a group of two paths); Simplify removes nodes
(tolerance 0.002 × the selection size) and keeps sharp corners; Reverse flips
the path direction.

Align and Distribute: align to the last or first selected object, the biggest
or smallest one, the page, the drawing or the selection area (the anchor object
does not move); distribute edges, centers or equal gaps. Transform: move
(relative or absolute), scale (%), rotate, skew (degrees) or set the matrix,
for the selection or each object separately. Document Properties: page size,
background (unchecked = transparent), grid spacing and "Resize to Drawing or
Selection" with a margin; it measures strokes too, so nothing gets clipped.

SVG: File → Open also opens `.svg` files (as a new, unsaved document);
File → Import SVG adds one group per SVG layer to the current layer; the
Export panel writes standard SVG with Inkscape layers and node types; texts are
`<text>` with one `<tspan sodipodi:role="line">` per line, as in Inkscape.
Unsupported SVG features (flowed text, text on path, images, filters,
patterns, markers, dashes) are skipped and listed in a warning; a
text with several styles takes the first one.

Palette (bottom): click a swatch to set the fill of the selection, Shift+click
to set the stroke; the crossed swatch means none. The status bar shows the
selection's fill and stroke, the current layer, the cursor position and an
editable zoom field.

Spiral tool (I): drag from the center; the outer end follows the pointer,
Shift snaps its angle to 15°. Turns, divergence and inner radius are in the
tool controls bar. Spirals are saved to SVG as Inkscape spirals
(`sodipodi:type="spiral"`), so Inkscape can keep editing them.

Dropper (D): click picks the visible color under the pointer as the fill of the
selection (or of new objects when nothing is selected), Shift+click sets the
stroke, drag averages a circle, Alt picks the inverse color.

Measure (M): drag to measure; shows the length, the angle (counterclockwise,
as in Inkscape) and the crossings with objects with the length of each piece.
Shift snaps the angle to 15°; Esc clears the measurement.

Shape Builder (X): the selected objects are split into the pieces their
outlines form. Drag over pieces to unite them, Shift+drag to delete them,
click a piece to keep it. Enter (or the Apply button, or switching tools)
replaces the objects: if anything was united only the built shapes are kept,
otherwise all remaining pieces. Esc resets, Ctrl+Z undoes the last step.
Each piece takes the style of the topmost object covering it.

Paint Bucket (U): click inside an area closed by fills or strokes to create a
filled path (current fill, no stroke) on top of the current layer. Clicking
on an object fills its visible part. Shift+click adds the area to the
selected path, Ctrl+click sets the clicked object's fill. "Grow/shrink by"
enlarges or reduces the area. Works on the vector outlines, so the result is
exact; an area open to the page edge is refused.

Eraser (Shift+E): drag to erase with a round brush (width in screen pixels).
Cut mode removes the brushed area from objects (filled shapes may split into
several paths; unfilled paths are cut and the parts under the brush removed);
Delete mode deletes every touched object. With a selection only the selected
objects are erased.

Text (T): click on the canvas and type; Enter starts a new line, arrows,
Home / End, Backspace and Delete edit, Esc finishes. Click a text (or
double-click it with the selector) to edit it. The tool controls set the font,
size, bold / italic, alignment, line spacing and letter spacing of new texts
and of the selected ones. Text and Font (Ctrl+Shift+T) does the same in a
dock, with a box to edit the content ("Set as default" sets the font for new
texts). A text has one style; Path → Object to Path turns it into glyph
outlines. Fonts may be missing where an SVG is used, so Preferences → "Export
text as paths" writes texts as outlines on SVG export.

Clip and Mask (Object → Clip / Mask): select the objects and, on top, the
shape to use; Set Clip shows only the part of each object inside that shape,
Set Mask uses its brightness as opacity (white shows, black hides, grays and
gradients fade). The clip or mask moves with its object. Release puts the
shape back in the drawing so it can be edited and set again.

Skeletons (phase 3): in **edit mode** you draw the art and build skeletons;
in **pose mode** (Skeleton → Pose Mode, Ctrl+Tab) you pose them. Posing never
changes the art: Skeleton → Reset to Bind Pose brings everything back.

- Bone tool (J): drag to create a bone; dragging from a bone's tip makes a
  connected child, dragging elsewhere makes a child of the selected bone (or,
  with no bone selected, the first bone of a new skeleton). Drag a bone to
  move it, Alt+drag its tip to change its direction and length, Delete
  removes it with its children; Shift snaps to 15°. Bones snap to pivots.
  A bone that does not start at its parent's tip shows a dashed line to
  that tip (as in Blender), so you can see what it hangs from.
  - G (as in Blender): the selected bone follows the pointer. With
    snapping on, its head sticks to the tail (tip) of another bone; click
    there and it becomes a connected child of that bone. R asks whether to
    rotate around the head or the tail, then the bone turns with the
    pointer (Shift snaps to 15°). Click or Enter confirms, Esc or right
    click cancels; each is one undo step.
  - More keys with a bone selected: E extrudes a new bone from its tip, Shift+D
    duplicates it with its children, S changes its length, Alt+F makes it point
    the other way.
  - While G, R, S or E run, type a value (distance, degrees, factor or length) and
    press X or Y to lock an axis; Backspace corrects it.
  - Right click a bone: Clear Parent (it becomes a root bone and stays
    where it is: no more dashed line), Connect to Parent (moves its head to
    the parent's tail), Set Parent (any bone of the skeleton that is not
    its own child; it stays where it is), Move (G), Rotate (R), Length (S),
    Extrude (E), Duplicate (Shift+D), Subdivide (a chain over the same line; bound
    art and keys stay with the first piece), Switch Direction (Alt+F), Symmetrize
    (mirrors a bone named `.L` or `.R`, and its children, across the first root
    bone; run it again after editing one side), Rename…, Delete Bone.
- Bind: with the selector (S) select the objects or groups, Shift+click the
  bone (a click without Shift selects only the bone; Shift+click toggles
  bones and objects), then Skeleton → Bind to Bone (Ctrl+P, as in Blender)
  or the Bones panel; Unbind from Bone releases them.
- Mesh tool (Shift+M): click an object or group to put a grid over it, then drag its
  points; the art flows smoothly through them, and the stroke follows the edge with its
  width. Shift+click or drag around selects several points, Ctrl+A all; the arrows nudge
  them, Delete puts them back. The tool controls set the rows and columns and offer Reset,
  Apply (folds the deformation into a path) and Remove. The drawn art stays as it was until
  Apply. In pose mode with an animation a move keys the mesh at the current frame, so it
  animates; outside it, the deformation lasts. A piece with a mesh can also be bound to a bone:
  the mesh shapes it and the bone carries it. Gradients bend with the shape, also across the
  objects of a group, and export to SVG as thin flat bands; Apply refuses them, because a path
  cannot hold a bent gradient, so keep the mesh. Clips and masks do not deform, and
  Reverse, Simplify and Break Apart drop the mesh, so apply it first.
- Contour Mesh tool (Shift+K): the same idea with points you place, to follow the outline of a
  figure. Click an object, then click to place points: near the outline they snap to it (a
  preview shows where), and inside the object they stay where you click. Or set a number in the
  tool controls and press Auto, which puts them along the contour, corners first, also around
  the joined outline of a group. The shape passes exactly through each point, and adding a point
  does not change it, in any frame. Drag and select as in the Mesh tool; Delete removes points.
  An object has one mesh, of one kind: Remove it to use the other tool.
- Animation → Generate Motion…: keys a motion on the selected objects or the selected bone, so
  no point has to be worked out by hand. Wave (crests travel across it; "one side stays still"
  makes a flag), Float, Pulse and Sway; a bone can Float, Pulse and Sway. Choose the amount, how
  many cycles, the direction (0 is right, 90 is down), the frames and how often to key. It always
  comes back to where it started, so a whole animation loops by itself. "Add to the keys already
  there" layers it, so something can float and wave at once. An object with no mesh gets one of
  16 points on its contour. It is one undo step.
- Close, next to Loop in the Timeline: the last keys of each track go on to the first ones, so a
  loop needs no key to come back, and the curve runs smoothly through the join.
- Bind Smooth (Ctrl+Alt+P): select one continuous shape, such as a whole arm or
  a tail, and every bone of the skeleton bends it: of the selected bone's
  skeleton, or of the only one. Weights are automatic, by distance to the bones
  at rest, so editing the art never spoils them, and no extra nodes are needed.
  Bends past about 120° pinch the shape. Strokes keep their width; gradients,
  clips and masks do not bend. In the Bones panel these pieces say "(smooth)".
- Pose tool (O), keys with a bone selected: G moves, R rotates and S scales it with
  the pointer (type a value, X or Y lock an axis). Alt+G, Alt+R and Alt+S clear its
  move, rotation and scale. Ctrl+C copies the skeleton's pose, Ctrl+V pastes it and
  Ctrl+Shift+V pastes it mirrored (`.L` and `.R` bones swap). All of it is keyed when
  animating; right click a bone for the same commands.
- Pose tool (O): drag a bone to rotate it (children and bound art follow),
  drag a root bone's origin to move the skeleton, click a bound piece to
  select its bone; Shift snaps to 15°. The selected bone shows a curved
  rotate arrow past its tip and, on a root bone, a four-way move arrow on
  its origin; both can be dragged. Zoom and Measure also work in pose
  mode; other tools switch back to edit mode.
- Bones panel (Skeleton → Bones…, Ctrl+Shift+J): skeletons and their bones
  with the pieces bound to each; rename, show/hide a skeleton, drag a bone
  onto another to change its parent, new skeleton, delete, bind / unbind.
- Pivot: in the selector's rotate mode the center handle is the rotation
  center; drag it to a joint (it snaps), Shift+click resets it. It is saved
  as Inkscape's rotation center.
- SVG export writes what you see (posed in pose mode); the skeleton itself
  is saved in the `.chrproj` project.
- Poses and animation keys are stored relative to the rest pose, so moving
  or aiming a bone in edit mode after animating carries over to every key.
  Projects saved by older versions are converted when opened (they look the
  same); once saved again they no longer open in those older versions.
  Ungrouping a group bound to a bone binds each of its children instead.

Animation (phase 4): animations belong to the document, so one animation can
move several skeletons (a character and its weapon).

- Timeline (bottom dock, Animation → Timeline…): New / Duplicate / Rename /
  Delete animations, frame rate, length, loop. Choosing an animation enters
  pose mode; "(none: free pose)" goes back to each skeleton's free pose.
- Keys: with **Auto-Key** on (the default) posing a bone keys it at the
  current frame. With it off, changes stay pending until Insert Key (K),
  which keys the selected bone and the changed ones; going to another frame
  drops unkeyed changes. Between keys the pose is interpolated; before the
  first and after the last key the nearest one holds. Right click a key to
  choose how the pose moves from it to the next key:
  - Smooth (clamped), the default for new keys: a smooth curve through the
    keys that never goes past them (no bounce).
  - Smooth (TCB): a smooth curve shaped by the key's tension, continuity
    and bias (TCB Settings…, each from -1 to 1); with all at 0 it may go a
    little past a peak.
  - Linear, Ease in-out or Step (hold).
- In the timeline each bone has a row and keys are diamonds (linear);
  rounded squares are smooth keys (with a dot: TCB), circles ease, squares
  step. Click a frame to go there (drag to scrub), drag a key to move it,
  Delete removes the selected key.
- Visibility keys (sprite swaps such as mouths or hands): select objects (in
  the Layers panel) and press Show or Hide to switch them from the current
  frame on. Before an object's first visibility key (or a switch group's first
  switch key) it shows as the art stores it.
- Switch groups (the easier way to swap sprites): put the variants of a part
  in a group (mouth shapes, open / closed hands, eyes) and use Object →
  Switch Group (or right click it in the Layers panel). It then shows only
  one child; the others are greyed out in the Layers panel. Choose the shown
  child with right click → Show in Switch in the Layers panel, or with
  Object → Next / Previous Switch Child (Alt+. / Alt+,) on the group or one
  of its children. In pose mode with an animation each change is keyed at
  the current frame (a "⇄" row in the timeline; hover a key to see the
  child it shows); otherwise it changes the child the group shows by
  default. Bones, clips, PNG / sprite sheet and SVG export work as with any
  group (SVG export writes the other children hidden).
- Opacity and colours (damage flashes, fades, colour shifts): in pose mode
  with an animation, changing the opacity, a flat fill colour or a flat
  stroke colour of the selected objects (properties panel, palette,
  dropper) keys it at the current frame instead of changing the drawing.
  The opacity of a selected group multiplies the opacity of everything in
  it (overlapping pieces show through each other while it fades). Each
  animated property gets a "◐" row in the timeline with the same
  interpolation menu as bones (smooth by default). Gradients and "no paint"
  are not animated: those changes still edit the drawing, like stroke width
  and the other style settings. The properties panel shows the animated
  values of the current frame.
- Lip-sync (Animation → Import Lip-sync…): select the mouth switch group,
  then open a Papagayo `.pgo` file or a Rhubarb Lip Sync file (`.tsv`,
  `.xml`, `.json`; Rhubarb makes one automatically from a `.wav`). A table
  shows each phoneme with the mouth it shows, filled in by name (not case
  sensitive; `rest`, `X` and `closed` count as the same shape); change any
  of them, or choose "keep previous mouth". The keys start at the chosen
  frame (the current one by default), replace the group's keys in that
  stretch, and the animation grows if needed. The sound is not played.
- Keyframes (as in Synfig): named marks for the main poses of an animation
  (contact, passing, …), shown as triangles on the timeline ruler with a
  dashed line across the rows. Add one with "+ Keyframe" or Animation →
  Add Keyframe (current frame), or right click the ruler. A keyframe adds
  no keys by itself. Double click it to rename it; its right-click menu
  turns it on or off, duplicates it (keys every track at another frame
  with what it shows) or deletes it (with or without the keys at its
  frame). Left and Right jump to the previous and next keyframe.
  - Drag a keyframe to retime: the keys at its frame move with it, the keys
    between it and the neighbouring keyframes are stretched or squeezed in
    time (from frame 0 when there is none before), and after the last
    keyframe they shift with it. Keys squeezed onto the same frame keep
    one. Inactive keyframes (grey) move alone.
  - **Lock ◀ / Lock ▶** (on by default, remembered): keying a bone, opacity,
    colour, visibility or switch group between two keyframes first keys it
    at the previous / next keyframe with what it showed there, so the poses
    of the keyframes do not change. Lip-sync import ignores the locks.
- Play / pause with the Play button or Space; Ctrl+Left and Ctrl+Right step frames.
- Export panel (File → Export…, Ctrl+Shift+E, Image tab; File → Export Animation…,
  Ctrl+Shift+X, Animation tab; also Export… in the right-click menu). As in Inkscape, the area is
  Page, Drawing, Selection or Custom, with its numbers; typing a number makes it Custom, and
  Selection is off with nothing selected. Opening the panel with objects selected starts on
  Selection. "Only selected objects" hides the rest.
  - Image tab: PNG, lossless WebP or SVG, with scale and background.
  - Animation tab: tick one or several animations (the active one starts ticked), choose the frame
    range and how many images to take from it, evenly spread (All takes every frame). Animated
    files and sheets then play at the speed that keeps the duration. A looping animation
    leaves out the end of the range, so the loop does not stutter; one that plays once keeps
    its first and last frames. The panel lists the frames chosen. In an animation Selection
    fits the selected objects in every frame, so they do not jump.
  - GIF, APNG and WebP: one animated file per animation, lasting what the animation lasts. A GIF
    has 256 colours and no soft transparency, so choose a background for clean edges. The APNG is
    named `.png` (every viewer opens it); a sheet exported to the same folder takes the same
    name, so give each its own folder.
  - SVG frames: one vector file per image.
  - Godot: one sprite sheet per animation and `<name>.tres`, a Godot 4
    SpriteFrames resource with every animation (fps and loop); keep the PNGs
    next to it and use it in an AnimatedSprite2D.
  - Unity: one sprite sheet per animation with its `.png.meta`, imported as
    Sprite (Multiple) and already sliced (`Walk_0`, `Walk_1`…; pivot at the
    center). Select the sprites and drag them into the scene to make a clip.
  - JSON: sprite sheet plus TexturePacker "JSON Hash" data (Phaser and most
    engine importers read it).
  - PNG frames: one PNG per image.

Right click an object: it is selected, unless it already is part of the selection, and a menu
offers Cut, Copy, Paste, Duplicate, Delete, Group, Ungroup, the order in the stack, Flip, Rotate,
Path and Clip and Mask, plus binding when the document has a skeleton. It works with most tools,
but not while typing a text or drawing with the pen.

Zoom tool (Z): click zooms in, Shift+click or right click zooms out, drag a
rectangle to zoom to it.

Preferences (Edit → Preferences, Ctrl+Shift+P): snap distance, pencil
smoothing, eraser width, Path → Simplify threshold, paste offset, arrow key step and "Export
text as paths"; the Appearance section chooses the theme and the language (see "Themes and
languages"). Changes apply at once (a new language restarts the app, with the project) and are
remembered for the next session; "Reset to defaults" restores them.

Snapping (magnet button or View → Snapping): moving, scaling, drawing shapes, pen clicks and
node/handle drags snap to nodes, object edges, bounding box corners/midpoints/
centers, the page and the grid (only while the grid is shown). Points win over
edges; tolerance 8 screen pixels; an orange marker shows the target.

Layers panel: topmost objects first. Click a layer to make it current, click
objects to select them (also hidden or locked ones), double-click to rename,
use the Show / Lock columns, and drag items to reorder or move them into
other layers and groups (they keep their place on the canvas).

Gradients: with an object selected, choose Linear or Radial fill in the Fill and
Stroke panel, or drag across selected objects with the Gradient tool (G). Either way
its line shows on the canvas, with a handle per stop in the stop's colour. Drag the
handles to edit; Shift snaps to 15°, Shift+drag on a radial center moves the focus.
Double-click the line to add a stop. Click a stop, also those at the ends, and then a
colour of the palette to colour it, or double-click it to choose one; Delete removes
it while two remain. The panel lists the stops too, and marks the selected one.

Panels: close one from the × on its tab, or from its title bar when it is alone or
floating, and open it again from its menu. Drag the separator between panels to
resize them, also to make the timeline taller or shorter. The app remembers which
panels are open and their sizes.

Node tool: click a node to select it (Shift+click toggles, drag a box to
select several); drag nodes, handles or segments to reshape; click a segment
to select its nodes, double-click it to insert a node; Ctrl+click cycles the
node type, Ctrl+Alt+click deletes a node.

| Node tool action | Shortcut |
|---|---|
| Delete nodes (keeps the shape) | Delete, Backspace |
| Insert nodes in selected segments | Insert |
| Join end nodes / join with a segment | Shift+J / Alt+J |
| Break path at nodes | Shift+B |
| Corner / smooth / symmetric / auto node | Shift+C / Shift+S / Shift+Y / Shift+A |
| Segments to lines / curves | Shift+L / Shift+U |
| Select all nodes / deselect | Ctrl+A / Esc |

## Licence

MIT (`LICENSE`). The release builds include Qt and PySide6 under the GNU LGPL v3 and other
open-source components: `packaging/THIRD-PARTY-NOTICES.txt`; `packaging/build.py` puts every
licence text in the release's `licenses` folder.
