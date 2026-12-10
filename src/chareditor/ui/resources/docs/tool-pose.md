# Pose

Shortcut: `O`.

Poses bones, in pose mode. Posing never changes the art.

## With the mouse

- **Drag a bone** to rotate it: its children and bound art follow. Shift snaps to 15°.
- **Drag a root bone's origin** to move the skeleton.
- **Click a bound piece** to select its bone.
- The selected bone shows a curved rotate arrow past its tip and, on a root bone, a four-way move arrow on its origin. Both can be dragged.

## Keys

With a bone selected:

| Key | What it does |
|---|---|
| `G`, `R`, `S` | Move, rotate and scale it with the pointer. Type a value, and `X` or `Y` lock an axis. |
| `Alt+G`, `Alt+R`, `Alt+S` | Clear its move, rotation and scale. |
| `Ctrl+C` | Copies the skeleton's pose. |
| `Ctrl+V` | Pastes the pose. |
| `Ctrl+Shift+V` | Pastes it mirrored: `.L` and `.R` bones swap. |
| `Space` | Plays or pauses the animation, as with every tool. |
| `Left`, `Right` | Go to the previous and next keyframe. |
| `Ctrl+Left`, `Ctrl+Right` | Go to the previous and next frame. |

All of it is keyed when animating, and right clicking a bone offers the same commands.
