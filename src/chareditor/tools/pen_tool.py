"""Pen tool (Bézier), modelled on Inkscape's pen state machine.

- Click adds a corner node; press-and-drag adds a symmetric node whose
  outgoing handle follows the pointer (the incoming one mirrors it).
- Clicking the first node closes the path (dragging there shapes the closing
  curve); clicking the last node again, Enter or Escape finish an open path.
- Backspace/Delete remove the last node.
- Shift snaps the new segment, or the handle being dragged, to 15° steps.

The path in progress lives in the tool and is drawn as an overlay; finishing
inserts the ``Path`` element with a single command (one undo step).
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.elements import Path
from chareditor.core.geometry.bezier import Cubic, Line, Segment
from chareditor.core.geometry.path import NodeType, PathData, Subpath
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
    OverlayLine,
    OverlayPath,
    OverlaySnap,
    PointerEvent,
    Tool,
    ToolContext,
)
from chareditor.tools.snapping import Snapper, SnapResult

SNAP_DEGREES = 15.0


@dataclass
class _PenNode:
    pos: Point
    handle_in: Point | None = None
    handle_out: Point | None = None
    type: NodeType = NodeType.CORNER


def _snap_angle(origin: Point, p: Point) -> Point:
    """``p`` rotated around ``origin`` to the nearest multiple of 15°."""
    v = p - origin
    length = v.length()
    if length < 1e-12:
        return p
    angle = round(math.atan2(v.y, v.x) / math.radians(SNAP_DEGREES)) * math.radians(SNAP_DEGREES)
    return Point(origin.x + length * math.cos(angle), origin.y + length * math.sin(angle))


def _segment(a: _PenNode, b: _PenNode) -> Segment:
    if a.handle_out is None and b.handle_in is None:
        return Line(a.pos, b.pos)
    return Cubic(a.pos, a.handle_out or a.pos, b.handle_in or b.pos, b.pos)


class PenTool(Tool):
    name = "pen"
    label = "Pen"
    shortcut = "B"
    cursor = "cross"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._nodes: list[_PenNode] = []
        self._dragging: _PenNode | None = None  # node whose handles follow the pointer
        self._press_pos: Point | None = None
        self._closing = False
        self._hover: Point | None = None
        self._snap: SnapResult | None = None

    @property
    def drawing(self) -> bool:
        return bool(self._nodes)

    def context_click(self, event: PointerEvent) -> None:
        if not self.drawing:
            super().context_click(event)

    # --- events -------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        pos = event.pos
        radius = HANDLE_RADIUS_PX * event.pixel_size
        if self._nodes:
            if len(self._nodes) >= 2 and pos.distance_to(self._nodes[0].pos) <= radius:
                self._closing = True
                self._dragging = self._nodes[0]
                self._press_pos = self._nodes[0].pos
                return
            if pos.distance_to(self._nodes[-1].pos) <= radius:
                self.finish()
                return
            if event.modifiers.shift:
                pos = _snap_angle(self._nodes[-1].pos, pos)
        if not event.modifiers.shift:
            self._snap = Snapper(self.session).snap_point(pos, event.pixel_size)
            if self._snap is not None:
                pos = self._snap.point
        node = _PenNode(pos)
        self._nodes.append(node)
        self._dragging = node
        self._press_pos = pos
        self.ctx.request_redraw()

    def move(self, event: PointerEvent) -> None:
        self._hover = event.pos
        node, origin = self._dragging, self._press_pos
        if node is None or origin is None:
            self.ctx.request_redraw()
            return
        if node.handle_out is None and origin.distance_to(event.pos) <= (
            DRAG_TOLERANCE_PX * event.pixel_size
        ):
            return
        target = _snap_angle(node.pos, event.pos) if event.modifiers.shift else event.pos
        node.handle_out = target
        node.handle_in = Point(2 * node.pos.x - target.x, 2 * node.pos.y - target.y)
        node.type = NodeType.SYMMETRIC
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        self._snap = None
        self._dragging = None
        self._press_pos = None
        if self._closing:
            self._closing = False
            self.finish(closed=True)

    def key_press(self, event: KeyEvent) -> bool:
        if event.key in ("Enter", "Escape"):
            if not self._nodes:
                if event.key == "Escape":
                    self.session.selection.clear()
                    return True
                return False
            self.finish()
            return True
        if event.key in ("Backspace", "Delete") and self._nodes:
            self._nodes.pop()
            self._dragging = None
            self.ctx.request_redraw()
            return True
        return False

    def wants_key(self, event: KeyEvent) -> bool:
        return self.drawing and event.key in ("Enter", "Escape", "Backspace", "Delete")

    def cancel(self) -> None:
        """Discard the path in progress."""
        self._reset()

    def deactivate(self) -> None:
        # Like Inkscape, switching tools keeps what was drawn.
        self.finish()

    # --- building -------------------------------------------------------------

    def path_data(self, closed: bool = False) -> PathData:
        """Path in progress (document coordinates)."""
        if not self._nodes:
            return PathData()
        nodes = self._nodes
        segments = [_segment(a, b) for a, b in itertools.pairwise(nodes)]
        if closed:
            segments.append(_segment(nodes[-1], nodes[0]))
        types = [n.type for n in nodes]
        if not closed:
            # Open ends have a single handle: keep them as corners.
            types[0] = types[-1] = NodeType.CORNER
        sp = Subpath(nodes[0].pos, tuple(segments), closed, tuple(types))
        return PathData((sp,))

    def finish(self, closed: bool = False) -> None:
        """Insert the path into the current layer (needs at least one segment)."""
        if len(self._nodes) >= 2:
            layer = self.session.selection.current_layer()
            data = self.path_data(closed).transformed(layer.world_transform().inverted())
            path = Path(data=data, style=self.session.settings.drawn_path_style(closed))
            self.ctx.execute(InsertNode(layer.id, len(layer.children), path, "Draw path"))
            self.session.selection.set([path.id])
        self._reset()

    def _reset(self) -> None:
        self._nodes = []
        self._dragging = None
        self._press_pos = None
        self._closing = False
        self.ctx.request_redraw()

    # --- feedback -------------------------------------------------------------

    def overlays(self, pixel_size: float) -> list[Overlay]:
        if not self._nodes:
            box = geometry.nodes_bbox(self.session.selection.nodes())
            return [OverlayBox(box)] if box is not None else []
        result: list[Overlay] = [OverlayPath(self.path_data())]
        if self._snap is not None:
            result.append(OverlaySnap(self._snap.point, self._snap.kind.value))
        last = self._nodes[-1]
        if self._dragging is None and self._hover is not None:
            # Rubber segment from the last node to the pointer.
            rubber = _segment(last, _PenNode(self._hover))
            result.append(OverlayPath(PathData((Subpath(last.pos, (rubber,)),)), dashed=True))
        for node in (self._nodes[-1], self._dragging):
            if node is None:
                continue
            for h in (node.handle_in, node.handle_out):
                if h is not None:
                    result.append(OverlayLine(node.pos, h))
                    result.append(OverlayHandle(h, HandleKind.CONTROL))
        for i, node in enumerate(self._nodes):
            hot = i == 0 and len(self._nodes) >= 2 and self._hover is not None
            hot = hot and self._hover.distance_to(node.pos) <= HANDLE_RADIUS_PX * pixel_size
            result.append(OverlayHandle(node.pos, HandleKind.NODE, hot=hot))
        return result
