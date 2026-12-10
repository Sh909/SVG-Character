"""Document tree: Document → Layer → Group → elements.

The document is the single source of truth. Mutations that should be undoable
go through ``core.commands``; those commands use the ``Document`` mutation
helpers below so that every change emits a ``DocumentChange`` notification.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, ClassVar

from chareditor.core.animation import Animation
from chareditor.core.events import Signal
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.ids import new_id
from chareditor.core.mesh import AnyMesh
from chareditor.core.skeleton.skeleton import Skeleton
from chareditor.core.style import Color


@dataclass(kw_only=True, eq=False)
class Node:
    """Base of every object in the tree."""

    TYPE: ClassVar[str] = "node"

    id: str = ""
    name: str = ""
    transform: Transform = field(default_factory=Transform)
    visible: bool = True
    locked: bool = False
    parent: Container | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not self.id:
            self.id = new_id(self.TYPE)

    def ancestors(self) -> Iterator[Container]:
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def document(self) -> Document | None:
        root: Node = self
        while root.parent is not None:
            root = root.parent
        return root if isinstance(root, Document) else None

    def world_transform(self) -> Transform:
        """Transform from this node's local space to document space."""
        result = self.transform
        for anc in self.ancestors():
            result = anc.transform @ result
        return result

    def parent_world_transform(self) -> Transform:
        return self.parent.world_transform() if self.parent else Transform()

    def is_switched_on(self, active: str | None = None) -> bool:
        """False for a child of a switch group other than its active child
        (``active`` overrides the group's stored one, e.g. from an animation)."""
        parent = self.parent
        if not isinstance(parent, Group) or not parent.switch:
            return True
        return parent.active_child_id(active) == self.id

    def is_shown(self) -> bool:
        """Own visibility: the visible flag and the switch of its group."""
        return self.visible and self.is_switched_on()

    def is_effectively_visible(self) -> bool:
        return self.is_shown() and all(a.is_shown() for a in self.ancestors())

    def is_effectively_locked(self) -> bool:
        return self.locked or any(a.locked for a in self.ancestors())

    def walk(self) -> Iterator[Node]:
        """This node and all descendants, depth first in paint order."""
        yield self


@dataclass(kw_only=True, eq=False)
class Container(Node):
    TYPE: ClassVar[str] = "container"

    children: list[Node] = field(default_factory=list)

    def __post_init__(self) -> None:
        super().__post_init__()
        for child in self.children:
            child.parent = self

    def walk(self) -> Iterator[Node]:
        yield self
        for child in self.children:
            yield from child.walk()

    def insert(self, index: int, node: Node) -> None:
        if node.parent is not None:
            raise ValueError(f"Node {node.id} already has a parent")
        if index < 0:
            index = len(self.children) + 1 + index
        self.children.insert(index, node)
        node.parent = self
        self._invalidate()

    def append(self, node: Node) -> None:
        self.insert(len(self.children), node)

    def remove(self, node: Node) -> int:
        index = self.children.index(node)
        del self.children[index]
        node.parent = None
        self._invalidate()
        return index

    def index_of(self, node: Node) -> int:
        return self.children.index(node)

    def _invalidate(self) -> None:
        doc = self.document()
        if doc is not None:
            doc.invalidate_index()


@dataclass(kw_only=True, eq=False)
class Group(Container):
    TYPE: ClassVar[str] = "group"

    # Detached clip / mask nodes in local coordinates (see core/clipping.py).
    clip: Node | None = None
    mask: Node | None = None
    # Rotation center (joint) in local coordinates; None = bounding box center.
    pivot: Point | None = None
    # A switch group shows only one child (sprite swaps: mouths, hands): the
    # ``active`` child id, or the topmost child when it is missing.
    switch: bool = False
    active: str | None = None
    # Deforms everything inside it, as one.
    mesh: AnyMesh | None = None

    def active_child_id(self, active: str | None = None) -> str | None:
        """Shown child of a switch group (``active`` first, then the stored one)."""
        ids = [c.id for c in self.children]
        for candidate in (active, self.active):
            if candidate in ids:
                return candidate
        return ids[-1] if ids else None


@dataclass(kw_only=True, eq=False)
class Layer(Container):
    TYPE: ClassVar[str] = "layer"


@dataclass(frozen=True, slots=True)
class DocumentChange:
    """Notification payload. ``structural`` means nodes were added/removed/moved."""

    node_ids: frozenset[str]
    structural: bool = False


DOCUMENT_ID = "document"


@dataclass(kw_only=True, eq=False)
class Document(Container):
    TYPE: ClassVar[str] = "document"

    width: float = 512.0
    height: float = 512.0
    background: Color | None = None
    grid_spacing: float = 16.0
    # Independent skeletons (immutable values, replaced by skeleton commands).
    skeletons: list[Skeleton] = field(default_factory=list)
    # Frame animations (immutable values, replaced by animation commands).
    animations: list[Animation] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.id:
            self.id = DOCUMENT_ID
        super().__post_init__()
        self.changed: Signal[DocumentChange] = Signal()
        self._index: dict[str, Node] | None = None
        self._batch_depth = 0
        self._pending_ids: set[str] = set()
        self._pending_structural = False

    @staticmethod
    def new(width: float = 512.0, height: float = 512.0) -> Document:
        doc = Document(width=width, height=height)
        doc.append(Layer(name="Layer 1"))
        return doc

    # --- lookup -----------------------------------------------------------

    def invalidate_index(self) -> None:
        self._index = None

    def find(self, node_id: str) -> Node | None:
        if self._index is None:
            self._index = {n.id: n for n in self.walk()}
        return self._index.get(node_id)

    def get(self, node_id: str) -> Node:
        node = self.find(node_id)
        if node is None:
            raise KeyError(f"No node with id {node_id!r}")
        return node

    def layers(self) -> list[Layer]:
        return [c for c in self.children if isinstance(c, Layer)]

    # --- mutation helpers (used by commands) -------------------------------

    def insert_node(self, parent_id: str, index: int, node: Node) -> None:
        parent = self.get(parent_id)
        if not isinstance(parent, Container):
            raise TypeError(f"{parent_id} cannot have children")
        parent.insert(index, node)
        self.notify({n.id for n in node.walk()}, structural=True)

    def remove_node(self, node_id: str) -> tuple[str, int, Node]:
        """Detach a node; returns (parent_id, index, node) for undo."""
        node = self.get(node_id)
        if node.parent is None:
            raise ValueError("Cannot remove the document root")
        parent = node.parent
        ids = {n.id for n in node.walk()}
        index = parent.remove(node)
        self.notify(ids, structural=True)
        return parent.id, index, node

    def move_node(self, node_id: str, parent_id: str, index: int) -> tuple[str, int]:
        """Move a node to ``parent_id`` at ``index`` (index after removal).

        Returns the previous (parent_id, index).
        """
        node = self.get(node_id)
        old_parent = node.parent
        if old_parent is None:
            raise ValueError("Cannot move the document root")
        old_index = old_parent.remove(node)
        new_parent = self.get(parent_id)
        if not isinstance(new_parent, Container):
            raise TypeError(f"{parent_id} cannot have children")
        new_parent.insert(index, node)
        self.notify({n.id for n in node.walk()}, structural=True)
        return old_parent.id, old_index

    def set_properties(self, node_id: str, values: dict[str, Any]) -> dict[str, Any]:
        """Assign attributes; returns their previous values."""
        node = self.get(node_id)
        old: dict[str, Any] = {}
        for key, value in values.items():
            if key in ("id", "parent", "children") or not hasattr(node, key):
                raise AttributeError(f"{type(node).__name__} has no editable property {key!r}")
            old[key] = getattr(node, key)
            setattr(node, key, value)
        self.notify({n.id for n in node.walk()})
        return old

    # --- notifications ----------------------------------------------------

    @contextmanager
    def batch(self) -> Iterator[None]:
        """Coalesce notifications emitted inside the block into one."""
        self._batch_depth += 1
        try:
            yield
        finally:
            self._batch_depth -= 1
            if self._batch_depth == 0 and (self._pending_ids or self._pending_structural):
                change = DocumentChange(frozenset(self._pending_ids), self._pending_structural)
                self._pending_ids = set()
                self._pending_structural = False
                self.changed.emit(change)

    def notify(self, node_ids: set[str], structural: bool = False) -> None:
        if self._batch_depth:
            self._pending_ids |= node_ids
            self._pending_structural = self._pending_structural or structural
        else:
            self.changed.emit(DocumentChange(frozenset(node_ids), structural))
