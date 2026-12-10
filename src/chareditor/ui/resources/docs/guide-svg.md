# SVG Files

## Opening and importing

- **File ▸ Open…** opens an `.svg` as a new, unsaved document.
- **File ▸ Import…** adds one group per SVG layer to the current layer.

Flowed text, text on a path, images, filters, patterns, markers and dashes are not supported: they are skipped and listed in a warning. A text with several styles takes the first one.

## Exporting

The [Export](panel-export.md) panel writes standard SVG, with Inkscape layers and node types, so it can go back and forth with Inkscape. It writes what you see, posed in pose mode. Texts are `<text>` elements, or outlines if "Export text as paths" is on in [Preferences](panel-preferences.md).

## Bent gradients

No SVG gradient can follow a curve. So a gradient that a [mesh](tool-mesh.md) bends is written as thin flat bands inside a clip, around 80 KB a shape, which may show a little when zoomed far in. A gradient the mesh leaves at rest stays a real gradient.
