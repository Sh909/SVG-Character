# Rectangle, Ellipse, Star, Spiral

Drag on the canvas to draw. Shift keeps proportions, and Ctrl draws from the center. New shapes take the current style, and can be scaled later without losing their kind.

## Rectangle

Shortcut: `R` or `F4`.

Tool controls:

- **Rx, Ry:** the radii of the rounded corners.

## Ellipse / Arc

Shortcut: `E` or `F5`.

Draws an ellipse in the box you drag; Shift makes a circle. It has no tool controls.

## Star / Polygon

Shortcut: `*` or `Shift+F9`.

Drag from the center; the first corner follows the pointer, and Shift snaps its angle to 15°.

Tool controls:

- **Star:** a star when on, a regular polygon when off.
- **Corners:** how many.
- **Spoke ratio:** how far in the inner points of a star are.

## Spiral

Shortcut: `I` or `F9`.

Drag from the center; the outer end follows the pointer, and Shift snaps its angle to 15°. Spirals are saved to SVG as Inkscape spirals, so Inkscape can go on editing them.

Tool controls:

- **Turns:** the number of revolutions.
- **Divergence:** how much denser or sparser the outer revolutions are; 1 is uniform.
- **Inner radius:** the radius of the innermost revolution, relative to the spiral's size.
