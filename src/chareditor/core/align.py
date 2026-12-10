"""Align and distribute (Object ▸ Align and Distribute), without Qt.

Modelled on Inkscape's dialog (``src/ui/dialog/align-and-distribute.cpp``,
``src/actions/actions-object-align.cpp``): objects are aligned to an anchor box
(an object of the selection, the page, the drawing or the selection area) on
one axis. The anchor object itself does not move. Distribution keeps the first
and last objects and spaces the others evenly.

The functions work on bounding boxes and return one move per box, so the
caller decides how boxes are measured (the UI uses geometric boxes).
"""

from __future__ import annotations

from enum import StrEnum

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import transform_nodes
from chareditor.core.document import Document
from chareditor.core.geometry.transform import BBox, Point, Transform


class AlignTo(StrEnum):
    LAST = "last"
    FIRST = "first"
    BIGGEST = "biggest"
    SMALLEST = "smallest"
    PAGE = "page"
    DRAWING = "drawing"
    SELECTION = "selection"


class Edge(StrEnum):
    """Which edge of the objects goes where on the anchor."""

    START = "start"  # left / top edges together
    CENTER = "center"
    END = "end"  # right / bottom edges together
    BEFORE = "before"  # object's end edge on the anchor's start edge (place beside it)
    AFTER = "after"  # object's start edge on the anchor's end edge


class Spacing(StrEnum):
    START = "start"
    CENTER = "center"
    END = "end"
    GAPS = "gaps"  # equal space between neighbours


def _span(box: BBox, horizontal: bool) -> tuple[float, float]:
    return (box.x, box.right) if horizontal else (box.y, box.bottom)


def _union(boxes: list[BBox]) -> BBox:
    result = boxes[0]
    for box in boxes[1:]:
        result = result.united(box)
    return result


def anchor_index(boxes: list[BBox], target: AlignTo) -> int | None:
    """Index of the anchor object for object-relative targets (selection order)."""
    if not boxes:
        return None
    if target == AlignTo.LAST:
        return len(boxes) - 1
    if target == AlignTo.FIRST:
        return 0
    areas = [b.width * b.height for b in boxes]
    if target == AlignTo.BIGGEST:
        return areas.index(max(areas))
    if target == AlignTo.SMALLEST:
        return areas.index(min(areas))
    return None


def _offset(box: tuple[float, float], anchor: tuple[float, float], edge: Edge) -> float:
    lo, hi = box
    alo, ahi = anchor
    match edge:
        case Edge.START:
            return alo - lo
        case Edge.CENTER:
            return (alo + ahi) / 2 - (lo + hi) / 2
        case Edge.END:
            return ahi - hi
        case Edge.BEFORE:
            return alo - hi
        case Edge.AFTER:
            return ahi - lo


def align_moves(
    boxes: list[BBox],
    edge: Edge,
    horizontal: bool,
    target: AlignTo,
    page: BBox | None = None,
    drawing: BBox | None = None,
    as_group: bool = False,
) -> list[Point]:
    """One move per box that aligns it on the chosen axis."""
    if not boxes:
        return []
    anchor_i = anchor_index(boxes, target)
    if anchor_i is not None:
        anchor = boxes[anchor_i]
    elif target == AlignTo.PAGE and page is not None:
        anchor = page
    elif target == AlignTo.DRAWING and drawing is not None:
        anchor = drawing
    else:
        anchor = _union(boxes)

    def move(d: float) -> Point:
        return Point(d, 0.0) if horizontal else Point(0.0, d)

    if as_group:
        moving = [b for i, b in enumerate(boxes) if i != anchor_i]
        if not moving:
            return [Point(0.0, 0.0)] * len(boxes)
        d = _offset(_span(_union(moving), horizontal), _span(anchor, horizontal), edge)
        return [Point(0.0, 0.0) if i == anchor_i else move(d) for i in range(len(boxes))]
    return [
        Point(0.0, 0.0)
        if i == anchor_i
        else move(_offset(_span(b, horizontal), _span(anchor, horizontal), edge))
        for i, b in enumerate(boxes)
    ]


def distribute_moves(boxes: list[BBox], spacing: Spacing, horizontal: bool) -> list[Point]:
    """Moves that space the boxes evenly; the outermost ones stay in place."""
    moves = [Point(0.0, 0.0)] * len(boxes)
    if len(boxes) < 3:
        return moves
    spans = [_span(b, horizontal) for b in boxes]

    def ref(i: int) -> float:
        lo, hi = spans[i]
        return {Spacing.START: lo, Spacing.END: hi}.get(spacing, (lo + hi) / 2)

    def move(d: float) -> Point:
        return Point(d, 0.0) if horizontal else Point(0.0, d)

    order = sorted(range(len(boxes)), key=ref)
    if spacing == Spacing.GAPS:
        first, last = spans[order[0]][0], max(hi for _, hi in spans)
        total = sum(hi - lo for lo, hi in spans)
        gap = (last - first - total) / (len(boxes) - 1)
        pos = first
        for i in order:
            lo, hi = spans[i]
            moves[i] = move(pos - lo)
            pos += hi - lo + gap
        return moves
    start, end = ref(order[0]), ref(order[-1])
    step = (end - start) / (len(boxes) - 1)
    for k, i in enumerate(order):
        moves[i] = move(start + k * step - ref(i))
    return moves


def move_nodes(doc: Document, ids: list[str], moves: list[Point], label: str) -> CompoundCommand:
    """Translate each node by its move (document coordinates)."""
    cmds: list[Command] = []
    for node_id, d in zip(ids, moves, strict=True):
        if abs(d.x) > 1e-9 or abs(d.y) > 1e-9:
            cmds.append(transform_nodes(doc, [node_id], Transform.translate(d.x, d.y), label))
    return CompoundCommand(cmds, label)
