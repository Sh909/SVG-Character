"""Selection tool with transform box.

Behaviour follows Inkscape's selector (``src/ui/tools/select-tool.cpp`` and
``src/seltrans.cpp``):

* click selects the top-level object under the cursor; Shift+click toggles;
* dragging an object moves the selection (Ctrl constrains to an axis);
* dragging on empty canvas draws a rubber band that selects fully enclosed objects;
* clicking an already selected object toggles between scale and rotate handles;
* scale handles: corners and sides, Shift keeps proportions;
* rotate handles: corners, rotating around the rotation center, Shift snaps to 15°;
* the rotation center is the objects' pivot (else the box center); drag it to
  move the pivot (it snaps), Shift+click it to reset it.

Bones (shown at rest) can be picked too, as in Blender: click a bone to
select it alone, Shift+click a bone to add it to (or remove it from) the
selected objects, so Skeleton ▸ Bind to Bone (Ctrl+P) has both. Selecting
objects without Shift deselects the bone.

The box is the axis-aligned bounding box of the selection in document space.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum, auto

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import SetProperties, transform_nodes
from chareditor.core.document import Group, Node
from chareditor.core.elements import Element, Text
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.i18n import tr
from chareditor.render import geometry
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    HANDLE_RADIUS_PX,
    HandleKind,
    KeyEvent,
    Overlay,
    OverlayBox,
    OverlayHandle,
    OverlayRubberBand,
    OverlaySnap,
    PointerEvent,
    Tool,
    ToolContext,
)
from chareditor.tools.bones import bone_at
from chareditor.tools.snapping import Snapper, SnapResult, snap_sources

ROTATION_SNAP_DEG = 15.0
MIN_SCALE = 1e-3
_ARROWS = {"Left": (-1.0, 0.0), "Right": (1.0, 0.0), "Up": (0.0, -1.0), "Down": (0.0, 1.0)}


def _pivot_of(node: Node) -> Point | None:
    return node.pivot if isinstance(node, Element | Group) else None


class _State(Enum):
    IDLE = auto()
    PENDING = auto()  # pressed on an object, not dragged yet
    MOVING = auto()
    RUBBER = auto()
    SCALING = auto()
    ROTATING = auto()
    PIVOT = auto()  # dragging the rotation center


class HandleMode(Enum):
    SCALE = auto()
    ROTATE = auto()


@dataclass(frozen=True, slots=True)
class _Handle:
    kind: HandleKind
    pos: Point
    # Relative position on the box: (-1|0|1, -1|0|1); (0, 0) is the center.
    sx: int
    sy: int


class SelectTool(Tool):
    name = "select"
    label = "Select"
    shortcut = "S"
    cursor = "arrow"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self.handle_mode = HandleMode.SCALE
        self._state = _State.IDLE
        self._start = Point(0, 0)
        self._current = Point(0, 0)
        self._applied = Transform()
        self._box: BBox | None = None
        self._handle: _Handle | None = None
        self._snapper: Snapper | None = None
        self._snap_sources: list[Point] = []
        self._snap: SnapResult | None = None
        self._target_id: str | None = None
        self._target_was_selected = False
        self._center: Point | None = None  # rotation center of the current drag
        self._hover_bone: str | None = None
        self.session.selection.changed.connect(self._on_selection_changed)

    # --- geometry --------------------------------------------------------

    def selection_box(self) -> BBox | None:
        return geometry.nodes_bbox(self.session.selection.nodes())

    def rotation_center(self, box: BBox) -> Point:
        """The selection's shared pivot (document coordinates), else the box center."""
        nodes = self.session.selection.nodes()
        pivots = [n.world_transform().map(p) for n in nodes if (p := _pivot_of(n)) is not None]
        shared = pivots and len(pivots) == len(nodes)
        if shared and all(p.distance_to(pivots[0]) < 1e-6 for p in pivots):
            return pivots[0]
        return box.center

    def _set_pivots(self, pos: Point | None, merge_key: str | None = None) -> None:
        """Set (or with None reset) the pivot of every selected object."""
        cmds: list[Command] = []
        for node in self.session.selection.nodes():
            if not isinstance(node, Element | Group):
                continue
            local = node.world_transform().inverted().map(pos) if pos is not None else None
            cmds.append(SetProperties(node.id, {"pivot": local}, "Move rotation center", merge_key))
        if cmds:
            self.ctx.execute(CompoundCommand(cmds, "Move rotation center", merge_key))

    def _handles(self, box: BBox) -> list[_Handle]:
        c = box.center
        xs = {-1: box.left, 0: c.x, 1: box.right}
        ys = {-1: box.top, 0: c.y, 1: box.bottom}
        if self.handle_mode == HandleMode.SCALE:
            return [
                _Handle(HandleKind.SCALE, Point(xs[sx], ys[sy]), sx, sy)
                for sy in (-1, 0, 1)
                for sx in (-1, 0, 1)
                if (sx, sy) != (0, 0)
            ]
        handles = [
            _Handle(HandleKind.ROTATE, Point(xs[sx], ys[sy]), sx, sy)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        handles.append(_Handle(HandleKind.CENTER, self.rotation_center(box), 0, 0))
        return handles

    def _handle_at(self, pos: Point, pixel_size: float) -> _Handle | None:
        box = self.selection_box()
        if box is None:
            return None
        radius = HANDLE_RADIUS_PX * pixel_size
        for handle in self._handles(box):
            if handle.pos.distance_to(pos) <= radius:
                return handle
        return None

    # --- events ----------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        self._start = self._current = event.pos
        self._applied = Transform()
        handle = self._handle_at(event.pos, event.pixel_size)
        if handle is not None and handle.kind == HandleKind.CENTER:
            if event.modifiers.shift:
                self._set_pivots(None)
                return
            self._handle = handle
            self._state = _State.PIVOT
            self._snapper = Snapper(self.session)
            return
        if handle is not None:
            self._handle = handle
            self._box = self.selection_box()
            self._center = self.rotation_center(self._box) if self._box else None
            self._state = _State.SCALING if handle.kind == HandleKind.SCALE else _State.ROTATING
            self._snapper = Snapper(self.session, set(self.session.selection.ids))
            return

        selection = self.session.selection
        rig = self.session.rig
        bone = bone_at(self.session, event.pos, event.pixel_size)
        if bone is not None:
            bone_id = bone.placed.bone.id
            if event.modifiers.shift:
                rig.select_bone(None if rig.selected_bone_id == bone_id else bone_id)
            else:
                selection.clear()
                rig.select_bone(bone_id)
            self._state = _State.IDLE
            self.ctx.request_redraw()
            return
        hit = geometry.hit_test(
            self.session.document, event.pos, DRAG_TOLERANCE_PX * event.pixel_size
        )
        if hit is None:
            self._state = _State.RUBBER
            return
        target = geometry.selectable_ancestor(hit).id
        if event.double_click and isinstance(hit, Text) and target == hit.id:
            # Inkscape: double click on a text edits it with the text tool.
            selection.set([target])
            self._state = _State.IDLE
            self.ctx.activate_tool("text")
            return
        self._target_id = target
        self._target_was_selected = target in selection
        if event.modifiers.shift:
            selection.toggle(target)
        else:
            rig.select_bone(None)
            if not self._target_was_selected:
                selection.set([target])
        self._state = _State.PENDING

    def move(self, event: PointerEvent) -> None:
        self._current = event.pos
        if self._state == _State.IDLE:
            hover = bone_at(self.session, event.pos, event.pixel_size)
            hot = hover.placed.bone.id if hover is not None else None
            if hot != self._hover_bone:
                self._hover_bone = hot
                self.ctx.request_redraw()
        dragged = self._start.distance_to(event.pos) > DRAG_TOLERANCE_PX * event.pixel_size
        if self._state == _State.PENDING and dragged:
            if self._target_id not in self.session.selection:
                # Shift-click just deselected it: nothing to drag.
                self._state = _State.IDLE
                return
            self._state = _State.MOVING
            nodes = self.session.selection.nodes()
            self._snapper = Snapper(self.session, {n.id for n in nodes})
            self._snap_sources = snap_sources(nodes)
        if self._state == _State.MOVING:
            self._drag_move(event)
        elif self._state == _State.SCALING:
            self._drag_scale(event)
        elif self._state == _State.ROTATING:
            self._drag_rotate(event)
        elif self._state == _State.PIVOT:
            pos = event.pos
            if self._snapper is not None:
                self._snap = self._snapper.snap_point(pos, event.pixel_size)
                if self._snap is not None:
                    pos = self._snap.point
            self._set_pivots(pos, "select-pivot")
        if self._state != _State.IDLE:
            self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        selection = self.session.selection
        if self._state == _State.PENDING and not event.modifiers.shift:
            if self._target_was_selected:
                self.handle_mode = (
                    HandleMode.ROTATE if self.handle_mode == HandleMode.SCALE else HandleMode.SCALE
                )
        elif self._state == _State.RUBBER:
            box = BBox.from_points([self._start, event.pos])
            dragged = self._start.distance_to(event.pos) > DRAG_TOLERANCE_PX * event.pixel_size
            ids = geometry.selectable_in_rect(self.session.document, box) if dragged else []
            if event.modifiers.shift:
                selection.add(ids)
            else:
                selection.set(ids)
                self.session.rig.select_bone(None)
        self._finish()

    def cancel(self) -> None:
        if self._state in (_State.MOVING, _State.SCALING, _State.ROTATING):
            # Revert the live transform of this drag.
            self._apply_total(Transform())
        self._finish()

    def hot_bone(self) -> str | None:
        return self._hover_bone

    def key_press(self, event: KeyEvent) -> bool:
        if event.key == "Escape":
            if self._state != _State.IDLE:
                self.cancel()
            else:
                self.session.selection.clear()
                self.session.rig.select_bone(None)
            self.ctx.request_redraw()
            return True
        if event.key in _ARROWS and self._state == _State.IDLE:
            return self._nudge(event)
        return False

    def wants_key(self, event: KeyEvent) -> bool:
        """The arrows move what is selected; with nothing, they are the timeline's."""
        if event.key not in _ARROWS or event.modifiers.ctrl or self._state != _State.IDLE:
            return False
        return any(not n.is_effectively_locked() for n in self.session.selection.nodes())

    def _nudge(self, event: KeyEvent) -> bool:
        """Arrow keys, as in Inkscape: the arrow step, or one screen pixel with Alt; Shift
        makes it ten times as far. Presses in a row on one selection are one undo step."""
        nodes = [n for n in self.session.selection.nodes() if not n.is_effectively_locked()]
        mods = event.modifiers
        if not nodes or mods.ctrl:
            return False
        step = self.ctx.pixel_size() if mods.alt else self.session.settings.arrow_step
        step *= 10.0 if mods.shift else 1.0
        dx, dy = _ARROWS[event.key]
        ids = [n.id for n in nodes]
        self.ctx.execute(
            transform_nodes(
                self.session.document,
                ids,
                Transform.translate(dx * step, dy * step),
                "Move",
                "nudge:" + ",".join(ids),
            )
        )
        self.ctx.request_redraw()
        return True

    def _finish(self) -> None:
        self.session.history.end_merge()
        self._state = _State.IDLE
        self._handle = None
        self._box = None
        self._center = None
        self._target_id = None
        self._snapper = None
        self._snap_sources = []
        self._snap = None
        self.ctx.request_redraw()

    def _on_selection_changed(self, _ids: list[str]) -> None:
        # A new selection always starts with scale handles, as in Inkscape.
        self.handle_mode = HandleMode.SCALE

    # --- drags -----------------------------------------------------------

    def _apply_total(self, total: Transform) -> None:
        """Make the transform accumulated during this drag equal to ``total``."""
        delta = total @ self._applied.inverted()
        if delta.is_identity(1e-12):
            return
        cmd = transform_nodes(
            self.session.document,
            self.session.selection.ids,
            delta,
            label=self._drag_label(),
            merge_key="select-drag",
        )
        self.ctx.execute(cmd)
        self._applied = total

    def _drag_label(self) -> str:
        return {
            _State.MOVING: "Move",
            _State.SCALING: "Scale",
            _State.ROTATING: "Rotate",
        }.get(self._state, "Transform")

    def _drag_move(self, event: PointerEvent) -> None:
        dx = event.pos.x - self._start.x
        dy = event.pos.y - self._start.y
        if event.modifiers.ctrl:
            if abs(dx) >= abs(dy):
                dy = 0.0
            else:
                dx = 0.0
        if self._snapper is not None:
            snapped, self._snap = self._snapper.snap_delta(
                self._snap_sources, Point(dx, dy), event.pixel_size
            )
            # A constrained move only snaps along its free axis.
            dx = snapped.x if not (event.modifiers.ctrl and dx == 0.0) else 0.0
            dy = snapped.y if not (event.modifiers.ctrl and dy == 0.0) else 0.0
        self._apply_total(Transform.translate(dx, dy))
        self.ctx.set_status(tr("Move {0:.1f}, {1:.1f}").format(dx, dy))

    def _drag_scale(self, event: PointerEvent) -> None:
        assert self._box is not None and self._handle is not None
        box, h = self._box, self._handle
        pos = event.pos
        if self._snapper is not None:
            self._snap = self._snapper.snap_point(pos, event.pixel_size)
            if self._snap is not None:
                pos = self._snap.point
        c = box.center
        anchor = Point(
            {-1: box.right, 0: c.x, 1: box.left}[h.sx],
            {-1: box.bottom, 0: c.y, 1: box.top}[h.sy],
        )

        def factor(pos: float, handle: float, anchor_v: float) -> float:
            span = handle - anchor_v
            return (pos - anchor_v) / span if abs(span) > 1e-12 else 1.0

        sx = factor(pos.x, h.pos.x, anchor.x) if h.sx else 1.0
        sy = factor(pos.y, h.pos.y, anchor.y) if h.sy else 1.0
        if event.modifiers.shift:
            if h.sx and h.sy:
                s = max(abs(sx), abs(sy))
                sx, sy = math.copysign(s, sx), math.copysign(s, sy)
            elif h.sx:
                sy = abs(sx)
            else:
                sx = abs(sy)
        sx = math.copysign(max(abs(sx), MIN_SCALE), sx)
        sy = math.copysign(max(abs(sy), MIN_SCALE), sy)
        self._apply_total(Transform.scale(sx, sy, anchor.x, anchor.y))
        self.ctx.set_status(
            tr("Scale {0:.1f} x {1:.1f} ({2:.0f}% x {3:.0f}%)").format(
                box.width * abs(sx), box.height * abs(sy), abs(sx) * 100, abs(sy) * 100
            )
        )

    def _drag_rotate(self, event: PointerEvent) -> None:
        assert self._box is not None
        c = self._center or self._box.center
        angle = (event.pos - c).angle() - (self._start - c).angle()
        if event.modifiers.shift:
            angle = round(angle / ROTATION_SNAP_DEG) * ROTATION_SNAP_DEG
        angle = (angle + 180.0) % 360.0 - 180.0
        self._apply_total(Transform.rotate(angle, c.x, c.y))
        self.ctx.set_status(tr("Rotate {0:.1f}°").format(angle))

    # --- feedback --------------------------------------------------------

    def cursor_at(self, pos: Point, pixel_size: float) -> str:
        handle = self._handle_at(pos, pixel_size)
        if handle is None:
            return "arrow"
        if handle.kind == HandleKind.ROTATE:
            return "rotate"
        if handle.sx == 0:
            return "size_ver"
        if handle.sy == 0:
            return "size_hor"
        return "size_fdiag" if handle.sx == handle.sy else "size_bdiag"

    def overlays(self, pixel_size: float) -> list[Overlay]:
        items: list[Overlay] = []
        if self._state == _State.RUBBER:
            items.append(OverlayRubberBand(BBox.from_points([self._start, self._current])))
        if self._snap is not None:
            items.append(OverlaySnap(self._snap.point, self._snap.kind.value))
        box = self.selection_box()
        if box is None:
            return items
        items.append(OverlayBox(box))
        hide_handles = self._state == _State.MOVING
        if not hide_handles:
            for h in self._handles(box):
                angle = math.degrees(math.atan2(h.sy, h.sx)) if (h.sx or h.sy) else 0.0
                hot = self._handle is not None and (h.sx, h.sy) == (
                    self._handle.sx,
                    self._handle.sy,
                )
                items.append(OverlayHandle(h.pos, h.kind, angle, hot))
        return items
