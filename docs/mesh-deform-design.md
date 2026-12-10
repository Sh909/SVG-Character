# Mesh deformation design

Status: **approved and implemented, 2026-11-06.** Smooth (Catmull-Rom), constant stroke
width, keys, and bones on top, as the user chose. Mesh points weighted to bones, as in Spine,
can come later.

The user asked for a tool that deforms objects with a mesh, where the stroke follows the
deformed edge and the mesh can be used for animation or for a lasting deformation. The
"Scope" rule keeps Inkscape's *mesh gradient* out; this is a different thing, a deformer,
and the user asked for it.

## Reference

Reference only, nothing is copied.

- **Inkscape's Lattice Deformation** (`live_effects/lpe-lattice2.cpp`): a grid of points
  moves the nodes of a path, non-destructively. No animation, as Inkscape has none.
- **Synfig's skeleton deformation layer** (`layer_skeletondeformation.cpp`): a grid
  deforming rendered pixels, which loses the vector result. Not taken.
- **Spine and DragonBones meshes:** animatable vertices, keyed per frame, and vertices
  weighted to bones. The model for what a game animator expects.

## The approach

The mesh is a grid of control points over an object's bounding box at rest. Each outline
point is found in the undeformed grid and mapped to the deformed one. It reuses what
weighted bindings built:

- **Outlines, not pixels.** The result stays vector, and any element works (shapes and
  text through `outline()`).
- **Subdivision when drawn.** Long edges are split (`skinning.py`), so a rectangle
  curves with the grid without extra nodes.
- **The stroke follows by construction:** it is drawn along the deformed outline.
- **The art is not changed:** the mesh is stored beside it, and the outline is replaced
  when shown. "Apply" bakes it into a path if wanted.

### Data

```python
@dataclass(frozen=True)
class Mesh:
    rows: int
    cols: int
    box: BBox  # the grid at rest
    offsets: tuple[Point, ...]  # (rows + 1) * (cols + 1) moves from the rest grid
    transform: Transform  # grid space to the node's local coordinates
```

- `Element.mesh` and `Group.mesh`, additive fields with defaults: old files load and
  `FORMAT_VERSION` stays 2.
- A group's mesh deforms everything inside it, as one.
- `Animation.mesh_tracks`: node id -> keys holding all offsets, interpolated like bones
  (linear, step, ease, clamped, TCB). The timeline gets a row per mesh.

### Display

`Display.deformed` already replaces outlines. Two changes:

- A mesh shows **in edit mode too**, while `RigState.display` returns `REST` there. So the
  mesh goes through the display in both modes, and selection boxes and hit testing use
  the shown outline.
- **Order:** mesh first, then bones. The mesh shapes the piece, and the bones carry it.
  A rigid piece keeps its delta; a smooth one is skinned from the meshed outline.

## The tool

- **Mesh tool:** click an object to give it a grid; drag points. Rubber band and Shift
  select several; the arrows nudge them. Rows and columns in the tool controls.
- In pose mode with an animation a drag keys the mesh at the current frame, as bones do.
- **Commands:** Reset, Remove, and Apply, which bakes it into a path (tool controls).
- **AI tools:** `create_mesh`, `set_mesh`, `key_mesh`, `apply_mesh`, `remove_mesh`.

## Known limitations

- Clips and masks do not deform, as with weighted bindings. Gradients do: see below.
- SVG export writes the deformed outline as a `<path>`, so another program sees a plain
  path, not a mesh.
- Sprite sheets show the deformation, because they are rendered. A game engine's own
  mesh system is not targeted.

## Found while building it

- `transform` is in the data because an element folds transforms into its geometry, as a
  rectangle does a scale, which changes its local coordinates under the mesh.
- A static mesh does not go through the display: `Element.shown_outline` applies it, so
  selection boxes, hit testing, snapping and booleans all see the shape as shown.
- Other path operations (reverse, simplify, break apart) read the stored nodes and drop
  the mesh: apply it first.
- **Performance:** 50 meshed shapes took 102 ms a frame, past the 30 ms budget. What stays the
  same between frames is now cached (`_rest_outline`): 8 ms, with one point moved per shape.
  The first frame fills the cache and takes 96 ms.
- The node tool shows and edits the nodes at rest, not as bent.

## Gradients through a mesh (2026-11-06)

No renderer draws a gradient along a curved axis, but a gradient has one colour along each line
across its axis (each circle, if radial). `core/gradient_bands.py` keeps those lines as points,
sends them through the same meshes as the outline (`Element.mesh_chain`, `bend_points`), and
fills between each two lines with one flat colour, at most 2 of 255 away from the next.

- Only for a gradient an active mesh bends; otherwise the renderer draws the real gradient.
- Bands share their points and are not smoothed: smoothing both sides of an edge shows the
  background through it. Qt does not smooth clip paths, so the bands go to a layer that a
  smooth mask of the shape cuts.
- SVG: a group with a `clipPath` of the shape, the bands with `shape-rendering="crispEdges"`,
  and flat paint as a plain path. Bands are coarser than on screen (5 levels of a channel, not 2),
  with each point written from the one before at two decimals: around 80 KB a shape, down from
  400 KB. Opaque bands also have a thin outline of their colour, as a viewer that ignores
  crispEdges, like our own importer, would show hairlines between them.
- Stroke gradients bend too, in the area of the stroke.
- Apply refuses: a path holds one gradient, which would snap back straight.
- Smooth bones do not bend gradients (the colours follow the mesh only).

## Contour mesh (2026-11-06)

The user asked for a second mesh whose points they choose, to follow the contour of the figure,
placed by hand and automatically. `PointMesh` beside the grid's `Mesh`, both `AnyMesh`, with the
same bending path: a mesh's `shape` (what stays the same between frames) gives each outline
point's influence, and `coefficients()` (from the offsets) multiply it.

- **Thin-plate spline**, solved in plain Python up to 64 points. It passes exactly through the
  points, and it is the smoothest function that does, so adding a point on the current shape
  changes nothing. That is why a point can be added on a deformed contour, in any key. Fewer than
  3 points or points on a line have no spline: they fall back to inverse distance weights.
- A click's place at rest comes from a fixed-point search (`rest_of`).
- **Auto** (`contour_samples`): outer contours only, shared out by length, corners over 30
  degrees first, evenly between. A group's closed shapes are joined with Skia first.
- The overlay draws the shape's own contour, not lines between points: the order of the points
  means nothing, so such lines would only mislead.
- An object has one mesh, of one kind. Each tool shows its own kind and says so about the other.
- Timing of a drag over a gradient: 25 ms with 12 points, 30 ms with 24, 60 ms with 64.

## Steps (app starts and tests pass after each)

1. `core/mesh.py`: the grid and the mapping (pure, no Qt).
2. Fields, commands, the display in both modes, painter, hit testing, boxes.
3. The tool: grid, dragging, several points, controls.
4. Animation: `mesh_tracks`, keys, timeline rows.
5. Apply, SVG export, sprites verified, AI tools.
6. Performance check, visual check on a real window, docs.
