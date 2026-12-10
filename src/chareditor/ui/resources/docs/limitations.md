# Known Limitations

## Meshes

- Clips and masks do not bend.
- Stroke width stays constant.
- Apply refuses a bent gradient.
- Reverse, Simplify and Break Apart drop the mesh: apply it first.
- The Node tool edits nodes at rest.
- Mesh points cannot follow bones yet.

## Bones

- With Bind Smooth, bends past about 120° pinch the shape.
- Gradients, clips and masks do not bend with smooth bones, and stroke width stays constant.
- There are no manual weights, and no inverse kinematics yet.
- A group clip does not follow a bound child that moves away from the group.
- Rotating bones of non-uniformly scaled parents can skew them.

## Animation

- There is no onion skin, and no Bézier easing handles.
- Keys are edited one at a time.
- Gradients are not animated.
- A group's opacity multiplies each element, so overlapping pieces show through each other while fading.
- The Layers panel greys switch children by the stored child, not the animated one.
- Lip-sync sound is not played.

## Files

- SVG import skips flowed text, images, filters, patterns, markers and dashes, and says so.
- A GIF has no soft transparency.
- Unity export makes sliced sprites, but no AnimationClip yet.

## Editing

- There are no skew handles; use [Transform](panel-transform.md).
- Join only works on two end nodes of the same path.
- Stroke paint is edited as a flat colour in the panel.
- Paste offsets the copy instead of pasting at the cursor.
