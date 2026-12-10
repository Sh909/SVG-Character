# Getting Started

Character Editor makes SVG assets for video games, such as characters, props and interface elements, and animates them with 2D bones. It is laid out like Inkscape, and keeps its shortcuts, so Inkscape users will feel at home.

## Your first animated character

1. **Draw the parts.** Press `R` for the [Rectangle](tool-shapes.md) tool and drag on the page, then `E` for the Ellipse. Click a colour in the palette at the bottom to fill what is selected, and Shift+click to set its stroke.
2. **Group what moves together.** Press `S` for the [Selector](tool-select.md), select some objects, right click them and choose Group.
3. **Build a skeleton.** Press `J` for the [Bone](tool-bone.md) tool and drag from a joint to the next. Dragging from a bone's tip makes a connected child.
4. **Bind the art.** With the Selector, select a part, Shift+click its bone and press `Ctrl+P`. See [Skeletons and Binding](guide-skeleton.md).
5. **Animate.** In the [Timeline](panel-timeline.md) press New. Go to a frame and, with the [Pose](tool-pose.md) tool (`O`), drag a bone: with Auto-Key on, that keys it there. Press Play to watch.
6. **Or generate the motion.** Select an object and use Animation ▸ Generate Motion… for a [wave, a float, a pulse or a sway](guide-motion.md), with no keys to work out.
7. **Export.** Press `Ctrl+Shift+X` for the [Export](panel-export.md) panel: a GIF, frames, or a sprite sheet for Godot or Unity.

Save your work with `Ctrl+S`. Projects are `.chrproj` files.

## Two modes

- **Edit mode** is where you draw the art and build skeletons.
- **Pose mode** (`Ctrl+Tab`) is where you pose and animate. Posing never changes the art: it only changes how the art is shown, and Reset to Bind Pose brings everything back.

Choosing an animation in the Timeline enters pose mode. The Pose, Zoom, Measure, Mesh Deform and Contour Mesh tools work there; the others go back to edit mode.

## Where to go next

- [The Interface](interface.md): the parts of the window.
- [Menus](menus.md): what every menu entry does.
- [Keyboard Shortcuts](shortcuts.md): all of them on one page.
- Search with the box at the top left of this window (`Ctrl+F`).
