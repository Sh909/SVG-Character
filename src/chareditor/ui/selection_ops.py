"""Transform operations on the current selection, shared by panels, bars and menus."""

from __future__ import annotations

from collections.abc import Callable

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import SetProperties, transform_nodes
from chareditor.core.document import Node
from chareditor.core.geometry.transform import BBox, Transform
from chareditor.core.session import Session
from chareditor.render import geometry


def selection_bbox(session: Session) -> BBox | None:
    return geometry.nodes_bbox(session.selection.nodes())


def _apply(session: Session, t: Transform, label: str, merge_key: str | None = None) -> None:
    ids = session.selection.ids
    if ids:
        session.execute(transform_nodes(session.document, ids, t, label, merge_key=merge_key))


def set_selection_bbox(
    session: Session,
    x: float | None = None,
    y: float | None = None,
    w: float | None = None,
    h: float | None = None,
    merge_key: str | None = None,
) -> None:
    """Move/scale the selection so its bounding box gets the given values."""
    box = selection_bbox(session)
    if box is None:
        return
    sx = (w / box.width) if w is not None and box.width > 1e-9 else 1.0
    sy = (h / box.height) if h is not None and box.height > 1e-9 else 1.0
    tx = (x - box.x) if x is not None else 0.0
    ty = (y - box.y) if y is not None else 0.0
    t = Transform.translate(tx, ty) @ Transform.scale(sx, sy, box.x, box.y)
    _apply(session, t, "Transform", merge_key)


def rotate_selection(session: Session, degrees: float, label: str = "Rotate") -> None:
    """Rotate around the selection's bounding box center (positive = clockwise on screen)."""
    box = selection_bbox(session)
    if box is not None:
        c = box.center
        _apply(session, Transform.rotate(degrees, c.x, c.y), label)


def _top_level_nodes(session: Session) -> list[Node]:
    selected = set(session.selection.ids)
    return [
        n for n in session.selection.nodes() if not any(a.id in selected for a in n.ancestors())
    ]


def _per_object(
    session: Session, label: str, make: Callable[[BBox], Transform | None], separately: bool
) -> None:
    """Apply ``make(box)`` to the whole selection, or to each object with its own box."""
    doc = session.document
    if not separately:
        box = selection_bbox(session)
        t = make(box) if box is not None else None
        if t is not None:
            _apply(session, t, label)
        return
    cmds: list[Command] = []
    for node in _top_level_nodes(session):
        box = geometry.node_bbox(node)
        t = make(box) if box is not None else None
        if t is not None:
            cmds.append(transform_nodes(doc, [node.id], t, label))
    if cmds:
        session.execute(CompoundCommand(cmds, label))


def move_selection(
    session: Session, x: float, y: float, relative: bool = True, separately: bool = False
) -> None:
    """Transform dialog ▸ Move. Relative moves applied separately shift each object
    one step further than the previous one (sorted along the move), as in Inkscape;
    absolute moves put the selection's top-left corner at (x, y)."""
    if not relative:
        box = selection_bbox(session)
        if box is not None:
            _apply(session, Transform.translate(x - box.x, y - box.y), "Move")
        return
    if not separately:
        _apply(session, Transform.translate(x, y), "Move")
        return
    doc = session.document
    steps: dict[str, list[float]] = {}
    nodes = [(n, b) for n in _top_level_nodes(session) if (b := geometry.node_bbox(n))]
    for axis, amount in ((0, x), (1, y)):
        if abs(amount) < 1e-9:
            continue
        key: Callable[[tuple[Node, BBox]], float] = (
            (lambda nb: nb[1].x) if axis == 0 else (lambda nb: nb[1].y)
        )
        ordered = sorted(nodes, key=key, reverse=amount < 0)
        for k, (node, _box) in enumerate(ordered):
            steps.setdefault(node.id, [0.0, 0.0])[axis] = amount * (k + 1)
    cmds: list[Command] = [
        transform_nodes(doc, [node_id], Transform.translate(dx, dy), "Move")
        for node_id, (dx, dy) in steps.items()
    ]
    if cmds:
        session.execute(CompoundCommand(cmds, "Move"))


def scale_selection(session: Session, sx: float, sy: float, separately: bool = False) -> None:
    """Transform dialog ▸ Scale: factors (1 = 100 %) around the bounding box center."""

    def make(box: BBox) -> Transform:
        c = box.center
        return Transform.scale(sx, sy, c.x, c.y)

    _per_object(session, "Scale", make, separately)


def rotate_selection_by(session: Session, degrees: float, separately: bool = False) -> None:
    """Transform dialog ▸ Rotate (positive = clockwise on screen)."""

    def make(box: BBox) -> Transform:
        c = box.center
        return Transform.rotate(degrees, c.x, c.y)

    _per_object(session, "Rotate", make, separately)


def skew_selection(
    session: Session, x_degrees: float, y_degrees: float, separately: bool = False
) -> None:
    """Transform dialog ▸ Skew: angles around the bounding box center."""
    if abs(abs(x_degrees) - 90) < 1e-6 or abs(abs(y_degrees) - 90) < 1e-6:
        return
    shear = Transform.skew_x(x_degrees) @ Transform.skew_y(y_degrees)
    if abs(shear.determinant()) < 1e-9:
        return

    def make(box: BBox) -> Transform:
        c = box.center
        return Transform.translate(c.x, c.y) @ shear @ Transform.translate(-c.x, -c.y)

    _per_object(session, "Skew", make, separately)


def apply_matrix(session: Session, matrix: Transform, replace: bool = False) -> None:
    """Transform dialog ▸ Matrix: post-multiply in document coordinates, or replace
    each object's own transform."""
    if abs(matrix.determinant()) < 1e-12:
        return
    if not replace:
        _apply(session, matrix, "Transform matrix")
        return
    cmds: list[Command] = [
        SetProperties(n.id, {"transform": matrix}, "Transform matrix")
        for n in _top_level_nodes(session)
    ]
    if cmds:
        session.execute(CompoundCommand(cmds, "Transform matrix"))


def flip_selection(session: Session, horizontal: bool) -> None:
    box = selection_bbox(session)
    if box is None:
        return
    c = box.center
    sx, sy = (-1.0, 1.0) if horizontal else (1.0, -1.0)
    label = "Flip horizontal" if horizontal else "Flip vertical"
    _apply(session, Transform.scale(sx, sy, c.x, c.y), label)
