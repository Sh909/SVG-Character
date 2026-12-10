"""Gradient tool: create and edit fill gradients on the canvas (Inkscape's G tool).

- Drag with objects selected: new linear gradient from the drag start to its
  end (stops: current color → transparent, or the existing gradient's stops).
- Linear gradients show start (square), end (circle) and middle stops
  (diamonds) on their line; radial ones show center (square), radius (circle)
  and focus (diamond). Drag any of them; Shift snaps directions to 15°, and
  Shift+drag on a radial center moves only the focus.
- Double-click the gradient line to add a stop. Click any stop, also those at the
  ends, to select it: the palette then colours it. Double-click a stop to choose its
  colour; Delete removes the selected stop if at least two would remain. Handles
  are filled with their stop's colour. Click an object to select it, click empty
  space to deselect.

Handle positions are computed in document space through
``element.world_transform() @ gradient.transform``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from enum import Enum, auto

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.elements import Element
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.i18n import N_
from chareditor.core.style import (
    BLACK,
    Gradient,
    GradientStop,
    LinearGradient,
    RadialGradient,
    paint_color,
)
from chareditor.render import geometry
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    HANDLE_RADIUS_PX,
    KeyEvent,
    NodeShape,
    Overlay,
    OverlayBox,
    OverlayLine,
    OverlayNode,
    PointerEvent,
    Tool,
    ToolContext,
)

MERGE_KEY = "gradient-edit"
LINE_TOLERANCE_PX = 4.0
STATUS = N_(
    "Drag across an object to make a gradient; double-click its line to add a stop; click a "
    "stop, then the palette, to colour it; double-click a stop to choose its colour"
)
SNAP_DEGREES = 15.0


class _Part(Enum):
    START = auto()  # linear start / radial center
    END = auto()  # linear end / radial radius
    FOCUS = auto()
    STOP = auto()  # middle stop (index in ``stops``)


@dataclass(frozen=True, slots=True)
class _Handle:
    element_id: str
    part: _Part
    pos: Point  # document coordinates
    stop: int = -1


def _snap(origin: Point, p: Point) -> Point:
    v = p - origin
    length = v.length()
    if length < 1e-12:
        return p
    step = math.radians(SNAP_DEGREES)
    angle = round(math.atan2(v.y, v.x) / step) * step
    return Point(origin.x + length * math.cos(angle), origin.y + length * math.sin(angle))


def _axis(g: Gradient) -> tuple[Point, Point]:
    """Gradient-space segment along which stops are placed."""
    if isinstance(g, LinearGradient):
        return g.start, g.end
    return g.center, Point(g.cx + g.r, g.cy)


def _project(p: Point, a: Point, b: Point) -> float:
    d = b - a
    n2 = d.x * d.x + d.y * d.y
    return 0.0 if n2 < 1e-24 else ((p.x - a.x) * d.x + (p.y - a.y) * d.y) / n2


class GradientTool(Tool):
    name = "gradient"
    label = "Gradient"
    shortcut = "G"
    cursor = "cross"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._press: PointerEvent | None = None
        self._handle: _Handle | None = None
        self._start_gradient: Gradient | None = None
        self._dragging = False
        self._creating = False

    def activate(self) -> None:
        self.ctx.set_status(STATUS)

    def deactivate(self) -> None:
        self.session.select_stop(None)

    # --- model ----------------------------------------------------------------

    def elements(self) -> list[Element]:
        result: list[Element] = []
        for node in self.session.selection.nodes():
            for n in node.walk():
                if isinstance(n, Element) and not n.is_effectively_locked() and n not in result:
                    result.append(n)
        return result

    @staticmethod
    def _gradient(element: Element) -> Gradient | None:
        fill = element.style.fill
        return fill if isinstance(fill, LinearGradient | RadialGradient) else None

    @staticmethod
    def _to_doc(element: Element, g: Gradient) -> Transform:
        return element.world_transform() @ g.transform

    def _element(self, element_id: str) -> Element:
        node = self.session.document.get(element_id)
        assert isinstance(node, Element)
        return node

    def handles(self) -> list[_Handle]:
        result: list[_Handle] = []
        for e in self.elements():
            g = self._gradient(e)
            if g is None:
                continue
            m = self._to_doc(e, g)
            a, b = _axis(g)
            result.append(_Handle(e.id, _Part.START, m.map(a)))
            result.append(_Handle(e.id, _Part.END, m.map(b)))
            if isinstance(g, RadialGradient):
                result.append(_Handle(e.id, _Part.FOCUS, m.map(g.focus)))
            for i, stop in enumerate(g.stops):
                if 0 < stop.offset < 1:
                    pos = Point(a.x + (b.x - a.x) * stop.offset, a.y + (b.y - a.y) * stop.offset)
                    result.append(_Handle(e.id, _Part.STOP, m.map(pos), i))
        return result

    def _stop_of(self, handle: _Handle) -> int | None:
        """Index of the stop ``handle`` stands for, if any: the end handles show a stop
        when one is right at that end."""
        if handle.part == _Part.STOP:
            return handle.stop
        g = self._gradient(self._element(handle.element_id))
        if g is None or handle.part == _Part.FOCUS:
            return None
        at_end = (
            (lambda s: s.offset <= 0) if handle.part == _Part.START else (lambda s: s.offset >= 1)
        )
        return next((i for i, stop in enumerate(g.stops) if at_end(stop)), None)

    def _handle_at(self, pos: Point, pixel_size: float, shift: bool) -> _Handle | None:
        radius = HANDLE_RADIUS_PX * pixel_size
        hits = [h for h in self.handles() if h.pos.distance_to(pos) <= radius]
        if not hits:
            return None
        # Focus and center often coincide: Shift picks the focus, otherwise the center.
        hits.sort(key=lambda h: (h.part == _Part.FOCUS) != shift)
        return hits[0]

    def _line_at(self, pos: Point, pixel_size: float) -> tuple[Element, float] | None:
        """Element whose gradient axis passes near ``pos`` and the offset there."""
        for e in self.elements():
            g = self._gradient(e)
            if g is None:
                continue
            m = self._to_doc(e, g)
            a, b = (m.map(p) for p in _axis(g))
            t = min(1.0, max(0.0, _project(pos, a, b)))
            near = Point(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t)
            if near.distance_to(pos) <= LINE_TOLERANCE_PX * pixel_size:
                return e, t
        return None

    # --- events -------------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        self._press = event
        self._dragging = False
        self._creating = False
        self._handle = self._handle_at(event.pos, event.pixel_size, event.modifiers.shift)
        if self._handle is not None:
            element = self._element(self._handle.element_id)
            self._start_gradient = self._gradient(element)
            stop = self._stop_of(self._handle)
            self.session.select_stop(None if stop is None else (element.id, stop))
            if event.double_click and stop is not None:
                self._press = self._handle = None
                self._ask_stop_color(element, stop)
            return
        if event.double_click:
            hit = self._line_at(event.pos, event.pixel_size)
            if hit is not None:
                self._add_stop(*hit)
                self._press = None

    def move(self, event: PointerEvent) -> None:
        press = self._press
        if press is None:
            return
        if not self._dragging:
            if press.pos.distance_to(event.pos) <= DRAG_TOLERANCE_PX * event.pixel_size:
                return
            self._dragging = True
            self._creating = self._handle is None and bool(self.elements())
        if self._handle is not None:
            self._drag_handle(self._handle, event)
        elif self._creating:
            self._create(press.pos, event.pos, event.modifiers.shift)
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        press = self._press
        if self._dragging:
            self.session.history.end_merge()
        elif press is not None and self._handle is None:
            self._click(press)
        self._press = None
        self._handle = None
        self._dragging = False
        self._creating = False
        self.ctx.request_redraw()

    def cancel(self) -> None:
        if self._dragging:
            self.session.history.end_merge()
        self._press = None
        self._handle = None
        self._dragging = False
        self.ctx.request_redraw()

    def _click(self, press: PointerEvent) -> None:
        element = geometry.hit_test(
            self.session.document, press.pos, DRAG_TOLERANCE_PX * press.pixel_size
        )
        self.session.select_stop(None)
        if element is None:
            self.session.selection.clear()
            return
        target = geometry.selectable_ancestor(element)
        if press.modifiers.shift:
            self.session.selection.add([target.id])
        else:
            self.session.selection.set([target.id])

    # --- edits ------------------------------------------------------------------------

    def _set_fill(self, fills: dict[str, Gradient], label: str, merge: bool) -> None:
        key = MERGE_KEY if merge else None
        cmds: list[Command] = []
        for element_id, g in fills.items():
            e = self._element(element_id)
            cmds.append(SetProperties(e.id, {"style": replace(e.style, fill=g)}, label, key))
        if cmds:
            self.ctx.execute(CompoundCommand(cmds, label, key))

    def _create(self, start: Point, end: Point, snap: bool) -> None:
        if snap:
            end = _snap(start, end)
        fills: dict[str, Gradient] = {}
        for e in self.elements():
            local = e.world_transform().inverted()
            a, b = local.map(start), local.map(end)
            existing = self._gradient(e)
            if existing is not None:
                stops = existing.stops
            else:
                default_fill = self.session.settings.default_style.fill
                base = paint_color(e.style.fill) or paint_color(default_fill) or BLACK
                stops = (GradientStop(0.0, base), GradientStop(1.0, base.with_alpha(0)))
            fills[e.id] = LinearGradient(stops=stops, x1=a.x, y1=a.y, x2=b.x, y2=b.y)
        self._set_fill(fills, "Create gradient", merge=True)

    def _drag_handle(self, handle: _Handle, event: PointerEvent) -> None:
        g = self._start_gradient
        if g is None:
            return
        e = self._element(handle.element_id)
        m = self._to_doc(e, g)
        pos = event.pos
        a, b = (m.map(p) for p in _axis(g))
        if event.modifiers.shift and handle.part in (_Part.START, _Part.END):
            pos = _snap(b if handle.part == _Part.START else a, pos)
        local = m.inverted().map(pos)
        new: Gradient
        if handle.part == _Part.STOP:
            t = min(1.0, max(0.0, _project(pos, a, b)))
            stops = list(g.stops)
            stops[handle.stop] = replace(stops[handle.stop], offset=t)
            new = g.with_stops(tuple(stops))
        elif isinstance(g, LinearGradient):
            if handle.part == _Part.START:
                new = replace(g, x1=local.x, y1=local.y)
            else:
                new = replace(g, x2=local.x, y2=local.y)
        elif handle.part == _Part.START:
            d = local - g.center
            new = replace(g, cx=local.x, cy=local.y, fx=g.fx + d.x, fy=g.fy + d.y)
        elif handle.part == _Part.END:
            new = replace(g, r=max(1e-6, local.distance_to(g.center)))
        else:
            new = replace(g, fx=local.x, fy=local.y)
        self._set_fill({e.id: new}, "Move gradient handle", merge=True)

    def _add_stop(self, element: Element, offset: float) -> None:
        g = self._gradient(element)
        if g is None:
            return
        stop = GradientStop(offset, g.color_at(offset))
        self._set_fill({element.id: g.with_stops((*g.stops, stop))}, "Add gradient stop", False)
        self.session.select_stop((element.id, len(g.stops)))

    def _ask_stop_color(self, element: Element, index: int) -> None:
        g = self._gradient(element)
        if g is None:
            return
        color = self.ctx.ask_color(g.stops[index].color)
        if color is not None:
            stops = list(g.stops)
            stops[index] = replace(stops[index], color=color)
            self._set_fill({element.id: g.with_stops(tuple(stops))}, "Change stop color", False)
        self.ctx.request_redraw()

    def delete_selected_stop(self) -> bool:
        if self.session.selected_stop is None:
            return False
        element_id, index = self.session.selected_stop
        node = self.session.document.find(element_id)
        g = self._gradient(node) if isinstance(node, Element) else None
        if g is None or len(g.stops) <= 2 or index >= len(g.stops):
            return False
        stops = g.stops[:index] + g.stops[index + 1 :]
        self._set_fill({element_id: g.with_stops(stops)}, "Delete gradient stop", False)
        self.session.select_stop(None)
        return True

    # --- keys ----------------------------------------------------------------------------

    def wants_key(self, event: KeyEvent) -> bool:
        return event.key in ("Delete", "Backspace") and self.session.selected_stop is not None

    def key_press(self, event: KeyEvent) -> bool:
        if event.key in ("Delete", "Backspace") and self.session.selected_stop is not None:
            self.delete_selected_stop()
            return True
        if event.key == "Escape":
            if self.session.selected_stop is not None:
                self.session.select_stop(None)
            else:
                self.session.selection.clear()
            self.ctx.request_redraw()
            return True
        return False

    # --- feedback --------------------------------------------------------------------------

    def overlays(self, pixel_size: float) -> list[Overlay]:
        result: list[Overlay] = []
        box: BBox | None = geometry.nodes_bbox(self.session.selection.nodes())
        if box is not None:
            result.append(OverlayBox(box))
        handles = self.handles()
        by_element: dict[str, dict[_Part, Point]] = {}
        for h in handles:
            by_element.setdefault(h.element_id, {})[h.part] = h.pos
        for parts in by_element.values():
            result.append(OverlayLine(parts[_Part.START], parts[_Part.END]))
        shapes = {
            _Part.START: NodeShape.SQUARE,
            _Part.END: NodeShape.CIRCLE,
            _Part.FOCUS: NodeShape.DIAMOND,
            _Part.STOP: NodeShape.DIAMOND,
        }
        for h in handles:
            g = self._gradient(self._element(h.element_id))
            stop = self._stop_of(h)
            selected = stop is not None and self.session.selected_stop == (h.element_id, stop)
            color = g.stops[stop].color if g is not None and stop is not None else None
            result.append(OverlayNode(h.pos, shapes[h.part], selected, color=color))
        return result
