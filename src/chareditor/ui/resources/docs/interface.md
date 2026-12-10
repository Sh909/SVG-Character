# The Interface

## The parts of the window

- **Menus**, at the very top: see [Menus](menus.md).
- **Commands bar**, below them: the most common commands as buttons.
- **Tool controls bar**, below that: the options of the current tool. It changes with the tool.
- **Toolbox**, at the left: every [tool](tool-select.md).
- **Canvas**, in the middle: the page, on a checkerboard that stands for transparency.
- **Docked panels**, at the right, as tabs.
- **Palette**, under the canvas: click a colour to set the fill of the selection, Shift+click to set its stroke. The crossed swatch means none. With a gradient stop selected, it colours the stop.
- **Timeline**, at the bottom: see [Timeline](panel-timeline.md).
- **Status bar**, at the very bottom: the selection's fill and stroke, the current layer, messages, the cursor position and an editable zoom field.

Show or hide the bars from View ▸ Show/Hide.

## Moving around the canvas

| Action | How |
|---|---|
| Pan | Middle mouse drag, or Space + drag |
| Zoom in or out | Mouse wheel, or `+` and `-` |
| Zoom to the selection, the drawing, the page | `3`, `4`, `5` |
| Zoom 1:1, center the page | `1`, `Ctrl+4` |

## The space bar and the arrow keys

**Space** plays or pauses the animation. Hold it and drag on the canvas to pan instead: letting it go after a drag does not play.

**Left** and **Right** go to the previous and next keyframe, and **Ctrl+Left** and **Ctrl+Right** to the previous and next frame. But what you are working on comes first:

- With the [Selector](tool-select.md) and objects selected, the plain arrows move them. Deselect with `Esc` to use the arrows on the timeline.
- With a [mesh tool](tool-mesh.md) and points selected, the plain arrows nudge them.
- While typing a [text](tool-text.md), they move the cursor, and Space types a space.
- In a number or text field they edit that field; press Enter or click the canvas to finish.
- During a drag, or while `G`, `R`, `S` or `E` run on a bone, they do nothing, so the frame cannot change in the middle.

## Modifiers while dragging

- **Shift** keeps proportions (shapes, scale handles) or snaps angles to 15° (rotation, polygons, the pen).
- **Ctrl** draws shapes from their center and keeps moves to one axis.

## The right-click menu

Right click an object: it is selected, unless it is already part of the selection, and a menu offers Cut, Copy, Paste, Paste In Place, Duplicate, Delete, Group, Ungroup, the order in the stack, Flip, Rotate, Export…, Path and Clip and Mask, plus binding when the document has a skeleton. Right click empty canvas to get the menu of what is selected, or Paste and Select All when nothing is.

It works with most tools, but not while typing a text or drawing with the pen. The Zoom tool zooms out instead, and the Bone and Pose tools show the menu of the bone clicked.

## Panels

Close a panel from the × on its tab, or from its title bar when it is alone or floating, and open it again from its menu. Drag the separator between panels to resize them, also to make the timeline taller or shorter. Drag a tab to move a panel elsewhere. The app remembers which panels are open and their sizes.

## Snapping

Turn it on and off with the magnet button at the right of the tool controls bar, or with `%`. The arrow beside the button, and View ▸ Snapping, choose what to snap to: Grid, Nodes, Object Edges, Bounding Boxes and Page.

Moving, scaling, drawing shapes, pen clicks and node or handle drags all snap. Points win over edges, an orange marker shows the target, and the grid only counts while it is shown. The distance is set in [Preferences](panel-preferences.md).

## Undo

Almost everything can be undone with `Ctrl+Z` and redone with `Ctrl+Shift+Z` or `Ctrl+Y`. A whole drag is one step, and so are several arrow key presses in a row.
