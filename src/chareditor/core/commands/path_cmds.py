"""Path-level document commands: booleans and the other Path menu commands.

Follows Inkscape's rules (``src/path/path-object-set.cpp``,
``src/path-chemistry.cpp``):

- union, intersection and exclusion merge all operands into one path that
  takes the id, name, style, transform and z position of the bottom object;
- difference subtracts the top object from every other operand (each keeps
  its own identity); operands that become empty are deleted;
- division and cut path also use the top object as the cutter on every other
  operand, and delete it; division keeps filled pieces (holes stay with their
  outline), cut path makes open pieces without fill;
- combine joins the paths into one that takes the topmost object's identity;
  break apart puts each subpath in its own path (the first keeps the id);
- stroke to path replaces the stroke by a filled outline; an object with fill
  and stroke becomes a group of two paths;
- simplify refits paths with a tolerance of 0.002 times the selection size.

Operands are the fill outlines of the selected elements (strokes are ignored).
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Any

from chareditor.core.clipping import attachments
from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import (
    InsertNode,
    RemoveNode,
    SetProperties,
    paint_order,
    top_level_ids,
)
from chareditor.core.document import Document, Group, Node
from chareditor.core.elements import Element, Path
from chareditor.core.geometry import path_ops
from chareditor.core.geometry.boolean import (
    BooleanBackend,
    BooleanOp,
    boolean,
    combine,
    stroke_outline,
)
from chareditor.core.geometry.path import PathData, polyline
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.i18n import tr
from chareditor.core.style import LineCap, LineJoin

_LABELS = {
    BooleanOp.UNION: "Union",
    BooleanOp.DIFFERENCE: "Difference",
    BooleanOp.INTERSECTION: "Intersection",
    BooleanOp.EXCLUSION: "Exclusion",
}


class PathOpError(ValueError):
    """The selection is unsuitable for a Path menu command (message for the user)."""


class BooleanError(PathOpError):
    pass


def world_outline(element: Element) -> PathData:
    return element.shown_outline().transformed(element.world_transform())


def _replacement(element: Element, world_data: PathData) -> Path:
    """Path with ``element``'s identity holding ``world_data`` in its local space."""
    local = world_data.transformed(element.world_transform().inverted())
    return Path(
        id=element.id,
        name=element.name,
        transform=element.transform,
        visible=element.visible,
        locked=element.locked,
        style=element.style,
        data=local,
        **attachments(element),
    )


def _replace(element: Element, world_data: PathData, label: str) -> list[Command]:
    assert element.parent is not None
    index = element.parent.index_of(element)
    return [
        RemoveNode(element.id, label),
        InsertNode(element.parent.id, index, _replacement(element, world_data), label),
    ]


def boolean_nodes(
    doc: Document, ids: list[str], op: BooleanOp, backend: BooleanBackend | None = None
) -> tuple[CompoundCommand, list[str]]:
    """Build the command for ``op`` on the selected elements.

    Returns the command and the ids to select afterwards. Raises
    ``BooleanError`` when the selection is unsuitable or the result is empty.
    """
    label = _LABELS[op]
    order = paint_order(doc)
    elements = [n for n in (doc.get(i) for i in top_level_ids(doc, ids)) if isinstance(n, Element)]
    elements.sort(key=lambda e: order[e.id])  # bottom first
    if len(elements) < 2:
        raise BooleanError(
            tr("{0} needs at least two objects (groups are not supported)").format(label)
        )
    outlines = [world_outline(e) for e in elements]

    cmds: list[Command] = []
    if op == BooleanOp.DIFFERENCE:
        top, top_outline = elements[-1], outlines[-1]
        survivors: list[str] = []
        # Remove the top object first; the others keep their indices.
        cmds.append(RemoveNode(top.id, label))
        for element, outline in zip(elements[:-1], outlines[:-1], strict=True):
            result = boolean(op, outline, top_outline, backend)
            if result.is_empty():
                cmds.append(RemoveNode(element.id, label))
            else:
                cmds += _replace(element, result, label)
                survivors.append(element.id)
        return CompoundCommand(cmds, label), survivors

    result = combine(op, outlines, backend)
    if result.is_empty():
        raise BooleanError(tr("{0}: the result is empty").format(label))
    bottom = elements[0]
    # The other operands are above the bottom one, so removing them first does
    # not shift its index.
    for element in reversed(elements[1:]):
        cmds.append(RemoveNode(element.id, label))
    cmds += _replace(bottom, result, label)
    return CompoundCommand(cmds, label), [bottom.id]


# --- shared helpers ------------------------------------------------------------------


def selected_elements[E: Element](doc: Document, ids: list[str], kind: type[E]) -> list[E]:
    """Elements of type ``kind`` in the selection, also inside selected groups,
    in paint order (bottom first)."""
    found: list[E] = []
    for node_id in top_level_ids(doc, ids):
        found += [n for n in doc.get(node_id).walk() if isinstance(n, kind)]
    return found


def _path_like(element: Element, data: PathData, keep_id: bool = True, **changes: Any) -> Path:
    """Path with ``element``'s name, transform, flags, style, clip, mask and
    pivot holding ``data`` (local coordinates); ``keep_id=False`` gives it a
    new id (and its own copy of the clip and mask)."""
    values: dict[str, Any] = {
        "id": element.id if keep_id else "",
        "name": element.name,
        "transform": element.transform,
        "visible": element.visible,
        "locked": element.locked,
        "style": element.style,
        **attachments(element, fresh_ids=not keep_id),
    }
    return Path(**(values | changes), data=data)


def _replace_with(element: Element, nodes: list[Node], label: str) -> list[Command]:
    """Commands that put ``nodes`` where ``element`` is (first one lowest)."""
    assert element.parent is not None
    index = element.parent.index_of(element)
    cmds: list[Command] = [RemoveNode(element.id, label)]
    for k, node in enumerate(nodes):
        cmds.append(InsertNode(element.parent.id, index + k, node, label))
    return cmds


def _top_and_others(doc: Document, ids: list[str], label: str) -> tuple[Element, list[Element]]:
    """The topmost selected object (the cutter) and the others, bottom first."""
    order = paint_order(doc)
    elements = [n for n in (doc.get(i) for i in top_level_ids(doc, ids)) if isinstance(n, Element)]
    elements.sort(key=lambda e: order[e.id])
    if len(elements) < 2:
        raise PathOpError(
            tr("{0} needs at least two objects (groups are not supported)").format(label)
        )
    return elements[-1], elements[:-1]


# --- combine / break apart / reverse ---------------------------------------------------


def combine_nodes(doc: Document, ids: list[str]) -> tuple[CompoundCommand, str]:
    """Join the selected objects (also inside groups) into one path that takes
    the topmost object's identity, style and place."""
    elements = selected_elements(doc, ids, Element)
    if len(elements) < 2:
        raise PathOpError(tr("Combine needs at least two objects"))
    top = elements[-1]
    to_top = top.world_transform().inverted()
    subpaths = list(top.shown_outline().subpaths)
    for element in elements[:-1]:
        subpaths += world_outline(element).transformed(to_top).subpaths
    combined = _path_like(top, PathData(tuple(subpaths)))
    # Replace the top object first: removing the others afterwards does not
    # move it out of place.
    cmds = _replace_with(top, [combined], "Combine")
    cmds += [RemoveNode(e.id, "Combine") for e in reversed(elements[:-1])]
    return CompoundCommand(cmds, "Combine"), top.id


def break_apart_nodes(doc: Document, ids: list[str]) -> tuple[CompoundCommand, list[str]]:
    """Put every subpath of the selected paths in its own path (the first one
    keeps the id)."""
    paths = [p for p in selected_elements(doc, ids, Path) if len(p.data.subpaths) > 1]
    if not paths:
        raise PathOpError(tr("Select a path with several subpaths to break apart"))
    cmds: list[Command] = []
    new_ids: list[str] = []
    for path in reversed(paths):  # top first keeps the lower indices valid
        pieces = path_ops.break_apart(path.data)
        nodes: list[Node] = [
            _path_like(path, piece, keep_id=k == 0) for k, piece in enumerate(pieces)
        ]
        cmds += _replace_with(path, nodes, "Break apart")
        new_ids += [n.id for n in nodes]
    return CompoundCommand(cmds, "Break apart"), new_ids


def reverse_paths(doc: Document, ids: list[str]) -> CompoundCommand:
    """Reverse the direction of the selected paths."""
    paths = selected_elements(doc, ids, Path)
    if not paths:
        raise PathOpError(tr("Select a path to reverse"))
    cmds: list[Command] = [
        SetProperties(p.id, {"data": p.data.reversed()}, "Reverse") for p in paths
    ]
    return CompoundCommand(cmds, "Reverse")


# --- simplify ------------------------------------------------------------------------

SIMPLIFY_THRESHOLD = 0.002  # fraction of the selection size (Inkscape's default)


def simplify_nodes(
    doc: Document, ids: list[str], threshold: float = SIMPLIFY_THRESHOLD
) -> CompoundCommand:
    """Refit the selected paths with fewer nodes; paths that would not get
    fewer nodes stay as they are."""
    paths = selected_elements(doc, ids, Path)
    boxes = [b for b in (world_outline(p).bbox() for p in paths) if b is not None]
    if not boxes:
        raise PathOpError(tr("Select a path to simplify"))
    box = boxes[0]
    for b in boxes[1:]:
        box = box.united(b)
    tolerance = math.hypot(box.width, box.height) * threshold
    cmds: list[Command] = []
    for path in paths:
        scale = math.sqrt(abs(path.world_transform().determinant())) or 1.0
        data = path_ops.simplify(path.data, tolerance / scale)
        if data.node_count() < path.data.node_count():
            cmds.append(SetProperties(path.id, {"data": data}, "Simplify"))
    return CompoundCommand(cmds, "Simplify")


# --- stroke to path ------------------------------------------------------------------


def stroke_to_path_nodes(doc: Document, ids: list[str]) -> tuple[CompoundCommand, list[str]]:
    """Replace strokes by filled outlines.

    Fill only → path; stroke only → path filled with the stroke paint; both →
    group (with the object's id) holding the fill path below the stroke path.
    """
    elements = selected_elements(doc, ids, Element)
    if not elements:
        raise PathOpError(tr("Select an object to convert its stroke"))
    label = "Stroke to path"
    cmds: list[Command] = []
    new_ids: list[str] = []
    for element in reversed(elements):  # top first keeps the lower indices valid
        style = element.style
        outline = element.outline()
        fill_style = replace(style, stroke=None)
        stroke_style = replace(style, fill=style.stroke, stroke=None)
        if style.stroke is None or style.stroke_width <= 0:
            nodes: list[Node] = [_path_like(element, outline, style=fill_style)]
        else:
            stroke = stroke_outline(
                outline,
                style.stroke_width,
                style.stroke_linecap,
                style.stroke_linejoin,
                style.stroke_miterlimit,
            )
            if style.fill is None:
                nodes = [_path_like(element, stroke, style=stroke_style)]
            else:
                parts: list[Node] = [
                    # The group keeps the clip, mask and pivot.
                    Path(name="fill", style=fill_style, data=outline),
                    Path(name="stroke", style=stroke_style, data=stroke),
                ]
                group = Group(
                    id=element.id,
                    name=element.name,
                    transform=element.transform,
                    visible=element.visible,
                    locked=element.locked,
                    children=parts,
                    **attachments(element),
                )
                nodes = [group]
        cmds += _replace_with(element, nodes, label)
        new_ids += [n.id for n in nodes]
    return CompoundCommand(cmds, label), new_ids


# --- division / cut path -------------------------------------------------------------


def _piece(element: Element, world_data: PathData, keep_id: bool, **changes: Any) -> Path:
    local = world_data.transformed(element.world_transform().inverted())
    return _path_like(element, local, keep_id, **changes)


def division_nodes(doc: Document, ids: list[str]) -> tuple[CompoundCommand, list[str]]:
    """Cut every other object into filled pieces along the top object, which
    is deleted. Each piece keeps its holes; the first one keeps the id."""
    top, others = _top_and_others(doc, ids, "Division")
    cutter = world_outline(top)
    cmds: list[Command] = [RemoveNode(top.id, "Division")]
    new_ids: list[str] = []
    for element in reversed(others):
        outline = world_outline(element)
        inside = boolean(BooleanOp.INTERSECTION, outline, cutter)
        outside = boolean(BooleanOp.DIFFERENCE, outline, cutter)
        pieces = [p for data in (outside, inside) for p in path_ops.split_islands(data)]
        if not pieces:
            cmds.append(RemoveNode(element.id, "Division"))
            continue
        nodes: list[Node] = [_piece(element, p, keep_id=k == 0) for k, p in enumerate(pieces)]
        cmds += _replace_with(element, nodes, "Division")
        new_ids += [n.id for n in nodes]
    return CompoundCommand(cmds, "Division"), new_ids


def cut_path_nodes(doc: Document, ids: list[str]) -> tuple[CompoundCommand, list[str]]:
    """Split the outlines of the other objects where the top object crosses them.

    The pieces are open paths without fill and the cutter is deleted. Objects
    the cutter does not cross stay as they are.
    """
    top, others = _top_and_others(doc, ids, "Cut path")
    cutter = world_outline(top)
    cmds: list[Command] = []
    new_ids: list[str] = []
    for element in reversed(others):
        subpaths = path_ops.cut_subpaths(world_outline(element), cutter)
        if subpaths is None:
            continue
        no_fill = replace(element.style, fill=None)
        nodes: list[Node] = [
            _piece(element, PathData((sp,)), keep_id=k == 0, style=no_fill)
            for k, sp in enumerate(subpaths)
        ]
        cmds += _replace_with(element, nodes, "Cut path")
        new_ids += [n.id for n in nodes]
    if not cmds:
        raise PathOpError(tr("Cut path: the top object does not cross the others"))
    cmds.insert(0, RemoveNode(top.id, "Cut path"))
    return CompoundCommand(cmds, "Cut path"), new_ids


# --- shape builder / paint bucket / eraser ---------------------------------------------


def painted_areas(element: Element) -> tuple[PathData, PathData]:
    """World-space fill area and stroke area of ``element`` (empty when unpainted)."""
    style = element.style
    outline = element.outline()
    world = element.world_transform()
    fill = outline.transformed(world) if style.fill is not None else PathData()
    stroke = PathData()
    if style.stroke is not None and style.stroke_width > 0:
        stroke = stroke_outline(
            outline,
            style.stroke_width,
            style.stroke_linecap,
            style.stroke_linejoin,
            style.stroke_miterlimit,
        ).transformed(world)
    return fill, stroke


def shape_builder_nodes(
    doc: Document, source_ids: list[str], results: list[tuple[PathData, str]]
) -> tuple[CompoundCommand, list[str]]:
    """Replace the Shape Builder sources by the resulting pieces.

    ``results`` are world-space shapes keyed by the source whose style they
    take; each one goes where its source was. Sources without results are
    deleted.
    """
    label = "Shape builder"
    order = paint_order(doc)
    sources = sorted((doc.get(i) for i in source_ids), key=lambda n: order[n.id])
    by_source: dict[str, list[PathData]] = {}
    for data, key in results:
        by_source.setdefault(key, []).append(data)
    cmds: list[Command] = []
    new_ids: list[str] = []
    for source in reversed(sources):  # top first keeps the lower indices valid
        assert isinstance(source, Element)
        pieces = by_source.get(source.id, [])
        if not pieces:
            cmds.append(RemoveNode(source.id, label))
            continue
        nodes: list[Node] = [_piece(source, p, keep_id=k == 0) for k, p in enumerate(pieces)]
        cmds += _replace_with(source, nodes, label)
        new_ids += [n.id for n in nodes]
    return CompoundCommand(cmds, label), new_ids


def bucket_region(doc: Document, point: Point, skip: frozenset[str] = frozenset()) -> PathData:
    """The area the Paint Bucket fills at ``point`` (world coordinates).

    Painted areas (fills and strokes of visible elements, ids in ``skip``
    excluded) bound the region. Raises ``PathOpError`` when the point is in
    empty space that is not enclosed before the page edge.
    """
    shapes: list[PathData] = []
    for node in doc.walk():
        if isinstance(node, Element) and node.id not in skip and node.is_effectively_visible():
            shapes += [a for a in painted_areas(node) if not a.is_empty()]
    page = BBox(0.0, 0.0, doc.width, doc.height)
    margin = max(doc.width, doc.height)
    outside = BBox(-margin, -margin, doc.width + 2 * margin, doc.height + 2 * margin)
    bounds = PathData((polyline(outside.corners(), closed=True),))
    region = path_ops.region_at(point, shapes, bounds)
    if region is None:
        raise PathOpError(tr("Area is not bounded, cannot fill"))
    box = region.bbox()
    if box is None or not page.contains_rect(box):
        # Empty space that reaches beyond the page is not a closed area.
        on_shape = any(path_ops.contains_point(s, point) for s in shapes)
        if not on_shape:
            raise PathOpError(tr("Area is not bounded, cannot fill"))
    return region


def grow_region(data: PathData, amount: float) -> PathData:
    """Grow (``amount`` > 0) or shrink the area by ``amount`` with round corners."""
    if abs(amount) < 1e-9 or data.is_empty():
        return data
    band = stroke_outline(data, 2 * abs(amount), LineCap.ROUND, LineJoin.ROUND)
    op = BooleanOp.UNION if amount > 0 else BooleanOp.DIFFERENCE
    return boolean(op, data, band)


def _erase_from(element: Element, eraser: PathData) -> list[PathData] | None:
    """World-space pieces left of ``element`` after cutting ``eraser`` out of it,
    or ``None`` when the eraser does not touch it."""
    world = world_outline(element)
    if element.style.fill is not None:
        if boolean(BooleanOp.INTERSECTION, world, eraser).is_empty():
            return None
        return path_ops.split_islands(boolean(BooleanOp.DIFFERENCE, world, eraser))
    # Unfilled outlines are cut where the eraser crosses them; the parts inside go.
    subpaths = path_ops.cut_subpaths(world, eraser)
    if subpaths is None:
        drawn = [sp for sp in world.subpaths if sp.segments]
        if drawn and all(path_ops.contains_point(eraser, sp.start) for sp in drawn):
            return []
        return None
    return [
        PathData((sp,))
        for sp in subpaths
        if not path_ops.contains_point(eraser, sp.segments[0].point_at(0.5))
    ]


def erase_nodes(
    doc: Document, ids: list[str], eraser: PathData, cut: bool = True
) -> tuple[CompoundCommand, list[str]] | None:
    """Eraser: cut ``eraser`` (a world-space area) out of the elements ``ids``,
    or with ``cut=False`` delete the ones it touches. ``None`` when nothing is
    touched. Returns the command and the ids of the remaining pieces."""
    label = "Erase"
    order = paint_order(doc)
    elements = sorted(
        (n for n in (doc.find(i) for i in ids) if isinstance(n, Element)),
        key=lambda e: order[e.id],
    )
    box = eraser.bbox()
    if box is None:
        return None
    cmds: list[Command] = []
    new_ids: list[str] = []
    for element in reversed(elements):  # top first keeps the lower indices valid
        world_box = world_outline(element).bbox()
        if world_box is None or not world_box.intersects(box):
            continue
        if not cut:
            if any(
                not a.is_empty() and not boolean(BooleanOp.INTERSECTION, a, eraser).is_empty()
                for a in painted_areas(element)
            ):
                cmds.append(RemoveNode(element.id, label))
            continue
        pieces = _erase_from(element, eraser)
        if pieces is None:
            continue
        if not pieces:
            cmds.append(RemoveNode(element.id, label))
            continue
        nodes: list[Node] = [_piece(element, p, keep_id=k == 0) for k, p in enumerate(pieces)]
        cmds += _replace_with(element, nodes, label)
        new_ids += [n.id for n in nodes]
    return (CompoundCommand(cmds, label), new_ids) if cmds else None
