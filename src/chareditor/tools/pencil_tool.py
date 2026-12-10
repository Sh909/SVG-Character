"""Pencil tool: freehand drawing smoothed into Bézier curves.

Modelled on Inkscape's pencil (``src/ui/tools/pencil-tool.cpp``):

- dragging records the pointer positions (after the drag tolerance); on
  release they are fitted with cubics (Schneider, ``core/geometry/fitting``)
  within ``pencil_smoothing`` screen pixels, so the result does not depend on
  the zoom level;
- releasing near the start point closes the path;
- starting on an end node of an open subpath of a selected path continues that
  subpath (ending on its other end closes it); otherwise a new path is created.

The stroke in progress is an overlay; the document changes once, on release.
"""

from __future__ import annotations

from dataclasses import dataclass

from chareditor.core.commands.document_cmds import InsertNode, SetProperties
from chareditor.core.elements import Path
from chareditor.core.geometry.bezier import Segment
from chareditor.core.geometry.fitting import fit_curve
from chareditor.core.geometry.path import NodeType, PathData, Subpath, polyline
from chareditor.core.geometry.transform import Point
from chareditor.render import geometry
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    HANDLE_RADIUS_PX,
    HandleKind,
    KeyEvent,
    Overlay,
    OverlayBox,
    OverlayHandle,
    OverlayPath,
    PointerEvent,
    Tool,
    ToolContext,
)

# New samples closer than this (screen pixels) to the previous one are dropped.
SAMPLE_SPACING_PX = 1.0


@dataclass(frozen=True, slots=True)
class _Anchor:
    """End node of an open subpath of a selected path (document coordinates)."""

    path_id: str
    subpath: int
    at_start: bool
    pos: Point


class PencilTool(Tool):
    name = "pencil"
    label = "Pencil"
    shortcut = "F6"
    cursor = "cross"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._points: list[Point] = []
        self._drawing = False
        self._start_anchor: _Anchor | None = None

    # --- anchors -------------------------------------------------------------

    def anchors(self) -> list[_Anchor]:
        result: list[_Anchor] = []
        for node in self.session.selection.nodes():
            if not isinstance(node, Path) or node.is_effectively_locked():
                continue
            world = node.world_transform()
            for s, sp in enumerate(node.data.subpaths):
                if sp.closed or not sp.segments:
                    continue
                result.append(_Anchor(node.id, s, True, world.map(sp.start)))
                result.append(_Anchor(node.id, s, False, world.map(sp.end)))
        return result

    def _anchor_at(self, pos: Point, pixel_size: float) -> _Anchor | None:
        radius = HANDLE_RADIUS_PX * pixel_size
        hits = [a for a in self.anchors() if a.pos.distance_to(pos) <= radius]
        return min(hits, key=lambda a: a.pos.distance_to(pos)) if hits else None

    # --- events --------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        self._start_anchor = self._anchor_at(event.pos, event.pixel_size)
        start = self._start_anchor.pos if self._start_anchor else event.pos
        self._points = [start]
        self._drawing = False

    def move(self, event: PointerEvent) -> None:
        if not self._points:
            return
        if not self._drawing:
            if self._points[0].distance_to(event.pos) <= DRAG_TOLERANCE_PX * event.pixel_size:
                return
            self._drawing = True
        if self._points[-1].distance_to(event.pos) >= SAMPLE_SPACING_PX * event.pixel_size:
            self._points.append(event.pos)
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        if self._drawing:
            self._points.append(event.pos)
            self._finish(event)
        self._reset()

    def cancel(self) -> None:
        self._reset()

    def key_press(self, event: KeyEvent) -> bool:
        if event.key == "Escape":
            if self._points:
                self._reset()
            else:
                self.session.selection.clear()
            return True
        return False

    def wants_key(self, event: KeyEvent) -> bool:
        return event.key == "Escape" and bool(self._points)

    def _reset(self) -> None:
        self._points = []
        self._drawing = False
        self._start_anchor = None
        self.ctx.request_redraw()

    # --- building ------------------------------------------------------------

    def _finish(self, event: PointerEvent) -> None:
        points = self._points
        radius = HANDLE_RADIUS_PX * event.pixel_size
        tolerance = self.session.settings.shapes.pencil_smoothing * event.pixel_size
        start_anchor = self._start_anchor
        end_anchor = self._anchor_at(points[-1], event.pixel_size)
        if end_anchor is not None:
            points[-1] = end_anchor.pos
        closes_self = start_anchor is None and len(points) > 3
        closes_self = closes_self and points[0].distance_to(points[-1]) <= radius
        if closes_self:
            points[-1] = points[0]
        segments: list[Segment] = list(fit_curve(points, max(tolerance, 1e-6)))
        if not segments:
            return
        if start_anchor is not None:
            self._extend(start_anchor, end_anchor, segments)
            return
        types = (NodeType.CORNER, *([NodeType.SMOOTH] * (len(segments) - 1)))
        if not closes_self:
            types = (*types, NodeType.CORNER)
        sp = Subpath(points[0], tuple(segments), closes_self, types)
        layer = self.session.selection.current_layer()
        data = PathData((sp,)).transformed(layer.world_transform().inverted())
        path = Path(data=data, style=self.session.settings.drawn_path_style(closes_self))
        self.ctx.execute(InsertNode(layer.id, len(layer.children), path, "Draw freehand"))
        self.session.selection.set([path.id])

    def _extend(self, start: _Anchor, end: _Anchor | None, segments: list[Segment]) -> None:
        """Append the stroke to the subpath it started from."""
        node = self.session.document.get(start.path_id)
        assert isinstance(node, Path)
        to_local = node.world_transform().inverted()
        stroke = [seg.transformed(to_local) for seg in segments]
        sp = node.data.subpaths[start.subpath]
        if start.at_start:
            sp = sp.reversed()
        n_old = sp.node_count
        old_types = [sp.node_type(i) for i in range(n_old)]
        # The joint between old and new parts keeps a corner: tangents may differ.
        types = [*old_types[:-1], NodeType.CORNER] + [NodeType.SMOOTH] * (len(stroke) - 1)
        closes = end is not None and end.path_id == start.path_id
        closes = closes and end.subpath == start.subpath and end.at_start != start.at_start
        stroke[0] = _with_start(stroke[0], sp.end)
        if closes:
            stroke[-1] = _with_end(stroke[-1], sp.start)
        else:
            types.append(NodeType.CORNER)
        new_sp = Subpath(sp.start, (*sp.segments, *stroke), closes, tuple(types))
        subpaths = list(node.data.subpaths)
        subpaths[start.subpath] = new_sp
        self.ctx.execute(
            SetProperties(node.id, {"data": PathData(tuple(subpaths))}, "Continue path")
        )
        self.session.selection.set([node.id])

    # --- feedback -------------------------------------------------------------

    def overlays(self, pixel_size: float) -> list[Overlay]:
        result: list[Overlay] = []
        if self._drawing and len(self._points) > 1:
            result.append(OverlayPath(PathData((polyline(self._points),))))
        elif not self._points:
            box = geometry.nodes_bbox(self.session.selection.nodes())
            if box is not None:
                result.append(OverlayBox(box))
        for anchor in self.anchors():
            result.append(OverlayHandle(anchor.pos, HandleKind.NODE))
        return result


def _with_start(seg: Segment, p: Point) -> Segment:
    """``seg`` with its first point snapped exactly to ``p`` (removes rounding gaps)."""
    pts = list(seg.points())
    pts[0] = p
    return type(seg)(*pts)


def _with_end(seg: Segment, p: Point) -> Segment:
    pts = list(seg.points())
    pts[-1] = p
    return type(seg)(*pts)
