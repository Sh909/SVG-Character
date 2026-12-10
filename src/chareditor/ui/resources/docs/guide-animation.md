# Animation

Animations belong to the document, so one animation can move several skeletons, such as a character and its weapon. Create them in the [Timeline](panel-timeline.md).

## Keys

With **Auto-Key** on, the default, posing a bone keys it at the current frame. With it off, changes stay pending until Insert Key (`K`), which keys the selected bone and those changed; going to another frame drops what was not keyed.

Between keys the pose is interpolated. Before the first key and after the last, the nearest one holds. For a loop that needs no key to come back, turn on **Close** in the Timeline.

## Interpolation

Right click a key to choose how it moves on to the next:

- **Smooth (clamped):** the default. A smooth curve through the keys that never goes past them, so it does not bounce.
- **Smooth (TCB):** a smooth curve shaped by the key's tension, continuity and bias, from -1 to 1, in TCB Settings…. With all at 0 it may go a little past a peak.
- **Linear, Ease in-out** or **Step (hold)**.

## What can be animated

- **Bones,** with the Pose tool.
- **Meshes,** with the [Mesh tools](tool-mesh.md): a move keys the current frame.
- **Opacity and flat colours,** for damage flashes, fades and colour shifts: in pose mode with an animation, changing the opacity, a flat fill or a flat stroke of the selected objects keys it at the current frame, instead of changing the drawing. This goes for the panel, the palette and the dropper. A group's opacity multiplies that of everything in it. Gradients and "no paint" are not animated: those changes still edit the drawing, as stroke width does.
- **Visibility and sprite swaps:** see [Sprite Swaps and Lip-sync](guide-swaps.md).

To have motion worked out for you, see [Generating Motion](guide-motion.md).

## Keyframes

Named marks for the main poses of an animation, such as contact and passing, as in Synfig. They show as triangles on the ruler. Add one with **+ Keyframe**, or by right clicking the ruler. A keyframe adds no keys by itself. `Left` and `Right` jump between them.

- **Drag a keyframe to retime:** the keys at its frame move with it, the keys between it and the neighbouring keyframes are stretched or squeezed in time, from frame 0 when there is none before, and after the last keyframe they shift with it. Keys squeezed onto one frame keep one. Inactive keyframes, in grey, move alone.
- **Duplicate to Frame…** keys every track at another frame with what the keyframe shows.
- **Lock ◀ and Lock ▶,** on by default and remembered: keying between two keyframes first keys the track at the previous or next keyframe with what it showed there, so the poses of the keyframes do not change.

## Playing

Use the Play button or `Space`. `Ctrl+Left` and `Ctrl+Right` step through frames.
