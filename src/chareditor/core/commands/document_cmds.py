"""Generic document commands: create, delete, move in the tree, set properties.

Higher-level helpers (transform, delete selection, z-order) build these
primitives into ``CompoundCommand`` instances.
"""

from __future__ import annotations

from typing import Any

from chareditor.core.clipping import attachments, transform_properties
from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.document import Container, Document, Node
from chareditor.core.elements import Element, Path
from chareditor.core.geometry.transform import BBox, Transform


class InsertNode(Command):
    def __init__(
        self,
        parent_id: str,
        index: int,
        node: Node,
        label: str = "Create",
        merge_key: str | None = None,
    ) -> None:
        self.parent_id = parent_id
        self.index = index
        self.node = node
        self.label = label
        self.merge_key = merge_key

    def do(self, doc: Document) -> None:
        doc.insert_node(self.parent_id, self.index, self.node)

    def undo(self, doc: Document) -> None:
        doc.remove_node(self.node.id)


class RemoveNode(Command):
    def __init__(self, node_id: str, label: str = "Delete") -> None:
        self.node_id = node_id
        self.label = label
        self._parent_id = ""
        self._index = 0
        self._node: Node | None = None

    def do(self, doc: Document) -> None:
        self._parent_id, self._index, self._node = doc.remove_node(self.node_id)

    def undo(self, doc: Document) -> None:
        assert self._node is not None
        doc.insert_node(self._parent_id, self._index, self._node)


class MoveNode(Command):
    """Reparent and/or reorder a node (``index`` is the position after removal)."""

    def __init__(self, node_id: str, parent_id: str, index: int, label: str = "Reorder") -> None:
        self.node_id = node_id
        self.parent_id = parent_id
        self.index = index
        self.label = label
        self._old: tuple[str, int] = ("", 0)

    def do(self, doc: Document) -> None:
        self._old = doc.move_node(self.node_id, self.parent_id, self.index)

    def undo(self, doc: Document) -> None:
        doc.move_node(self.node_id, *self._old)


class SetProperties(Command):
    def __init__(
        self,
        node_id: str,
        values: dict[str, Any],
        label: str = "Change properties",
        merge_key: str | None = None,
    ) -> None:
        self.node_id = node_id
        self.new = dict(values)
        self.old: dict[str, Any] = {}
        self.label = label
        self.merge_key = merge_key

    def do(self, doc: Document) -> None:
        self.old = doc.set_properties(self.node_id, self.new)

    def redo(self, doc: Document) -> None:
        doc.set_properties(self.node_id, self.new)

    def undo(self, doc: Document) -> None:
        doc.set_properties(self.node_id, self.old)

    def can_merge(self, other: Command) -> bool:
        return isinstance(other, SetProperties) and other.node_id == self.node_id

    def merge(self, other: Command) -> None:
        assert isinstance(other, SetProperties)
        for key, value in other.old.items():
            self.old.setdefault(key, value)
        self.new.update(other.new)


# --- helpers ---------------------------------------------------------------


def paint_order(doc: Document) -> dict[str, int]:
    return {n.id: i for i, n in enumerate(doc.walk())}


def top_level_ids(doc: Document, ids: list[str]) -> list[str]:
    """Drop ids whose ancestor is also in ``ids`` and sort them in paint order."""
    wanted = set(ids)
    result = []
    for node_id in ids:
        node = doc.find(node_id)
        if node is None or any(a.id in wanted for a in node.ancestors()):
            continue
        result.append(node_id)
    order = paint_order(doc)
    return sorted(dict.fromkeys(result), key=order.__getitem__)


def transform_nodes(
    doc: Document,
    ids: list[str],
    transform: Transform,
    label: str = "Transform",
    merge_key: str | None = None,
) -> CompoundCommand:
    """Apply ``transform`` (expressed in document space) to each node."""
    cmds: list[Command] = []
    for node_id in top_level_ids(doc, ids):
        node = doc.get(node_id)
        parent_world = node.parent_world_transform()
        local = parent_world.inverted() @ transform @ parent_world
        props = transform_properties(node, local)
        cmds.append(SetProperties(node_id, props, label, merge_key))
    return CompoundCommand(cmds, label, merge_key)


def delete_nodes(doc: Document, ids: list[str]) -> CompoundCommand:
    # Remove back to front so undo (front to back) restores the original indices.
    ordered = top_level_ids(doc, ids)
    return CompoundCommand([RemoveNode(i) for i in reversed(ordered)], "Delete")


def fit_page_to_box(doc: Document, box: BBox, margin: float = 0.0) -> CompoundCommand:
    """Resize the page to ``box`` plus ``margin`` (Inkscape's "Resize page to
    drawing or selection"). The page origin stays at (0, 0), so the layers move
    to keep the drawing inside the new page."""
    width = max(box.width + 2 * margin, 1e-3)
    height = max(box.height + 2 * margin, 1e-3)
    shift = Transform.translate(margin - box.x, margin - box.y)
    label = "Resize page"
    cmds: list[Command] = [SetProperties(doc.id, {"width": width, "height": height}, label)]
    for child in doc.children:
        cmds.append(SetProperties(child.id, {"transform": shift @ child.transform}, label))
    return CompoundCommand(cmds, label)


def objects_to_paths(doc: Document, ids: list[str]) -> CompoundCommand:
    """Replace shapes (also inside selected groups) with equivalent ``Path`` elements.

    The new path keeps the id, name, transform, flags, style, clip, mask and
    pivot of the shape.
    """
    cmds: list[Command] = []
    for node_id in top_level_ids(doc, ids):
        for node in list(doc.get(node_id).walk()):
            if not isinstance(node, Element) or isinstance(node, Path) or node.parent is None:
                continue
            path = Path(
                id=node.id,
                name=node.name,
                transform=node.transform,
                visible=node.visible,
                locked=node.locked,
                style=node.style,
                data=node.outline(),
                mesh=node.mesh,
                **attachments(node),
            )
            index = node.parent.index_of(node)
            cmds.append(RemoveNode(node.id, "Object to path"))
            cmds.append(InsertNode(node.parent.id, index, path, "Object to path"))
    return CompoundCommand(cmds, "Object to path")


def insert_nodes(
    parent: Container, index: int, nodes: list[Node], label: str = "Paste"
) -> CompoundCommand:
    return CompoundCommand(
        [InsertNode(parent.id, index + k, n, label) for k, n in enumerate(nodes)], label
    )


def _siblings_groups(doc: Document, ids: list[str]) -> dict[str, list[Node]]:
    groups: dict[str, list[Node]] = {}
    for node_id in top_level_ids(doc, ids):
        node = doc.get(node_id)
        if node.parent is not None:
            groups.setdefault(node.parent.id, []).append(node)
    return groups


def raise_nodes(doc: Document, ids: list[str]) -> CompoundCommand:
    """Move each node one step towards the front (stops at siblings already moved)."""
    cmds: list[Command] = []
    for parent_id, nodes in _siblings_groups(doc, ids).items():
        parent = doc.get(parent_id)
        assert isinstance(parent, Container)
        order = [c.id for c in parent.children]
        selected = {n.id for n in nodes}
        for i in range(len(order) - 2, -1, -1):
            if order[i] in selected and order[i + 1] not in selected:
                order[i], order[i + 1] = order[i + 1], order[i]
        cmds += _reorder_commands(parent, order, "Raise")
    return CompoundCommand(cmds, "Raise")


def lower_nodes(doc: Document, ids: list[str]) -> CompoundCommand:
    cmds: list[Command] = []
    for parent_id, nodes in _siblings_groups(doc, ids).items():
        parent = doc.get(parent_id)
        assert isinstance(parent, Container)
        order = [c.id for c in parent.children]
        selected = {n.id for n in nodes}
        for i in range(1, len(order)):
            if order[i] in selected and order[i - 1] not in selected:
                order[i], order[i - 1] = order[i - 1], order[i]
        cmds += _reorder_commands(parent, order, "Lower")
    return CompoundCommand(cmds, "Lower")


def nodes_to_front(doc: Document, ids: list[str]) -> CompoundCommand:
    cmds: list[Command] = []
    for parent_id, nodes in _siblings_groups(doc, ids).items():
        parent = doc.get(parent_id)
        assert isinstance(parent, Container)
        selected = [n.id for n in nodes]
        order = [c.id for c in parent.children if c.id not in selected] + selected
        cmds += _reorder_commands(parent, order, "Raise to top")
    return CompoundCommand(cmds, "Raise to top")


def nodes_to_back(doc: Document, ids: list[str]) -> CompoundCommand:
    cmds: list[Command] = []
    for parent_id, nodes in _siblings_groups(doc, ids).items():
        parent = doc.get(parent_id)
        assert isinstance(parent, Container)
        selected = [n.id for n in nodes]
        order = selected + [c.id for c in parent.children if c.id not in selected]
        cmds += _reorder_commands(parent, order, "Lower to bottom")
    return CompoundCommand(cmds, "Lower to bottom")


def _reorder_commands(parent: Container, target: list[str], label: str) -> list[Command]:
    """MoveNode commands that turn the current child order into ``target``."""
    current = [c.id for c in parent.children]
    cmds: list[Command] = []
    for index, node_id in enumerate(target):
        if current[index] != node_id:
            current.remove(node_id)
            current.insert(index, node_id)
            cmds.append(MoveNode(node_id, parent.id, index, label))
    return cmds
