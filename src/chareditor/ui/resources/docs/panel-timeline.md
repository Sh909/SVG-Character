# Timeline

Open it with `Ctrl+Alt+T`. It sits at the bottom of the window; drag its top edge to change its height. See [Animation](guide-animation.md) for how keys work.

## First row: the animation

- The list chooses the animation, which enters pose mode. **(none: free pose)** goes back to each skeleton's free pose.
- **New, Duplicate, Rename, Delete**.
- **fps:** frames per second.
- **frames:** how long it is.
- **Loop:** it starts again at the end.
- **Close:** the last keys of each track go on to the first ones, so a loop needs no key to come back, and the curve runs smoothly through the join.

## Second row: playing and keying

- The first, previous, next and last frame buttons, **Play** (`Space`) and **Frame**. `Ctrl+Left` and `Ctrl+Right` step through frames, and `Left` and `Right` through keyframes.
- **Show Bones:** hides the bones on the canvas, to see the character, or whatever is animated, without them (`Ctrl+Shift+H`).
- **Auto-key:** posing a bone keys it at the current frame. Off, changes stay pending until **Key (K)**, and going to another frame drops them.
- **Show, Hide:** key the selected objects visible or hidden from this frame on.
- **+ Keyframe:** marks this frame as a keyframe.
- **Lock ◀, Lock ▶:** keying between two keyframes first keys the track at the previous or next keyframe with what it showed there, so the poses of the keyframes do not change.

## The rows

Each animated bone or property has a row. A "⇄" row is a switch group, a "◐" row an animated property, and a "▦" row a mesh.

- **Click a frame** to go there, and drag to scrub.
- **Drag a key** to move it. `Delete` removes the selected key.
- **Keys show how they move on:** diamonds are linear, rounded squares smooth (with a dot: TCB), circles ease, and squares step.
- **Right click a key** to choose its interpolation, with TCB Settings… for tension, continuity and bias, or Delete key.

## The ruler

Keyframes are triangles on the ruler, with a dashed line across the rows.

- **Double-click one** to rename it.
- **Drag one** to retime: see [Animation](guide-animation.md).
- **Right click the ruler** to add one, and right click one for Rename…, Active, Duplicate to Frame…, Delete Keyframe, and Delete Keyframe and Its Keys.
