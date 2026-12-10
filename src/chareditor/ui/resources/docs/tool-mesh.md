# Mesh Deform and Contour Mesh

Both bend an object or group with points you drag. The art flows smoothly through them, and the stroke follows the edge with its usual width. Gradients bend with the shape, across all the objects of a group too.

The drawn art stays as it was until Apply, so a deformation can always be changed or removed. An object has one mesh, of one kind: Remove it to use the other tool.

Where a mesh change goes depends on the mode:

- **In pose mode with an animation,** a move keys the mesh at the current frame, so it animates.
- **Otherwise,** the deformation lasts.

A piece with a mesh can also be bound to a bone: the mesh shapes it and the bone carries it. To move it without working out points, see [Generating Motion](guide-motion.md).

## Mesh Deform

Shortcut: `Shift+M`.

A grid over the object, for broad deformations such as a flag or a squash.

Click an object or group to put a grid over it, and drag its points.

Tool controls:

- **Rows** and **Columns:** the size of the grid. Changing them keeps the deformation as near as the new grid allows.
- **Reset:** puts every point back at rest.
- **Apply:** folds the deformation into the art, whose shapes become paths. The mesh and its keys go.
- **Remove:** takes the mesh off; the art goes back to how it was drawn.

## Contour Mesh

Shortcut: `Shift+K`.

Points you place, to follow the outline of a figure.

Click an object or group, then click to place points. Near the outline they snap to it, and a preview shows where; inside the object they stay where you click. The shape passes exactly through each point, and adding a point does not change the shape, in any frame.

Tool controls:

- **Points** and **Auto:** puts that many points along the contour, corners first, in place of those there are. On a group they go around the joined outline of its shapes.
- **Reset, Apply** and **Remove,** as above.

## Keys, in both

| Key | What it does |
|---|---|
| Shift+click, or drag around | Selects several points. |
| `Ctrl+A` | Selects all the points. |
| Arrow keys | Nudge the selected points. With none selected, `Left` and `Right` go to the keyframes. |
| `Ctrl+Left`, `Ctrl+Right` | Go through the frames. |
| `Delete` | Mesh Deform puts them back at rest; Contour Mesh removes them. |
| `Esc` | Deselects the points, then the object. |

## Things to know

- **Apply refuses a bent gradient,** because a path cannot hold one. Keep the mesh: it renders and exports as shown.
- **Clips and masks do not bend.**
- **Reverse, Simplify and Break Apart drop the mesh,** so apply it first.
- In SVG, a bent gradient is written as thin flat bands. See [SVG Files](guide-svg.md).
