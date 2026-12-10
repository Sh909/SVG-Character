"""Snapping: pull points being dragged onto nearby targets.

Targets (each can be switched off in ``SnapSettings``):

- grid lines and intersections (only while the grid is visible, as in Inkscape);
- path nodes of other objects;
- object edges (the nearest point on their outline);
- bounding box corners, edge midpoints and centers;
- the page border, corners and center;
- rotation centers (pivots), which joints and bones snap to.

A ``Snapper`` collects the targets once per drag, leaving out the objects (or
the individual nodes) being moved, so nothing snaps to itself. Tolerances are
in screen pixels. Point targets (nodes, corners...) win over line targets
(edges, grid lines) so that corners stay easy to hit.

Lives in ``tools/`` (not ``ui/canvas``) because tools use it and must stay
free of QtWidgets.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from chareditor.core.document import Node
from chareditor.core.elements import Element
from chareditor.core.geometry.bezier import Line, Segment
from chareditor.core.geometry.path_edit import NodeRef
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.session import Session, SnapSettings
from chareditor.render import geometry


class SnapKind(StrEnum):
    GRID = "grid"
    NODE = "node"
    EDGE = "edge"
    BBOX = "bounding box"
    PAGE = "page"
    PIVOT = "rotation center"
    BONE_TIP = "bone tip"


@dataclass(frozen=True, slots=True)
class SnapResult:
    point: Point
    kind: SnapKind
    distance: float


def _box_points(box: BBox) -> list[Point]:
    c = box.center
    return [
        *box.corners(),
        Point(c.x, box.top),
        Point(c.x, box.bottom),
        Point(box.left, c.y),
        Point(box.right, c.y),
        c,
    ]


class Snapper:
    def __init__(
        self,
        session: Session,
        exclude_ids: set[str] | None = None,
        exclude_nodes: dict[str, set[NodeRef]] | None = None,
    ) -> None:
        """``exclude_ids``: objects (with their subtrees) that are not targets.
        ``exclude_nodes``: nodes of a path (and their segments) that are not targets.
        """
        self.settings: SnapSettings = session.settings.snap
        self.grid_spacing = session.document.grid_spacing
        self._points: list[tuple[Point, SnapKind]] = []
        self._edges: list[tuple[Segment, BBox, SnapKind]] = []
        if self.settings.enabled:
            self._collect(session, exclude_ids or set(), exclude_nodes or {})

    # --- targets -----------------------------------------------------------------

    def _collect(
        self, session: Session, exclude_ids: set[str], exclude_nodes: dict[str, set[NodeRef]]
    ) -> None:
        s = self.settings
        doc = session.document
        excluded: set[str] = set()
        for node_id in exclude_ids:
            node = doc.find(node_id)
            if node is not None:
                excluded |= {n.id for n in node.walk()}
        for node in doc.walk():
            if not isinstance(node, Element) or node.id in excluded:
                continue
            if not node.is_effectively_visible():
                continue
            self._collect_element(node, exclude_nodes.get(node.id, set()))
        # Rotation centers (joints) are always point targets: bones snap to them.
        for node in doc.walk():
            pivot = getattr(node, "pivot", None)
            if pivot is not None and node.id not in excluded:
                self._points.append((node.world_transform().map(pivot), SnapKind.PIVOT))
        if s.page:
            page = BBox(0, 0, doc.width, doc.height)
            self._points += [(p, SnapKind.PAGE) for p in _box_points(page)]
            corners = page.corners()
            for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
                line = Line(a, b)
                self._edges.append((line, line.bbox(), SnapKind.PAGE))

    def _collect_element(self, element: Element, skip: set[NodeRef]) -> None:
        s = self.settings
        world = element.world_transform()
        outline = element.shown_outline().transformed(world)
        if s.bbox and not skip:
            box = geometry.node_bbox(element)
            if box is not None:
                self._points += [(p, SnapKind.BBOX) for p in _box_points(box)]
        for si, sp in enumerate(outline.subpaths):
            if s.nodes:
                self._points += [
                    (p, SnapKind.NODE) for i, p in enumerate(sp.nodes()) if (si, i) not in skip
                ]
            if s.edges:
                n = sp.node_count
                for k, seg in enumerate(sp.segments):
                    if (si, k) in skip or (si, (k + 1) % n) in skip:
                        continue
                    self._edges.append((seg, seg.bbox(), SnapKind.EDGE))

    # --- queries --------------------------------------------------------------------

    def snap_point(self, p: Point, pixel_size: float) -> SnapResult | None:
        """Best target within the tolerance of ``p``, or None.

        Point targets (nodes, box points, page points, grid intersections) win
        over line targets (edges, page border, grid lines), as in Inkscape;
        within each group the nearest one wins.
        """
        if not self.settings.enabled:
            return None
        tol = self.settings.tolerance_px * pixel_size
        best: dict[bool, SnapResult] = {}  # is_point -> best result

        def offer(point: Point, kind: SnapKind, is_point: bool) -> None:
            d = point.distance_to(p)
            if d > tol:
                return
            if d < 1e-9:
                point = p  # already on the target: avoid rounding noise
            current = best.get(is_point)
            if current is None or d < current.distance:
                best[is_point] = SnapResult(point, kind, d)

        for point, kind in self._points:
            if abs(point.x - p.x) <= tol and abs(point.y - p.y) <= tol:
                offer(point, kind, True)
        for seg, box, kind in self._edges:
            if (
                box.left - tol <= p.x <= box.right + tol
                and box.top - tol <= p.y <= box.bottom + tol
            ):
                offer(seg.point_at(seg.nearest_t(p)), kind, False)
        if self.settings.grid and self.settings.grid_visible and self.grid_spacing > 0:
            g = self.grid_spacing
            gx, gy = round(p.x / g) * g, round(p.y / g) * g
            offer(Point(gx, gy), SnapKind.GRID, True)
            offer(Point(gx, p.y), SnapKind.GRID, False)
            offer(Point(p.x, gy), SnapKind.GRID, False)
        return best.get(True) or best.get(False)

    def snap_delta(
        self, sources: list[Point], delta: Point, pixel_size: float
    ) -> tuple[Point, SnapResult | None]:
        """Adjust ``delta`` so the source point that lands closest to a target snaps."""
        best: SnapResult | None = None
        best_shift = Point(0.0, 0.0)
        for source in sources:
            moved = source + delta
            result = self.snap_point(moved, pixel_size)
            if result is not None and (best is None or result.distance < best.distance):
                best, best_shift = result, result.point - moved
        return delta + best_shift, best


def snap_sources(nodes: list[Node], max_nodes: int = 200) -> list[Point]:
    """Points of the dragged objects that may snap: bbox points and path nodes."""
    sources: list[Point] = []
    box = geometry.nodes_bbox(nodes)
    if box is not None:
        sources += _box_points(box)
    for node in nodes:
        for n in node.walk():
            if isinstance(n, Element):
                outline = n.shown_outline().transformed(n.world_transform())
                for sp in outline.subpaths:
                    sources += sp.nodes()
                    if len(sources) > max_nodes:
                        return sources[:max_nodes]
    return sources
