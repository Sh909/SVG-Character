# Paths and Booleans

Everything in the Path menu works on the selected objects.

## Converting

- **Object to Path:** turns shapes into paths, and texts into the outlines of their letters.
- **Stroke to Path:** turns a stroke into a filled shape. An object with both fill and stroke becomes a group of two paths.

## Booleans

**Union, Difference, Intersection** and **Exclusion** keep the bottom object's style.

- **Division** cuts the objects below into filled pieces along the top one.
- **Cut Path** splits their outlines into open pieces without fill.

Both delete the top object.

## Others

- **Combine** joins objects into one path, with the top object's style.
- **Break Apart** puts every subpath in its own path.
- **Simplify** removes nodes and keeps sharp corners. Its tolerance is in [Preferences](panel-preferences.md).
- **Reverse** flips the direction of the path.

To shape nodes by hand, see the [Node tool](tool-node.md), and to build shapes from their pieces, the [Shape Builder](tool-shape-builder.md).
