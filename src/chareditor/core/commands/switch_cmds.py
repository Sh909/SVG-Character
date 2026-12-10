"""Switch groups (Synfig's Switch layer): a group that shows one child.

Making a group a switch keeps its topmost child shown. Choosing the shown
child keys it at the current frame when an animation is active in pose mode
(like the visibility keys), and otherwise changes the group's own active
child (what edit mode and the free pose show). ``import_lipsync`` keys a
switch group from a lip-sync file (``core/lipsync.py``).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import replace

from chareditor.core.animation import Animation, SwitchKey
from chareditor.core.commands.animation_cmds import locked, update_animation
from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.document import Document, Group
from chareditor.core.i18n import tr
from chareditor.core.lipsync import LipSync
from chareditor.core.rig import RigState


class SwitchError(ValueError):
    """The selection is unsuitable (message for the user)."""


def switch_of(doc: Document, node_id: str) -> Group | None:
    """The switch group ``node_id`` is, or the one it is a direct child of."""
    node = doc.find(node_id)
    if isinstance(node, Group) and node.switch:
        return node
    parent = node.parent if node is not None else None
    return parent if isinstance(parent, Group) and parent.switch else None


def set_switch(doc: Document, node_ids: Iterable[str], on: bool) -> Command:
    """Make the selected groups switch groups (or normal groups again)."""
    groups = [n for i in node_ids if isinstance(n := doc.find(i), Group)]
    if not groups:
        raise SwitchError(tr("Select one or more groups"))
    label = "Make switch" if on else "Remove switch"
    values = [{"switch": True, "active": g.active_child_id()} if on else {"switch": False}
              for g in groups]  # fmt: skip
    cmds: list[Command] = [
        SetProperties(g.id, v, label) for g, v in zip(groups, values, strict=True)
    ]
    return CompoundCommand(cmds, label)


def _choose(doc: Document, rig: RigState, choices: dict[str, str]) -> Command:
    """Show child ``choices[group_id]`` in each switch group."""
    animation = rig.animation(doc) if rig.pose_mode else None
    if animation is not None:

        def edit(a: Animation) -> Animation:
            for group_id, child_id in choices.items():
                a = locked(doc, a, "switch", group_id, rig.frame, rig.keyframe_locks)
                a = a.with_switch_key(group_id, SwitchKey(rig.frame, child_id))
            return a

        return update_animation(doc, animation.id, edit, "Key switch")
    cmds: list[Command] = [
        SetProperties(group_id, {"active": child_id}, "Switch child")
        for group_id, child_id in choices.items()
    ]
    return CompoundCommand(cmds, "Switch child")


def show_in_switch(doc: Document, rig: RigState, child_ids: Iterable[str]) -> Command:
    """Show each of ``child_ids`` in its switch group."""
    choices: dict[str, str] = {}
    for child_id in child_ids:
        node = doc.find(child_id)
        parent = node.parent if node is not None else None
        if isinstance(parent, Group) and parent.switch:
            choices[parent.id] = child_id
    if not choices:
        raise SwitchError(tr("Select a child of a switch group"))
    return _choose(doc, rig, choices)


def step_switch(
    doc: Document, rig: RigState, node_ids: Iterable[str], step: int
) -> tuple[Command, dict[str, str]]:
    """Show the next (``step`` 1) or previous (-1) child, in Layers panel
    order (top to bottom), of the switch groups the selection is or is in.
    Returns the command and the newly shown child of each group."""
    display = rig.display(doc)
    choices: dict[str, str] = {}
    for node_id in node_ids:
        group = switch_of(doc, node_id)
        if group is None or group.id in choices or not group.children:
            continue
        ids = [c.id for c in reversed(group.children)]  # topmost first, as listed
        current = group.active_child_id(display.switches.get(group.id))
        index = ids.index(current) if current in ids else 0
        choices[group.id] = ids[(index + step) % len(ids)]
    if not choices:
        raise SwitchError(tr("Select a switch group or one of its children"))
    return _choose(doc, rig, choices), choices


def import_lipsync(
    doc: Document,
    rig: RigState,
    group_id: str,
    lipsync: LipSync,
    mapping: Mapping[str, str | None],
    start_frame: int,
) -> tuple[Command, int]:
    """Key switch group ``group_id`` from lip-sync cues, starting at
    ``start_frame`` of the active animation (cue times converted to its fps).
    Phonemes mapped to None keep the previous mouth. Existing keys of the
    group in the imported range are replaced, a repeated mouth is not keyed
    again and the animation grows to fit. Returns the command and the number
    of keys."""
    animation = rig.animation(doc)
    if animation is None:
        raise SwitchError(tr("Choose or create an animation first"))
    group = doc.find(group_id)
    if not isinstance(group, Group) or not group.switch:
        raise SwitchError(tr("Select a switch group"))
    children = {c.id for c in group.children}
    frames: dict[int, str] = {}
    for cue in lipsync.cues:
        child = mapping.get(cue.phoneme)
        if child in children:
            frames[start_frame + round(cue.seconds * animation.fps)] = child
    if not frames:
        raise SwitchError(tr("No phoneme of the file is assigned to a child"))
    keys: list[SwitchKey] = []
    for frame, child in sorted(frames.items()):
        if not keys or keys[-1].child != child:
            keys.append(SwitchKey(frame, child))
    end = max(frames)

    def edit(a: Animation) -> Animation:
        for key in a.switch_tracks.get(group_id, ()):
            if start_frame <= key.frame <= end:
                a = a.without_switch_key(group_id, key.frame)
        for key in keys:
            a = a.with_switch_key(group_id, key)
        return replace(a, length=max(a.length, end + 1))

    return update_animation(doc, animation.id, edit, "Import lip-sync"), len(keys)
