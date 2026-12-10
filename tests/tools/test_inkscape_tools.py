import math

import pytest

from chareditor.core.elements import Rect, Spiral
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.style import Color, Style
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    OverlayLabel,
    OverlayRubberBand,
    OverlayTick,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.dropper_tool import DropperTool
from chareditor.tools.measure_tool import MeasureTool
from chareditor.tools.spiral_tool import SpiralTool
from chareditor.tools.zoom_tool import ZOOM_STEP, ZoomTool

SHIFT = Modifiers(shift=True)
ALT = Modifiers(alt=True)


def ev(x, y, mods=NO_MODIFIERS, button=MouseButton.LEFT):
    return PointerEvent(Point(x, y), button, mods)


def drag(tool, start, end, mods=NO_MODIFIERS, steps=4):
    tool.press(ev(*start, mods))
    for i in range(1, steps + 1):
        t = i / steps
        tool.move(ev(start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t, mods))
    tool.release(ev(*end, mods))


@pytest.fixture
def no_snap(session):
    session.settings.snap.enabled = False
    return session


RED = Color(200, 0, 0)


def add_rect(session, color=RED, **kw):
    rect = Rect(**({"x": 20, "y": 20, "width": 60, "height": 60} | kw))
    rect.style = Style(fill=color, stroke=None)
    session.document.layers()[0].append(rect)
    return rect


# --- zoom ---------------------------------------------------------------------


class ZoomRecorder:
    def __init__(self):
        self.calls = []

    def context(self, session):
        return ToolContext(
            session,
            zoom_at=lambda pos, factor: self.calls.append(("at", pos, factor)),
            zoom_to=lambda box: self.calls.append(("to", box)),
        )


def test_zoom_click_zooms_in_and_shift_click_out(session):
    rec = ZoomRecorder()
    tool = ZoomTool(rec.context(session))
    tool.press(ev(10, 20))
    tool.release(ev(10, 20))
    tool.press(ev(10, 20, SHIFT))
    tool.release(ev(10, 20, SHIFT))
    tool.context_click(ev(5, 5, button=MouseButton.RIGHT))
    assert rec.calls == [
        ("at", Point(10, 20), ZOOM_STEP),
        ("at", Point(10, 20), 1 / ZOOM_STEP),
        ("at", Point(5, 5), 1 / ZOOM_STEP),
    ]


def test_zoom_drag_zooms_to_rectangle_with_rubber_band(session):
    rec = ZoomRecorder()
    tool = ZoomTool(rec.context(session))
    tool.press(ev(50, 40))
    tool.move(ev(10, 10))
    assert isinstance(tool.overlays(1.0)[0], OverlayRubberBand)
    tool.release(ev(10, 10))
    assert rec.calls == [("to", BBox(10, 10, 40, 30))]
    assert tool.overlays(1.0) == []


def test_zoom_escape_cancels_rectangle(session):
    rec = ZoomRecorder()
    tool = ZoomTool(rec.context(session))
    tool.press(ev(0, 0))
    tool.move(ev(30, 30))
    assert tool.key_press(KeyEvent("Escape"))
    tool.release(ev(30, 30))
    assert rec.calls == []


# --- spiral -------------------------------------------------------------------


def test_spiral_tool_outer_end_follows_pointer(no_snap):
    session = no_snap
    session.settings.shapes.spiral_revolutions = 2.0
    drag(SpiralTool(ToolContext(session)), (100, 100), (100, 150))
    (s,) = session.document.layers()[0].children
    assert isinstance(s, Spiral)
    assert (s.cx, s.cy, s.radius, s.revolutions) == (100, 100, 50, 2.0)
    assert s.point_at(1.0).distance_to((100, 150)) < 1e-9
    assert session.selection.ids == [s.id]
    session.history.undo()
    assert session.document.layers()[0].children == []


def test_spiral_tool_shift_snaps_angle(no_snap):
    session = no_snap
    drag(SpiralTool(ToolContext(session)), (0, 0), (100, 8), SHIFT)
    (s,) = session.document.layers()[0].children
    end = s.point_at(1.0)
    assert abs(end.y) < 1e-6 and end.x > 0


# --- dropper ------------------------------------------------------------------


def test_dropper_click_sets_fill_of_selection(session):
    source = add_rect(session, Color(10, 120, 200))
    target = add_rect(session, Color(0, 0, 0), x=120, y=120, width=20, height=20)
    session.selection.set([target.id])
    tool = DropperTool(ToolContext(session))
    tool.press(ev(50, 50))
    tool.release(ev(50, 50))
    assert target.style.fill == Color(10, 120, 200)
    assert source.style.fill == Color(10, 120, 200)
    session.history.undo()
    assert target.style.fill == Color(0, 0, 0)


def test_dropper_shift_sets_stroke_and_alt_inverts(session):
    add_rect(session, Color(10, 120, 200))
    target = add_rect(session, Color(0, 0, 0), x=120, y=120, width=20, height=20)
    session.selection.set([target.id])
    tool = DropperTool(ToolContext(session))
    tool.press(ev(50, 50, SHIFT))
    tool.release(ev(50, 50, SHIFT))
    assert target.style.stroke == Color(10, 120, 200)
    tool.press(ev(50, 50, ALT))
    tool.release(ev(50, 50, ALT))
    assert target.style.fill == Color(245, 135, 55)


def test_dropper_drag_averages_area_over_white_page(session):
    add_rect(session, Color(0, 0, 0), x=0, y=0, width=50, height=100)
    tool = DropperTool(ToolContext(session))
    color = tool.pick(Point(50, 50), 20, 1.0)
    assert all(abs(v - 128) < 12 for v in (color.r, color.g, color.b))


def test_dropper_without_selection_sets_default_style(session):
    add_rect(session, Color(10, 120, 200))
    tool = DropperTool(ToolContext(session))
    tool.press(ev(50, 50))
    tool.release(ev(50, 50))
    assert session.settings.default_style.fill == Color(10, 120, 200)


# --- measure ------------------------------------------------------------------


def test_measure_length_angle_and_crossings(no_snap):
    session = no_snap
    add_rect(session, x=20, y=0, width=60, height=100)
    tool = MeasureTool(ToolContext(session))
    drag(tool, (0, 50), (100, 50))
    assert tool.length() == pytest.approx(100)
    assert tool.angle() == pytest.approx(0)
    assert tool.crossings() == [pytest.approx(0.2), pytest.approx(0.8)]
    overlays = tool.overlays(1.0)
    assert sum(isinstance(o, OverlayTick) for o in overlays) == 2
    labels = [o.text for o in overlays if isinstance(o, OverlayLabel)]
    assert "100.00 px" in labels and "60.00" in labels and "0.00°" in labels
    # The measurement stays after release; Esc clears it.
    tool.key_press(KeyEvent("Escape"))
    assert tool.overlays(1.0) == []


def test_measure_angle_is_counterclockwise_and_shift_snaps(no_snap):
    tool = MeasureTool(ToolContext(no_snap))
    drag(tool, (0, 0), (100, -100))
    assert tool.angle() == pytest.approx(45)
    drag(tool, (0, 0), (100, 8), SHIFT)
    assert tool.angle() == pytest.approx(0)
    assert tool.length() == pytest.approx(math.hypot(100, 8))
