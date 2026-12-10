# Bone

Shortcut: `J`.

Builds skeletons. See [Skeletons and Binding](guide-skeleton.md) for how they work with the art.

## With the mouse

- **Drag** to create a bone. From a bone's tip it makes a connected child; elsewhere, a child of the selected bone or, with no bone selected, the first bone of a new skeleton.
- **Drag a bone** to move it, and **Alt+drag its tip** to change its direction and length. Shift snaps to 15°, and bones snap to pivots.
- A bone that does not start at its parent's tip shows a dashed line to that tip, as in Blender, so you can see what it hangs from.

## Keys

With a bone selected:

| Key | What it does |
|---|---|
| `G` | Moves the bone with the pointer. With snapping on, its head sticks to the tail of another bone, and clicking there makes it a connected child of that bone. |
| `R` | Asks whether to rotate around the head or the tail, then turns it with the pointer. Shift snaps to 15°. |
| `S` | Changes its length. |
| `E` | Extrudes a new bone from its tip. |
| `Shift+D` | Duplicates it with its children. |
| `Alt+F` | Makes it point the other way. |
| `Delete` | Removes it with its children. |

While `G`, `R`, `S` or `E` run, type a value (distance, degrees, factor or length), and press `X` or `Y` to lock an axis; `Backspace` corrects it. Click or `Enter` confirms; `Esc` or right click cancels. Each is one undo step.

## The right-click menu

Right click a bone:

- **Clear Parent:** it becomes a root bone and stays where it is.
- **Connect to Parent:** moves its head to the parent's tail.
- **Set Parent:** any bone of the skeleton that is not its own child; it stays where it is.
- **Move (G), Rotate (R), Length (S), Extrude (E), Duplicate (Shift+D)**.
- **Subdivide:** a chain over the same line. Bound art and keys stay with the first piece.
- **Switch Direction (Alt+F)**.
- **Symmetrize (.L / .R):** mirrors a bone named `.L` or `.R`, and its children, across the first root bone. Run it again after editing one side.
- **Rename…** and **Delete Bone**.
