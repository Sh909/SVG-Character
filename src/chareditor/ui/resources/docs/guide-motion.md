# Generating Motion

Animation ▸ Generate Motion… keys a motion on the selected objects or the selected bone, so no point has to be worked out by hand. Choose an animation in the [Timeline](panel-timeline.md) first. It is one undo step.

An object with no mesh gets one of 16 points on its contour. To control the points, make the [mesh](tool-mesh.md) first.

## The motions

| Motion | What it does | On a bone |
|---|---|---|
| Wave | Crests travel across the object, like a flag. | Not available |
| Float | Everything moves together. | Moves the bone |
| Pulse | It grows and shrinks from its center, like breathing. | Scales the bone |
| Sway | One side stays still and the other swings, curving like grass. | Rotates the bone |

## The options

- **Amount:** how far, in page units. On a bone a Sway is in degrees and a Pulse in percent.
- **Cycles:** how many times it repeats in the frames chosen.
- **Waves:** how many waves fit across the object.
- **Direction:** where it moves on the page; 0 is right and 90 is down. The still side is a quarter turn clockwise from it: moving down it is the left, moving right the bottom, moving left the top, and moving up the right.
- **One side stays still:** the wave grows from that side, like a flag on its pole.
- **First frame, Last frame:** the stretch to fill. Keys already there are replaced.
- **Key every:** how often to place a key. Fewer keys are easier to edit, and the frames between are interpolated.
- **Add to the keys already there:** layers it on top, so something can float and wave at once.

## Loops

Every motion comes back to where it started. Over a whole looping animation it turns on **Close** in the Timeline, so it loops with no jump, however far apart the keys are.
