# Sprite Swaps and Lip-sync

## Visibility keys

Select objects in [Layers and Objects](panel-layers.md), and press **Show** or **Hide** in the Timeline to switch them from the current frame on. Before an object's first visibility key, it shows as the art stores it.

## Switch groups

The easier way to swap sprites, such as mouth shapes, open and closed hands, or eyes.

1. Put the variants of the part in a group.
2. Use Object ▸ Switch Group, or right click it in the Layers panel. It then shows only one child; the others are greyed out in the panel.
3. Choose the child shown with right click ▸ Show in Switch in the Layers panel, or with Object ▸ Next Switch Child (`Alt+.`) and Previous Switch Child (`Alt+,`), on the group or one of its children.

In pose mode with an animation, each change is keyed at the current frame, in a "⇄" row of the Timeline; hover a key to see the child it shows. Otherwise, it changes the child the group shows by default. Bones, clips and export work as with any group.

## Lip-sync

Animation ▸ Import Lip-sync…:

1. Select the mouth switch group.
2. Open a Papagayo `.pgo` file or a Rhubarb Lip Sync file (`.tsv`, `.xml`, `.json`). Rhubarb makes one automatically from a `.wav`.
3. A table shows each phoneme with the mouth it shows, filled in by name, not case sensitive; `rest`, `X` and `closed` count as the same shape. Change any of them, or choose "keep previous mouth".

The keys start at the chosen frame, the current one by default, and replace the group's keys in that stretch. The animation grows if needed. The sound is not played.
