"""Contour Mesh tool (Shift+K): deform objects with points placed where the user wants them.

- Click an object to pick it, then click to place points. Near the outline a point snaps to
  it, so the points can follow the contour of the figure; inside the object it stays where
  clicked. Auto distributes a number of points along the contour, corners first.
- Drag a point; the shape passes exactly through it, and the stroke follows. Shift+click or
  dragging on an empty place selects several; the arrows nudge them, Ctrl+A selects all.
- Delete removes the selected points, and Reset puts every point back at rest.

Adding a point where the shape already passes changes nothing, in any frame of an animation.
Everything else is as in the Mesh tool: in pose mode with an animation a move keys the frame.
"""

from __future__ import annotations

import itertools

from chareditor.core.commands.mesh_cmds import (
    MeshError,
    add_mesh_point,
    contour_mesh,
    remove_mesh_points,
)
from chareditor.core.document import Group
from chareditor.core.elements import Element
from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import N_, tr
from chareditor.core.mesh import AnyMesh, PointMesh
from chareditor.render import geometry
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    KeyEvent,
    NodeShape,
    Overlay,
    OverlayLine,
    OverlayNode,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.mesh_tool import MeshTool

STATUS = N_(
    "Click an object, then click to place points: near the outline they snap to it. Drag them "
    "to deform; Delete removes the selected ones"
)
SNAP_PX = 10.0
_FLATNESS_PX = 0.5


class ContourMeshTool(MeshTool):
    name = "contour"
    label = "Contour Mesh"
    shortcut = "Shift+K"
    cursor = "cross"
    mesh_type = PointMesh
    status = STATUS

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._hover: Point | None = None

    # --- the contour as shown ---------------------------------------------------------

    def _shown_contours(self, node: Element | Group, pixel_size: float) -> list[list[Point]]:
        """Each outline under ``node`` as shown, as polylines on the page."""
        display = self._display()
        result = []
        elements = [node] if isinstance(node, Element) else list(node.walk())
        for element in elements:
            if not isinstance(element, Element) or not display.shown(element):
                continue
            outline = display.deformed.get(element.id) or element.shown_outline(display.meshes)
            world = display.world(element)
            scale = max(abs(world.determinant()) ** 0.5, 1e-6)
            tolerance = max(_FLATNESS_PX * pixel_size / scale, 1e-3)
            for subpath in outline.subpaths:
                line = [world.map(p) for p in subpath.flatten(tolerance)]
                if subpath.closed and line:
                    line.append(line[0])
                if len(line) > 1:
                    result.append(line)
        return result

    def _snap(self, node: Element | Group, pos: Point, pixel_size: float) -> Point | None:
        """The nearest place on the contour, if the pointer is near it."""
        best, distance = None, SNAP_PX * pixel_size
        for line in self._shown_contours(node, pixel_size):
            for a, b in itertools.pairwise(line):
                dx, dy = b.x - a.x, b.y - a.y
                length2 = dx * dx + dy * dy
                t = 0.0
                if length2 > 0.0:
                    t = max(0.0, min(1.0, ((pos.x - a.x) * dx + (pos.y - a.y) * dy) / length2))
                near = Point(a.x + dx * t, a.y + dy * t)
                d = near.distance_to(pos)
                if d <= distance:
                    best, distance = near, d
        return best

    def _rest_of(self, node: Element | Group, page: Point) -> Point | None:
        """Where a place on the page is at rest, in the mesh's space."""
        world = self._display().world(node)
        if abs(world.determinant()) < 1e-12:
            return None
        local = world.inverted().map(page)
        mesh = self.shown_mesh(node)
        if mesh is None:
            return local
        if abs(mesh.transform.determinant()) < 1e-12:
            return None
        return mesh.rest_of(mesh.transform.inverted().map(local))

    # --- clicks -----------------------------------------------------------------------

    def move(self, event: PointerEvent) -> None:
        if self._press is None:
            self._update_hover(event)
        super().move(event)

    def _update_hover(self, event: PointerEvent) -> None:
        node = self.target()
        hover = None
        placing = node is not None and self._can_place(node)
        if placing and self._point_at(node, event.pos, event.pixel_size) is None:
            hover = self._snap(node, event.pos, event.pixel_size)
        if hover != self._hover:
            self._hover = hover
            self.ctx.request_redraw()

    def _can_place(self, node: Element | Group) -> bool:
        return node.mesh is None or isinstance(node.mesh, PointMesh)

    def _click(self, press: PointerEvent) -> None:
        doc = self.session.document
        tolerance = DRAG_TOLERANCE_PX * press.pixel_size
        element = geometry.hit_test(doc, press.pos, tolerance, self._display())
        picked = geometry.selectable_ancestor(element) if element is not None else None
        node = self.target()
        if node is not None:
            spot = self._snap(node, press.pos, press.pixel_size)
            if spot is None and picked is node:
                spot = press.pos
            if spot is not None:
                self._place(node, spot)
                return
        self.selected = set()
        self._hover = None
        if picked is None:
            self.session.selection.clear()
            return
        self.session.selection.set([picked.id])
        self._warn_other_kind(picked)

    def _place(self, node: Element | Group, spot: Point) -> None:
        rest = self._rest_of(node, spot)
        if rest is None:
            return
        self._run(lambda: add_mesh_point(self.session.document, node.id, rest))
        mesh = node.mesh
        if isinstance(mesh, PointMesh) and mesh.rest and mesh.rest[-1] == rest:
            self.selected = {len(mesh.rest) - 1}

    # --- commands (tool controls) -----------------------------------------------------

    def auto(self, count: int) -> None:
        """Distribute ``count`` points along the contour of the object, in place of its points."""
        node = self.target()
        if node is None:
            self.ctx.set_status(tr("Click an object first"))
            return
        self.session.settings.shapes.contour_points = count
        self.selected = set()
        self._run(lambda: contour_mesh(self.session.document, node.id, count))

    def set_grid(self, rows: int, cols: int) -> None:
        """This mesh has no grid."""

    # --- keys -------------------------------------------------------------------------

    def _remove_selected(self, node: Element | Group, mesh: AnyMesh) -> None:
        indexes = set(self.selected)
        self.selected = set()
        try:
            self.ctx.execute(remove_mesh_points(self.session.document, node.id, indexes))
        except MeshError as exc:
            self.ctx.set_status(str(exc))
        self.ctx.request_redraw()

    def key_press(self, event: KeyEvent) -> bool:
        self._forget_gone_points()
        node = self.target()
        if event.key in ("Delete", "Backspace") and self.selected and node is not None:
            mesh = self.shown_mesh(node)
            if mesh is not None:
                self._remove_selected(node, mesh)
                return True
        return super().key_press(event)

    # --- feedback ---------------------------------------------------------------------

    def overlays(self, pixel_size: float) -> list[Overlay]:
        node = self.target()
        items: list[Overlay] = []
        if node is not None and self._can_place(node):
            for line in self._shown_contours(node, pixel_size * 2.0):
                items += [OverlayLine(a, b) for a, b in itertools.pairwise(line)]
        items += super().overlays(pixel_size)
        if self._hover is not None:
            items.append(OverlayNode(self._hover, NodeShape.CIRCLE, hot=True))
        return items

    def _mesh_lines(self, mesh: AnyMesh, points: list[Point]) -> list[Overlay]:
        return []  # the contour itself is drawn instead

    def deactivate(self) -> None:
        self._hover = None
        super().deactivate()
