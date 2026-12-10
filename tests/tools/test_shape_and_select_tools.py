import pytest

from chareditor.core.elements import Ellipse, Rect, Star
from chareditor.core.geometry.transform import Point
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.ellipse_tool import EllipseTool
from chareditor.tools.polygon_tool import PolygonTool
from chareditor.tools.rect_tool import RectTool
from chareditor.tools.select_tool import HandleMode, SelectTool

SHIFT = Modifiers(shift=True)


def ev(x, y, mods=NO_MODIFIERS, button=MouseButton.LEFT):
    return PointerEvent(Point(x, y), button, mods)


def drag(tool, start, end, mods=NO_MODIFIERS, steps=4):
    tool.press(ev(*start, mods))
    for i in range(1, steps + 1):
        t = i / steps
        tool.move(ev(start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t, mods))
    tool.release(ev(*end, mods))


def layer_children(session):
    return session.document.layers()[0].children


def test_rect_tool_creates_selected_rect_in_one_undo_step(session):
    tool = RectTool(ToolContext(session))
    drag(tool, (10, 20), (50, 40))
    (rect,) = layer_children(session)
    assert isinstance(rect, Rect)
    assert (rect.x, rect.y, rect.width, rect.height) == (10, 20, 40, 20)
    assert session.selection.ids == [rect.id]
    session.history.undo()
    assert layer_children(session) == []
    assert not session.history.can_undo()


def test_rect_tool_shift_makes_square(session):
    drag(RectTool(ToolContext(session)), (10, 10), (50, 20), SHIFT)
    rect = layer_children(session)[0]
    assert rect.width == rect.height == 40


def test_click_without_drag_creates_nothing(session):
    tool = RectTool(ToolContext(session))
    tool.press(ev(10, 10))
    tool.release(ev(10, 10))
    assert layer_children(session) == []


def test_ellipse_tool(session):
    drag(EllipseTool(ToolContext(session)), (0, 0), (40, 20))
    e = layer_children(session)[0]
    assert isinstance(e, Ellipse)
    assert (e.cx, e.cy, e.rx, e.ry) == (20, 10, 20, 10)


def test_polygon_tool_shift_snaps_angle(session):
    drag(PolygonTool(ToolContext(session)), (50, 50), (90, 53), SHIFT)
    s = layer_children(session)[0]
    assert isinstance(s, Star)
    assert s.angle == pytest.approx(0)
    assert s.radius == pytest.approx((40**2 + 3**2) ** 0.5)


def test_escape_cancels_shape_in_progress(session):
    tool = RectTool(ToolContext(session))
    tool.press(ev(0, 0))
    tool.move(ev(30, 30))
    assert len(layer_children(session)) == 1
    tool.key_press(KeyEvent("Escape"))
    assert layer_children(session) == []


@pytest.fixture
def two_rects(session):
    tool = RectTool(ToolContext(session))
    drag(tool, (10, 10), (30, 30))
    drag(tool, (100, 100), (120, 120))
    session.selection.clear()
    session.history.clear()
    return layer_children(session)


def test_click_selects_and_shift_click_adds(session, two_rects):
    a, b = two_rects
    tool = SelectTool(ToolContext(session))
    tool.press(ev(20, 20))
    tool.release(ev(20, 20))
    assert session.selection.ids == [a.id]
    tool.press(ev(110, 110, SHIFT))
    tool.release(ev(110, 110, SHIFT))
    assert session.selection.ids == [a.id, b.id]
    tool.press(ev(150, 10))
    tool.release(ev(150, 10))
    assert session.selection.is_empty()


def test_rubber_band_selects_enclosed(session, two_rects):
    a, _ = two_rects
    drag(SelectTool(ToolContext(session)), (0, 0), (50, 50))
    assert session.selection.ids == [a.id]


def test_drag_moves_selection_as_one_undo_step(session, two_rects):
    a, _ = two_rects
    drag(SelectTool(ToolContext(session)), (20, 20), (50, 30), steps=6)
    assert (a.x, a.y) == (pytest.approx(40), pytest.approx(20))
    session.history.undo()
    assert (a.x, a.y) == (pytest.approx(10), pytest.approx(10))
    assert not session.history.can_undo()


def test_click_on_selected_toggles_rotate_mode(session, two_rects):
    tool = SelectTool(ToolContext(session))
    for _ in range(2):
        tool.press(ev(20, 20))
        tool.release(ev(20, 20))
    assert tool.handle_mode == HandleMode.ROTATE


def test_scale_handle_with_shift_keeps_proportions(session, two_rects):
    a, _ = two_rects
    session.selection.set([a.id])
    # Bottom-right corner handle at (30, 30); anchor is the top-left (10, 10).
    drag(SelectTool(ToolContext(session)), (30, 30), (70, 40), SHIFT)
    assert (a.x, a.y) == (pytest.approx(10), pytest.approx(10))
    assert a.width == pytest.approx(60) and a.height == pytest.approx(60)


def test_rotate_handle_snaps_to_15_degrees(session, two_rects):
    a, _ = two_rects
    session.selection.set([a.id])
    tool = SelectTool(ToolContext(session))
    tool.handle_mode = HandleMode.ROTATE
    # Center (20, 20); start at the top-right corner (30, 10) = -45°.
    drag(tool, (30, 10), (31, 21), SHIFT)
    rotation = a.transform.decompose().rotation
    assert rotation % 15 == pytest.approx(0, abs=1e-6) or rotation % 15 == pytest.approx(15)
    assert rotation == pytest.approx(45)
