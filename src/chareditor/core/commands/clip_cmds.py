"""Object ▸ Clip / Mask commands (Inkscape's ``ObjectSet::setMask``).

Set: the topmost selected object becomes the clip (or mask) of every other
selected object, each one getting its own copy in its local coordinates (the
Inkscape default); the original is deleted. Release: the clip or mask goes
back into the drawing just above its owner, where it was, and is selected
with it.
"""

from __future__ import annotations

from typing import Literal

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import (
    InsertNode,
    RemoveNode,
    SetProperties,
    top_level_ids,
)
from chareditor.core.document import Document, Group
from chareditor.core.elements import Element
from chareditor.core.i18n import tr
from chareditor.core.project import serializer

type ClipKind = Literal["clip", "mask"]
_NAMES = {"clip": "Clip", "mask": "Mask"}


class ClipError(ValueError):
    """The selection is unsuitable (message for the user)."""


def set_clip_nodes(
    doc: Document, ids: list[str], kind: ClipKind = "clip"
) -> tuple[CompoundCommand, list[str]]:
    label = f"Set {_NAMES[kind].lower()}"
    nodes = [doc.get(i) for i in top_level_ids(doc, ids)]
    nodes = [n for n in nodes if isinstance(n, Element | Group)]
    if len(nodes) < 2:
        raise ClipError(
            tr("{0}: select the objects and, on top, the {1} object").format(label, kind)
        )
    top, targets = nodes[-1], nodes[:-1]
    top_world = top.world_transform()
    cmds: list[Command] = []
    for target in targets:
        holder = serializer.clone_with_new_ids(top)
        holder.transform = target.world_transform().inverted() @ top_world
        holder.visible = True
        holder.locked = False
        cmds.append(SetProperties(target.id, {kind: holder}, label))
    cmds.append(RemoveNode(top.id, label))
    return CompoundCommand(cmds, label), [t.id for t in targets]


def release_clip_nodes(
    doc: Document, ids: list[str], kind: ClipKind = "clip"
) -> tuple[CompoundCommand, list[str]]:
    label = f"Release {_NAMES[kind].lower()}"
    owners = [
        n
        for n in (doc.get(i) for i in top_level_ids(doc, ids))
        if isinstance(n, Element | Group) and getattr(n, kind) is not None
    ]
    if not owners:
        raise ClipError(tr("{0}: no selected object has a {1}").format(label, kind))
    cmds: list[Command] = []
    selected: list[str] = []
    for owner in reversed(owners):  # top first keeps the lower indices valid
        holder = getattr(owner, kind)
        assert owner.parent is not None
        index = owner.parent.index_of(owner)
        # A fresh copy (same ids) in parent coordinates; the stored one stays for undo.
        released = serializer.node_from_dict(serializer.node_to_dict(holder))
        released.transform = owner.transform @ holder.transform
        cmds.append(SetProperties(owner.id, {kind: None}, label))
        cmds.append(InsertNode(owner.parent.id, index + 1, released, label))
        selected += [owner.id, released.id]
    return CompoundCommand(cmds, label), selected
