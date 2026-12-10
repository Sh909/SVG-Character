# Selector

Shortcut: `S` or `F1`.

Selects, moves, scales and rotates objects.

## With the mouse

- **Click** an object to select it: the top-level object in its layer, so a group is selected whole. **Shift+click** adds it to the selection or takes it out.
- **Drag an object** to move the selection. Ctrl keeps the move to one axis.
- **Drag on empty canvas** to select what the rectangle fully encloses.
- **Click a selected object** to go between its scale handles and its rotate handles.
- **Scale handles:** corners and sides. Shift keeps proportions.
- **Rotate handles:** corners. Shift snaps to 15°.
- **Center handle**, in rotate mode: the rotation center, or pivot. Drag it to a joint, where it snaps; Shift+click resets it. It is saved as Inkscape's rotation center.
- **Double-click a text** to edit it.

## Bones

Bones at rest can be picked too: click a bone to select it alone, and Shift+click it to keep the selected objects as well, so that Bind to Bone (`Ctrl+P`) has both.

## Keys

- **Arrow keys** move the selection by the step set in [Preferences](panel-preferences.md), 2 by default. Shift moves ten times as far, and Alt one screen pixel. Presses in a row are one undo step. With nothing selected, `Left` and `Right` go to the keyframes instead; `Ctrl+Left` and `Ctrl+Right` always go through the frames.
- `Esc` deselects.

## Tool controls

- **X, Y, W, H:** the position and size of the selection.
- **Lock proportions:** changing W also changes H, and the other way round.
- **Select All, Deselect**.
- **Rotate 90° CCW, Rotate 90° CW, Flip Horizontal, Flip Vertical**.
- **Lower to Bottom, Lower, Raise, Raise to Top**.
