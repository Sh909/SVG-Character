"""Node tool: edit the nodes, handles and segments of the selected paths.

Behaviour follows Inkscape's node tool (``src/ui/tool/``), with this editor's
modifiers (Shift = 15° snap, Ctrl = constrain moves to one axis):

- click a node to select it, Shift+click toggles, drag a rubber band to select
  several; Ctrl+click cycles corner → smooth → symmetric, Ctrl+Alt+click deletes;
- drag nodes to move them, drag a handle to reshape (the opposite handle
  follows the node type), drag a segment to bend it;
- click a segment to select its two nodes, double-click it to insert a node;
- keys: Delete/Backspace delete (the shape is refitted), Insert adds midpoints,
  Shift+J joins two end nodes, Alt+J joins them with a segment, Shift+B breaks,
  Shift+C/S/Y/A set corner/smooth/symmetric/auto, Shift+L/U make segments
  straight/curved, Ctrl+A selects all nodes, Esc deselects.

Node selection is tool state, keyed by path id. Each edit replaces the path's
``data`` with a ``SetProperties`` command; drags merge into one undo step.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, auto

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import RemoveNode, SetProperties
from chareditor.core.elements import Element, Path
from chareditor.core.geometry import path_edit
from chareditor.core.geometry.path import NodeType, PathData
from chareditor.core.geometry.path_edit import HandleSide, NodeRef
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.i18n import tr
from chareditor.render import geometry
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    HANDLE_RADIUS_PX,
    HandleKind,
    KeyEvent,
    NodeShape,
    Overlay,
    OverlayBox,
    OverlayHandle,
    OverlayLine,
    OverlayNode,
    OverlayPath,
    OverlayRubberBand,
    OverlaySnap,
    PointerEvent,
    Tool,
    ToolContext,
)
from chareditor.tools.snapping import Snapper, SnapResult

SNAP_DEGREES = 15.0
SEGMENT_TOLERANCE_PX = 4.0
MERGE_KEY = "node-edit"

_TYPE_CYCLE = [NodeType.CORNER, NodeType.SMOOTH, NodeType.SYMMETRIC]
_TYPE_KEYS = {
    "C": NodeType.CORNER,
    "S": NodeType.SMOOTH,
    "Y": NodeType.SYMMETRIC,
    "A": NodeType.AUTO,
}


class _Kind(Enum):
    NONE = auto()
    NODE = auto()
    HANDLE = auto()
    SEGMENT = auto()


@dataclass(frozen=True, slots=True)
class _Target:
    kind: _Kind
    path_id: str = ""
    ref: NodeRef = (0, 0)
    side: HandleSide = "in"
    t: float = 0.0  # segment parameter; ``ref`` is the segment's start node


class _State(Enum):
    IDLE = auto()
    PRESSED = auto()
    DRAG_NODES = auto()
    DRAG_HANDLE = auto()
    DRAG_SEGMENT = auto()
    RUBBER = auto()


def _node_shape(node_type: NodeType) -> NodeShape:
    if node_type == NodeType.CORNER:
        return NodeShape.DIAMOND
    if node_type == NodeType.AUTO:
        return NodeShape.CIRCLE
    return NodeShape.SQUARE


def _snap(origin: Point, p: Point) -> Point:
    v = p - origin
    length = v.length()
    if length < 1e-12:
        return p
    step = math.radians(SNAP_DEGREES)
    angle = round(math.atan2(v.y, v.x) / step) * step
    return Point(origin.x + length * math.cos(angle), origin.y + length * math.sin(angle))


class NodeTool(Tool):
    name = "node"
    label = "Node"
    shortcut = "N"
    cursor = "arrow"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._selected: dict[str, set[NodeRef]] = {}
        self._state = _State.IDLE
        self._target = _Target(_Kind.NONE)
        self._press: PointerEvent | None = None
        self._start_data: dict[str, PathData] = {}
        self._box: BBox | None = None
        self._pixel_size = 1.0
        self._hover: Point | None = None
        self._snapper: Snapper | None = None
        self._snap: SnapResult | None = None

    # --- model access ---------------------------------------------------------

    def paths(self) -> list[Path]:
        """Editable paths: selected ones and those inside selected groups."""
        result: list[Path] = []
        for node in self.session.selection.nodes():
            for n in node.walk():
                editable = n.is_effectively_visible() and not n.is_effectively_locked()
                if isinstance(n, Path) and editable and n not in result:
                    result.append(n)
        return result

    def selected_refs(self, path: Path) -> set[NodeRef]:
        refs = self._selected.get(path.id, set())
        return {r for r in refs if r in path_edit.all_refs(path.data)}

    def selected_nodes(self) -> dict[str, set[NodeRef]]:
        """Valid node selection of the editable paths."""
        result = {}
        for path in self.paths():
            refs = self.selected_refs(path)
            if refs:
                result[path.id] = refs
        return result

    def set_node_selection(self, selection: dict[str, set[NodeRef]]) -> None:
        self._selected = {k: set(v) for k, v in selection.items() if v}
        self.ctx.request_redraw()

    def _path(self, path_id: str) -> Path:
        node = self.session.document.get(path_id)
        assert isinstance(node, Path)
        return node

    # --- hit testing ------------------------------------------------------------

    def _visible_handles(self, path: Path) -> list[tuple[NodeRef, HandleSide, Point]]:
        """Handles of selected nodes and of their neighbours (local coordinates)."""
        refs = set(self.selected_refs(path))
        for s, i in list(refs):
            sp = path.data.subpaths[s]
            n = sp.node_count
            if i > 0 or sp.closed:
                refs.add((s, (i - 1) % n))
            if i < n - 1 or sp.closed:
                refs.add((s, (i + 1) % n))
        result = []
        for ref in sorted(refs):
            h_in, h_out = path_edit.node_handles(path.data, ref)
            if h_in is not None:
                result.append((ref, "in", h_in))
            if h_out is not None:
                result.append((ref, "out", h_out))
        return result

    def _hit(self, pos: Point, pixel_size: float) -> _Target:
        radius = HANDLE_RADIUS_PX * pixel_size
        paths = self.paths()
        for path in paths:
            world = path.world_transform()
            for ref, side, h in self._visible_handles(path):
                if world.map(h).distance_to(pos) <= radius:
                    return _Target(_Kind.HANDLE, path.id, ref, side)
        for path in reversed(paths):
            world = path.world_transform()
            for s, sp in enumerate(path.data.subpaths):
                for i, p in enumerate(sp.nodes()):
                    if world.map(p).distance_to(pos) <= radius:
                        return _Target(_Kind.NODE, path.id, (s, i))
        tolerance = SEGMENT_TOLERANCE_PX * pixel_size
        for path in reversed(paths):
            world = path.world_transform()
            for s, sp in enumerate(path.data.subpaths):
                for k, seg in enumerate(sp.segments):
                    doc_seg = seg.transformed(world)
                    t = doc_seg.nearest_t(pos)
                    if doc_seg.point_at(t).distance_to(pos) <= tolerance:
                        return _Target(_Kind.SEGMENT, path.id, (s, k), t=t)
        return _Target(_Kind.NONE)

    # --- events -------------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        self._press = event
        self._target = self._hit(event.pos, event.pixel_size)
        self._state = _State.PRESSED
        self._start_data = {p.id: p.data for p in self.paths()}
        target, mods = self._target, event.modifiers
        if target.kind == _Kind.SEGMENT and event.double_click:
            path = self._path(target.path_id)
            data, ref = path_edit.insert_node(path.data, target.ref[0], target.ref[1], target.t)
            self._commit({path.id: data}, "Insert node")
            self.set_node_selection({path.id: {ref}})
            self._state = _State.IDLE
        elif target.kind == _Kind.NODE and not (mods.shift or mods.ctrl or mods.alt):
            if target.ref not in self._selected.get(target.path_id, set()):
                self.set_node_selection({target.path_id: {target.ref}})

    def move(self, event: PointerEvent) -> None:
        self._hover = event.pos
        press = self._press
        if self._state == _State.IDLE or press is None:
            self.ctx.request_redraw()
            return
        if self._state == _State.PRESSED:
            if press.pos.distance_to(event.pos) <= DRAG_TOLERANCE_PX * event.pixel_size:
                return
            self._start_drag()
        delta = event.pos - press.pos
        if self._state == _State.DRAG_NODES:
            if event.modifiers.ctrl:
                delta = Point(delta.x, 0.0) if abs(delta.x) >= abs(delta.y) else Point(0.0, delta.y)
            self._drag_nodes(delta, event)
        elif self._state == _State.DRAG_HANDLE:
            self._pixel_size = event.pixel_size
            self._drag_handle(event.pos, event.modifiers.shift)
        elif self._state == _State.DRAG_SEGMENT:
            self._drag_segment(delta)
        elif self._state == _State.RUBBER:
            self._box = BBox.from_points([press.pos, event.pos])
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        state, target, press = self._state, self._target, self._press
        if state in (_State.DRAG_NODES, _State.DRAG_HANDLE, _State.DRAG_SEGMENT):
            self.session.history.end_merge()
        elif state == _State.RUBBER and self._box is not None:
            self._select_in_box(self._box, add=event.modifiers.shift)
        elif state == _State.PRESSED and press is not None:
            self._click(target, press)
        self._state = _State.IDLE
        self._box = None
        self._press = None
        self._snapper = None
        self._snap = None
        self.ctx.request_redraw()

    def cancel(self) -> None:
        if self._state in (_State.DRAG_NODES, _State.DRAG_HANDLE, _State.DRAG_SEGMENT):
            self.session.history.end_merge()
        self._state = _State.IDLE
        self._box = None
        self._press = None
        self.ctx.request_redraw()

    def _start_drag(self) -> None:
        target = self._target
        mods = self._press.modifiers if self._press else None
        if target.kind == _Kind.NODE:
            if mods is not None and mods.shift:
                self._selected.setdefault(target.path_id, set()).add(target.ref)
            self._state = _State.DRAG_NODES
            # Moving nodes (and their segments) are not targets: no snapping to themselves.
            self._snapper = Snapper(self.session, exclude_nodes=self.selected_nodes())
        elif target.kind == _Kind.HANDLE:
            self._state = _State.DRAG_HANDLE
            self._snapper = Snapper(self.session, exclude_nodes={target.path_id: {target.ref}})
        elif target.kind == _Kind.SEGMENT:
            self._state = _State.DRAG_SEGMENT
        else:
            self._state = _State.RUBBER

    def _click(self, target: _Target, press: PointerEvent) -> None:
        mods = press.modifiers
        if target.kind == _Kind.NODE:
            refs = self._selected.setdefault(target.path_id, set())
            if mods.ctrl and mods.alt:
                path = self._path(target.path_id)
                self._commit(
                    {path.id: path_edit.delete_nodes(path.data, {target.ref})}, "Delete node"
                )
                refs.clear()
            elif mods.ctrl:
                path = self._path(target.path_id)
                current = path.data.subpaths[target.ref[0]].node_type(target.ref[1])
                index = _TYPE_CYCLE.index(current) if current in _TYPE_CYCLE else 0
                new_type = _TYPE_CYCLE[(index + 1) % len(_TYPE_CYCLE)]
                data = path_edit.set_node_types(path.data, {target.ref}, new_type)
                self._commit({path.id: data}, "Change node type")
            elif mods.shift:
                refs ^= {target.ref}
            else:
                self.set_node_selection({target.path_id: {target.ref}})
        elif target.kind == _Kind.SEGMENT:
            path = self._path(target.path_id)
            sp = path.data.subpaths[target.ref[0]]
            s, k = target.ref
            ends = {(s, k), (s, (k + 1) % sp.node_count)}
            if mods.shift:
                self._selected.setdefault(path.id, set()).update(ends)
            else:
                self.set_node_selection({path.id: ends})
        elif target.kind == _Kind.NONE:
            self._click_empty(press)

    def _click_empty(self, press: PointerEvent) -> None:
        tolerance = DRAG_TOLERANCE_PX * press.pixel_size
        element = geometry.hit_test(self.session.document, press.pos, tolerance)
        if element is not None:
            target = geometry.selectable_ancestor(element)
            if press.modifiers.shift:
                self.session.selection.add([target.id])
            elif target.id not in self.session.selection:
                self.session.selection.set([target.id])
                self._selected = {}
        elif self.selected_nodes():
            self._selected = {}
        else:
            self.session.selection.clear()

    def _select_in_box(self, box: BBox, add: bool) -> None:
        selection = {k: set(v) for k, v in self._selected.items()} if add else {}
        for path in self.paths():
            world = path.world_transform()
            for s, sp in enumerate(path.data.subpaths):
                for i, p in enumerate(sp.nodes()):
                    if box.contains_point(world.map(p)):
                        selection.setdefault(path.id, set()).add((s, i))
        self.set_node_selection(selection)

    # --- drags ----------------------------------------------------------------------

    def _local(self, path_id: str) -> Transform:
        return self._path(path_id).world_transform().inverted()

    def _drag_nodes(self, delta: Point, event: PointerEvent) -> None:
        t = self._target
        if self._snapper is not None and t.kind == _Kind.NODE:
            path = self._path(t.path_id)
            start = self._start_data[t.path_id]
            grabbed = path.world_transform().map(start.subpaths[t.ref[0]].nodes()[t.ref[1]])
            snapped, self._snap = self._snapper.snap_delta([grabbed], delta, event.pixel_size)
            constrained = event.modifiers.ctrl
            delta = Point(
                0.0 if constrained and delta.x == 0.0 else snapped.x,
                0.0 if constrained and delta.y == 0.0 else snapped.y,
            )
        new: dict[str, PathData] = {}
        for path_id, refs in self.selected_nodes().items():
            local_delta = self._local(path_id).map_vector(delta)
            new[path_id] = path_edit.move_nodes(self._start_data[path_id], refs, local_delta)
        self._commit(new, "Move nodes", MERGE_KEY)

    def _drag_handle(self, pos: Point, snap: bool) -> None:
        t = self._target
        start = self._start_data[t.path_id]
        world = self._path(t.path_id).world_transform()
        node = world.map(start.subpaths[t.ref[0]].nodes()[t.ref[1]])
        if snap:
            pos = _snap(node, pos)
        elif self._snapper is not None:
            self._snap = self._snapper.snap_point(pos, self._pixel_size)
            if self._snap is not None:
                pos = self._snap.point
        local = world.inverted().map(pos)
        data = path_edit.move_handle(start, t.ref, t.side, local)
        self._commit({t.path_id: data}, "Move handle", MERGE_KEY)

    def _drag_segment(self, delta: Point) -> None:
        t = self._target
        local_delta = self._local(t.path_id).map_vector(delta)
        start = self._start_data[t.path_id]
        data = path_edit.drag_segment(start, t.ref[0], t.ref[1], t.t, local_delta)
        self._commit({t.path_id: data}, "Drag curve", MERGE_KEY)

    # --- commands ----------------------------------------------------------------------

    def _commit(
        self, new_data: dict[str, PathData], label: str, merge_key: str | None = None
    ) -> None:
        cmds: list[Command] = []
        for path_id, data in new_data.items():
            if data.is_empty():
                cmds.append(RemoveNode(path_id, label))
            else:
                cmds.append(SetProperties(path_id, {"data": data}, label, merge_key))
        if cmds:
            self.ctx.execute(CompoundCommand(cmds, label, merge_key))

    def _apply(
        self,
        op: Callable[[PathData, set[NodeRef]], tuple[PathData, set[NodeRef]] | PathData | None],
        label: str,
    ) -> bool:
        """Run ``op`` on every path with selected nodes; returns False if nothing changed."""
        new_data: dict[str, PathData] = {}
        new_selection = self.selected_nodes()
        for path_id, refs in list(new_selection.items()):
            result = op(self._path(path_id).data, refs)
            if result is None:
                continue
            if isinstance(result, tuple):
                new_data[path_id], new_selection[path_id] = result
            else:
                new_data[path_id] = result
                new_selection[path_id] = refs
        if not new_data:
            return False
        self._commit(new_data, label)
        self.set_node_selection(
            {
                k: v
                for k, v in new_selection.items()
                if k not in new_data or not new_data[k].is_empty()
            }
        )
        return True

    def delete_selected(self) -> bool:
        return self._apply(lambda d, r: (path_edit.delete_nodes(d, r), set()), "Delete nodes")

    def insert_midpoints(self) -> bool:
        return self._apply(path_edit.insert_midpoints, "Insert nodes")

    def break_selected(self) -> bool:
        return self._apply(path_edit.break_nodes, "Break nodes")

    def join_selected(self, with_segment: bool = False) -> bool:
        done = self._apply(
            lambda d, r: path_edit.join_nodes(d, r, with_segment),
            "Join with segment" if with_segment else "Join nodes",
        )
        if not done:
            self.ctx.set_status(tr("Select two end nodes of the same path to join them"))
        return done

    def set_type(self, node_type: NodeType) -> bool:
        return self._apply(
            lambda d, r: path_edit.set_node_types(d, r, node_type), "Change node type"
        )

    def set_segments(self, curve: bool) -> bool:
        label = "Make segments curves" if curve else "Make segments lines"
        return self._apply(lambda d, r: path_edit.set_segments_kind(d, r, curve), label)

    def select_all_nodes(self) -> None:
        self.set_node_selection({p.id: path_edit.all_refs(p.data) for p in self.paths()})

    # --- keys -------------------------------------------------------------------------

    def _key_action(self, event: KeyEvent) -> Callable[[], object] | None:
        mods, key = event.modifiers, event.key
        has_nodes = bool(self.selected_nodes())
        if key == "A" and mods.ctrl and not mods.shift:
            return self.select_all_nodes if self.paths() else None
        if not has_nodes:
            return None
        if key in ("Delete", "Backspace") and not mods.ctrl:
            return self.delete_selected
        if key == "Insert":
            return self.insert_midpoints
        if key == "Escape":
            return lambda: self.set_node_selection({})
        if key == "J" and mods.alt and not mods.ctrl:
            return lambda: self.join_selected(with_segment=True)
        if not mods.shift or mods.ctrl or mods.alt:
            return None
        if key == "J":
            return self.join_selected
        if key == "B":
            return self.break_selected
        if key in _TYPE_KEYS:
            node_type = _TYPE_KEYS[key]
            return lambda: self.set_type(node_type)
        if key in ("L", "U"):
            curve = key == "U"
            return lambda: self.set_segments(curve)
        return None

    def wants_key(self, event: KeyEvent) -> bool:
        return self._key_action(event) is not None

    def key_press(self, event: KeyEvent) -> bool:
        action = self._key_action(event)
        if action is not None:
            action()
            self.ctx.request_redraw()
            return True
        if event.key == "Escape":
            self.session.selection.clear()
            return True
        return False

    # --- feedback -----------------------------------------------------------------------

    def overlays(self, pixel_size: float) -> list[Overlay]:
        result: list[Overlay] = []
        paths = self.paths()
        for node in self.session.selection.nodes():
            if not any(isinstance(n, Path) for n in node.walk()) and any(
                isinstance(n, Element) for n in node.walk()
            ):
                box = geometry.node_bbox(node)
                if box is not None:
                    result.append(OverlayBox(box))
        radius = HANDLE_RADIUS_PX * pixel_size
        for path in paths:
            world = path.world_transform()
            result.append(OverlayPath(path.data.transformed(world)))
            for ref, _side, h in self._visible_handles(path):
                node_pos = path.data.subpaths[ref[0]].nodes()[ref[1]]
                result.append(OverlayLine(world.map(node_pos), world.map(h)))
                result.append(OverlayHandle(world.map(h), HandleKind.CONTROL))
            selected = self.selected_refs(path)
            for s, sp in enumerate(path.data.subpaths):
                for i, p in enumerate(sp.nodes()):
                    pos = world.map(p)
                    hot = self._hover is not None and self._hover.distance_to(pos) <= radius
                    result.append(
                        OverlayNode(pos, _node_shape(sp.node_type(i)), (s, i) in selected, hot)
                    )
        if self._box is not None:
            result.append(OverlayRubberBand(self._box))
        if self._snap is not None:
            result.append(OverlaySnap(self._snap.point, self._snap.kind.value))
        return result
