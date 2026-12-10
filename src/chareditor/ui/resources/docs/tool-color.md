# Gradient, Dropper, Paint Bucket

## Gradient

Shortcut: `G` or `Ctrl+F1`.

Drag across the selected objects to give them a gradient. Its line shows on the canvas, with a handle per stop in the stop's colour.

- **Drag the handles** to edit. Shift snaps to 15°, and Shift+drag on a radial center moves its focus.
- **Double-click the line** to add a stop.
- **Click a stop**, also those at the ends, **and then a colour of the palette** to colour it, or **double-click it** to choose a colour.
- `Delete` removes the selected stop, while two remain.

[Fill and Stroke](panel-fill-stroke.md) lists the stops too. Gradients also bend with [meshes](tool-mesh.md).

## Dropper

Shortcut: `D` or `F7`.

**Click** picks the visible colour under the pointer as the fill of the selection, or of new objects when nothing is selected. **Shift+click** sets the stroke instead. **Drag** averages a circle, and **Alt** picks the inverse colour.

## Paint Bucket

Shortcut: `U` or `Shift+F7`.

**Click** inside an area closed by fills or strokes to create a filled path there, with the current fill and no stroke, on top of the current layer. Clicking on an object fills its visible part. **Shift+click** adds the area to the selected path, and **Ctrl+click** sets the clicked object's fill.

It works on the vector outlines, so the result is exact. An area open to the page edge is refused.

Tool controls:

- **Grow/shrink by:** enlarges the area, or reduces it with a negative value.
