"""Mesh tool (Shift+M): deform objects with a grid of points.

- Click an object to give it a mesh, or to edit the one it has.
- Drag a point; Shift+click adds points to the selection, and dragging on an empty place
  selects those in the rectangle. Ctrl+A selects them all.
- The arrow keys nudge the selected points, Delete puts them back at rest, Esc deselects.
- In pose mode with an animation a move keys the mesh at the current frame, as bones do;
  otherwise it is a lasting deformation of the art.

The art itself never changes: the deformation is applied when it is shown, until Apply folds
it into a path. Every drag is one undo step.
"""

from __future__ import annotations

from collections.abc import Callable

from chareditor.core.commands.base import Command
from chareditor.core.commands.mesh_cmds import (
    MeshError,
    apply_mesh,
    create_mesh,
    key_mesh,
    remove_mesh,
    resize_mesh,
    set_mesh_offsets,
    to_grid,
)
from chareditor.core.document import Group, Node
from chareditor.core.elements import Element
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.i18n import N_, tr
from chareditor.core.mesh import AnyMesh, Mesh
from chareditor.core.rig import Display
from chareditor.render import geometry
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    HANDLE_RADIUS_PX,
    KeyEvent,
    NodeShape,
    Overlay,
    OverlayLine,
    OverlayNode,
    OverlayRubberBand,
    PointerEvent,
    Tool,
    ToolContext,
)

STATUS = N_(
    "Click an object to give it a mesh; drag its points, Shift+click or drag around to select "
    "several; arrows nudge them, Delete puts them back"
)
MERGE_KEY = "mesh-tool"
_ARROWS = {"Left": (-1.0, 0.0), "Right": (1.0, 0.0), "Up": (0.0, -1.0), "Down": (0.0, 1.0)}


class MeshTool(Tool):
    name = "mesh"
    label = "Mesh Deform"
    shortcut = "Shift+M"
    cursor = "cross"
    mesh_type: type[AnyMesh] = Mesh  # the kind of mesh this tool edits
    status = STATUS

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self.selected: set[int] = set()
        self._press: PointerEvent | None = None
        self._dragging = False
        self._on_point = False
        self._base: tuple[Point, ...] = ()  # offsets when the drag started
        self._rubber: BBox | None = None

    def activate(self) -> None:
        self.ctx.set_status(self.status)

    def deactivate(self) -> None:
        self.selected = set()
        self.cancel()

    # --- model ------------------------------------------------------------------

    def target(self) -> Element | Group | None:
        """The object being edited: the first selected one."""
        for node in self.session.selection.nodes():
            if isinstance(node, Element | Group):
                return node
        return None

    def _display(self) -> Display:
        return self.session.rig.display(self.session.document)

    def shown_mesh(self, node: Element | Group) -> AnyMesh | None:
        """The node's mesh as shown now (with the animation's offsets in pose mode), if it is
        of the kind this tool edits."""
        mesh = self._display().meshes.get(node.id, node.mesh)
        return mesh if isinstance(mesh, self.mesh_type) else None

    def _warn_other_kind(self, node: Node) -> None:
        mesh = getattr(node, "mesh", None)
        if mesh is not None and not isinstance(mesh, self.mesh_type):
            self.ctx.set_status(tr("It has a mesh of the other kind: use its tool, or Remove it"))

    def _to_page(self, node: Node, mesh: AnyMesh) -> Transform:
        return self._display().world(node) @ mesh.transform

    def page_points(self, node: Element | Group) -> list[Point]:
        mesh = self.shown_mesh(node)
        if mesh is None:
            return []
        world = self._display().world(node)
        return [world.map(p) for p in mesh.points()]

    def _forget_gone_points(self) -> None:
        """Undo can take away points that were selected."""
        node = self.target()
        mesh = self.shown_mesh(node) if node is not None else None
        count = len(mesh.offsets) if mesh is not None else 0
        self.selected = {i for i in self.selected if i < count}

    def _point_at(self, node: Element | Group, pos: Point, pixel_size: float) -> int | None:
        radius = HANDLE_RADIUS_PX * pixel_size
        best, distance = None, radius
        for i, p in enumerate(self.page_points(node)):
            d = p.distance_to(pos)
            if d <= distance:
                best, distance = i, d
        return best

    def _write(self, node: Element | Group, offsets: tuple[Point, ...], merge: bool = True) -> None:
        """Key the points when animating; else change the mesh itself."""
        doc, rig = self.session.document, self.session.rig
        animation = rig.animation(doc) if rig.pose_mode else None
        key = MERGE_KEY if merge else None
        cmd: Command
        if animation is not None:
            cmd = key_mesh(doc, animation.id, node.id, offsets, rig.frame, key, rig.keyframe_locks)
        else:
            cmd = set_mesh_offsets(doc, node.id, offsets, key)
        self.ctx.execute(cmd)
        self.ctx.request_redraw()

    # --- pointer ----------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        self._press = event
        self._dragging = False
        self._rubber = None
        self._forget_gone_points()
        node = self.target()
        hit = None
        if node is not None:
            hit = self._point_at(node, event.pos, event.pixel_size)
        self._on_point = hit is not None
        if hit is None:
            return
        if event.modifiers.shift:
            self.selected ^= {hit}
        elif hit not in self.selected:
            self.selected = {hit}
        mesh = self.shown_mesh(node)
        self._base = mesh.offsets if mesh is not None else ()
        self.ctx.request_redraw()

    def move(self, event: PointerEvent) -> None:
        press = self._press
        if press is None:
            return
        if not self._dragging:
            if press.pos.distance_to(event.pos) <= DRAG_TOLERANCE_PX * event.pixel_size:
                return
            self._dragging = True
        node = self.target()
        if self._on_point and node is not None:
            self._drag_points(node, press.pos, event.pos)
        elif node is not None and self.shown_mesh(node) is not None:
            self._rubber = BBox.from_points([press.pos, event.pos])
            self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        press = self._press
        if press is None:
            return
        if self._dragging and self._rubber is not None:
            self._select_in(self._rubber, event.modifiers.shift)
        elif not self._dragging and not self._on_point:
            self._click(press)
        self._finish()

    def cancel(self) -> None:
        if self._dragging and self._on_point:
            self.session.history.end_merge()
            self.session.history.undo()
        self._finish()

    def _finish(self) -> None:
        self.session.history.end_merge()
        self._press = None
        self._dragging = False
        self._on_point = False
        self._rubber = None
        self.ctx.request_redraw()

    def _drag_points(self, node: Element | Group, start: Point, pos: Point) -> None:
        mesh = self.shown_mesh(node)
        if mesh is None or not self.selected:
            return
        world = self._display().world(node)
        if abs((world @ mesh.transform).determinant()) < 1e-12:
            return
        d = to_grid(world, mesh).map_vector(pos - start)
        offsets = list(self._base)
        for i in self.selected:
            offsets[i] = offsets[i] + d
        self._write(node, tuple(offsets))

    def _select_in(self, box: BBox, add: bool) -> None:
        node = self.target()
        if node is None:
            return
        inside = {i for i, p in enumerate(self.page_points(node)) if box.contains_point(p)}
        self.selected = self.selected | inside if add else inside

    def _click(self, press: PointerEvent) -> None:
        """Pick an object, giving it a mesh if it has none."""
        doc = self.session.document
        element = geometry.hit_test(
            doc, press.pos, DRAG_TOLERANCE_PX * press.pixel_size, self._display()
        )
        self.selected = set()
        if element is None:
            self.session.selection.clear()
            return
        node = geometry.selectable_ancestor(element)
        self.session.selection.set([node.id])
        if isinstance(node, Element | Group) and node.mesh is None:
            self._run(lambda: create_mesh(doc, node.id, *self._grid()))
        self._warn_other_kind(node)

    def _grid(self) -> tuple[int, int]:
        shapes = self.session.settings.shapes
        return shapes.mesh_rows, shapes.mesh_cols

    def _run(self, make: Callable[[], Command]) -> None:
        try:
            self.ctx.execute(make())
        except MeshError as exc:
            self.ctx.set_status(str(exc))
        self.ctx.request_redraw()

    # --- commands (tool controls) -----------------------------------------------

    def set_grid(self, rows: int, cols: int) -> None:
        """New objects get this grid; the object being edited changes to it."""
        shapes = self.session.settings.shapes
        shapes.mesh_rows, shapes.mesh_cols = rows, cols
        node = self.target()
        mesh = node.mesh if node is not None else None
        if node is not None and isinstance(mesh, Mesh) and (mesh.rows, mesh.cols) != (rows, cols):
            self.selected = set()
            self._run(lambda: resize_mesh(self.session.document, node.id, rows, cols))

    def reset(self) -> None:
        """Every point back at rest."""
        node = self.target()
        mesh = self.shown_mesh(node) if node is not None else None
        if node is not None and mesh is not None:
            self._write(node, (Point(0.0, 0.0),) * len(mesh.offsets), merge=False)

    def apply(self) -> None:
        """Fold the deformation into the art."""
        node = self.target()
        if node is not None:
            self.selected = set()
            self._run(lambda: apply_mesh(self.session.document, node.id))

    def remove(self) -> None:
        node = self.target()
        if node is not None and node.mesh is not None:
            self.selected = set()
            self._run(lambda: remove_mesh(self.session.document, node.id))

    # --- keys -------------------------------------------------------------------

    def context_click(self, event: PointerEvent) -> None:
        before = self.target()
        super().context_click(event)
        if self.target() is not before:
            self.selected = set()

    def wants_key(self, event: KeyEvent) -> bool:
        self._forget_gone_points()
        if event.key in _ARROWS:  # with Ctrl they go through the frames
            return bool(self.selected) and not event.modifiers.ctrl
        if event.key in ("Delete", "Backspace"):
            return bool(self.selected)
        node = self.target()
        has_mesh = node is not None and self.shown_mesh(node) is not None
        return event.key == "A" and event.modifiers.ctrl and has_mesh

    def key_press(self, event: KeyEvent) -> bool:
        self._forget_gone_points()
        node = self.target()
        if event.key == "Escape":
            if self._press is not None:
                self.cancel()
            elif self.selected:
                self.selected = set()
            else:
                self.session.selection.clear()
            self.ctx.request_redraw()
            return True
        if node is None or not self.wants_key(event):
            return False
        mesh = self.shown_mesh(node)
        if mesh is None:
            return False
        if event.key == "A":
            self.selected = set(range(len(mesh.offsets)))
            self.ctx.request_redraw()
            return True
        offsets = list(mesh.offsets)
        if event.key in _ARROWS:
            step = self.session.settings.arrow_step * (10.0 if event.modifiers.shift else 1.0)
            dx, dy = _ARROWS[event.key]
            world = self._display().world(node)
            d = to_grid(world, mesh).map_vector(Point(dx * step, dy * step))
            for i in self.selected:
                offsets[i] = offsets[i] + d
        else:
            for i in self.selected:
                offsets[i] = Point(0.0, 0.0)
        self._write(node, tuple(offsets), merge=event.key in _ARROWS)
        return True

    # --- feedback ---------------------------------------------------------------

    def overlays(self, pixel_size: float) -> list[Overlay]:
        node = self.target()
        items: list[Overlay] = []
        mesh = self.shown_mesh(node) if node is not None else None
        if node is not None and mesh is not None:
            points = self.page_points(node)
            items += self._mesh_lines(mesh, points)
            for i, p in enumerate(points):
                items.append(OverlayNode(p, NodeShape.CIRCLE, i in self.selected))
        if self._rubber is not None:
            items.append(OverlayRubberBand(self._rubber))
        return items

    def _mesh_lines(self, mesh: AnyMesh, points: list[Point]) -> list[Overlay]:
        assert isinstance(mesh, Mesh)
        lines: list[Overlay] = []
        for r in range(mesh.rows + 1):
            for c in range(mesh.cols + 1):
                if c < mesh.cols:
                    lines.append(
                        OverlayLine(points[mesh.index(r, c)], points[mesh.index(r, c + 1)])
                    )
                if r < mesh.rows:
                    lines.append(
                        OverlayLine(points[mesh.index(r, c)], points[mesh.index(r + 1, c)])
                    )
        return lines
