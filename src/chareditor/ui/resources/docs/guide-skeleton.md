# Skeletons and Binding

A document can have several independent skeletons. In **edit mode** you draw the art and build them with the [Bone tool](tool-bone.md); in **pose mode** (`Ctrl+Tab`) you pose them with the [Pose tool](tool-pose.md). Posing never changes the art, and Skeleton ▸ Reset to Bind Pose brings everything back.

## Rigid binding

For parts that do not bend, such as a forearm.

With the Selector, select the objects or groups, Shift+click the bone, then press `Ctrl+P` (Skeleton ▸ Bind to Bone), or use the [Bones](panel-bones.md) panel. Unbind from Bone releases them.

Move the rotation center to the joint first: see the [Selector](tool-select.md).

## Smooth binding

For one continuous shape, such as a whole arm or a tail.

Select the shape and press `Ctrl+Alt+P` (Skeleton ▸ Bind Smooth to Skeleton). Every bone of the selected bone's skeleton, or of the only one, bends it. Weights are automatic, by distance to the bones at rest, so editing the art never spoils them, and no extra nodes are needed.

## Good to know

- Poses and keys are stored relative to the rest pose, so moving or aiming a bone in edit mode after animating carries over to every key.
- Ungrouping a group bound to a bone binds each of its children instead.
- SVG export writes what you see, posed in pose mode. The skeleton itself is saved in the `.chrproj` project.
- Projects saved by older versions are converted when opened, and look the same. Once saved again, they no longer open in those older versions.
