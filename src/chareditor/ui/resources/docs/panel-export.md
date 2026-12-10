# Export

Open it with `Ctrl+Shift+E` for the Image tab, or `Ctrl+Shift+X` for the Animation tab. Export… in the right-click menu also opens it. It exports what the document shows: the pose, the frame and the meshes.

## The area

As in Inkscape, the buttons choose what to export:

- **Page**.
- **Drawing:** all that shows.
- **Selection:** the selected objects. It cannot be chosen with nothing selected, and opening the panel with objects selected starts on it.
- **Custom:** the numbers **X, Y, W, H**. Typing a number switches to it.

**Only selected objects** hides everything else, also inside a bigger area.

## Image tab

- **Scale:** pixels per document unit. **Size** shows the result in pixels.
- **Format:** PNG, WebP (lossless) or SVG (vector).
- **Background:** Transparent, White, Black or Custom…. An SVG has none.
- **File**, **Browse…** and **Export**.

## Animation tab

Tick one or several animations; the active one starts ticked.

- **First frame, Last frame:** the range.
- **Images:** how many to take from the range, evenly spread; All takes every frame. The line below lists the frames and the speed. Animated files and sheets play at the speed that keeps the duration. A looping animation leaves out the end of the range, so the loop does not stutter; one that plays once keeps its first and last frames.
- The **area**. In an animation, Drawing and Selection fit the art in every frame, so it does not jump; only Custom shows numbers.
- **Format:** see below.
- **Scale**.
- **Padding:** transparent pixels around the art, when the area is fitted.
- **Spacing, Columns:** the gap between the cells of a sheet, and how many across. Auto makes it about square.
- **Background**.
- **Folder, File name** and **Export**.

## Formats

| Format | What it writes |
|---|---|
| GIF (256 colours) | One animated file per animation. It has no soft transparency, so choose a background for clean edges. |
| APNG (full alpha) | One animated file, with full colour and transparency. It is named `.png`, which every viewer opens: an APNG is a PNG that animates. A sheet exported to the same folder takes the same name, so give each its own folder. |
| WebP (small file) | One animated file, lossless, with full colour and transparency. |
| PNG frames | One PNG per image. |
| SVG frames | One vector file per image. |
| Sheet + Godot | One sprite sheet per animation and a `.tres`, a Godot 4 SpriteFrames resource with every animation, its fps and loop. Keep the PNGs next to it, and use it in an AnimatedSprite2D. |
| Sheet + Unity | One sprite sheet per animation with its `.png.meta`, imported as Sprite (Multiple) and already sliced, with the pivot at the center. Select the sprites and drag them into the scene to make a clip. |
| Sheet + JSON | A sprite sheet with TexturePacker "JSON Hash" data, which Phaser and most engine importers read. |

File names and folders follow the project until you change them. The result, or why it failed, shows at the bottom of the tab.
