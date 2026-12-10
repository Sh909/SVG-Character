import pytest

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.style import (
    Color,
    GradientStop,
    LinearGradient,
    RadialGradient,
    Style,
    default_gradient,
)
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    OverlayNode,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.gradient_tool import GradientTool

RED = Color(255, 0, 0)
SHIFT = Modifiers(shift=True)


def ev(x, y, mods=NO_MODIFIERS, double=False):
    return PointerEvent(Point(x, y), MouseButton.LEFT, mods, double_click=double)


def drag(tool, start, end, mods=NO_MODIFIERS):
    tool.press(ev(*start, mods))
    tool.move(ev((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, mods))
    tool.move(ev(*end, mods))
    tool.release(ev(*end, mods))


def add_rect(session, fill=RED, transform=None):
    rect = Rect(id="r", x=0, y=0, width=100, height=50, style=Style(fill=fill))
    if transform is not None:
        rect.transform = transform
    session.execute(InsertNode(session.document.layers()[0].id, 0, rect))
    session.selection.set(["r"])
    return GradientTool(ToolContext(session))


def fill(session):
    return session.document.get("r").style.fill


def test_drag_creates_linear_gradient_in_one_step(session):
    tool = add_rect(session)
    drag(tool, (10, 25), (90, 25))
    g = fill(session)
    assert isinstance(g, LinearGradient)
    assert (g.x1, g.y1, g.x2, g.y2) == (10, 25, 90, 25)
    assert g.stops == (GradientStop(0.0, RED), GradientStop(1.0, RED.with_alpha(0)))
    session.history.undo()
    assert fill(session) == RED


def test_created_gradient_is_in_local_coordinates(session):
    tool = add_rect(session, transform=Transform.translate(100, 0))
    drag(tool, (110, 25), (190, 25))
    g = fill(session)
    assert (g.x1, g.x2) == (10, 90)


def test_shift_snaps_new_gradient_direction(session):
    tool = add_rect(session)
    drag(tool, (10, 10), (90, 13), SHIFT)
    g = fill(session)
    assert g.y2 == pytest.approx(10)


def test_drag_end_handle(session):
    g = default_gradient("linear", BBox(0, 0, 100, 50), RED)
    tool = add_rect(session, fill=g)
    drag(tool, (100, 25), (80, 40))
    new = fill(session)
    assert (new.x2, new.y2) == (80, 40)
    assert (new.x1, new.y1) == (0, 25)


def test_middle_stop_add_drag_and_delete(session):
    g = default_gradient("linear", BBox(0, 0, 100, 50), RED)
    tool = add_rect(session, fill=g)
    tool.press(ev(50, 25, double=True))
    tool.release(ev(50, 25))
    stops = fill(session).stops
    assert len(stops) == 3 and stops[2].offset == pytest.approx(0.5)
    drag(tool, (50, 25), (25, 30))  # drag along the line: projected
    assert fill(session).stops[2].offset == pytest.approx(0.25)
    assert tool.wants_key(KeyEvent("Delete"))
    tool.key_press(KeyEvent("Delete"))
    assert len(fill(session).stops) == 2


def test_radial_center_radius_and_focus(session):
    g = RadialGradient(
        stops=(GradientStop(0, RED), GradientStop(1, RED)), cx=50, cy=25, r=20, fx=50, fy=25
    )
    tool = add_rect(session, fill=g)
    drag(tool, (70, 25), (80, 25))  # radius handle
    assert fill(session).r == pytest.approx(30)
    drag(tool, (50, 25), (60, 30))  # center moves the focus along
    new = fill(session)
    assert (new.cx, new.cy, new.fx, new.fy) == (60, 30, 60, 30)
    drag(tool, (60, 30), (55, 30), SHIFT)  # Shift: focus only
    new = fill(session)
    assert (new.cx, new.fx) == (60, 55)


def test_click_selects_and_overlays_show_handles(session):
    g = default_gradient("linear", BBox(0, 0, 100, 50), RED)
    tool = add_rect(session, fill=g)
    nodes = [o for o in tool.overlays(1.0) if isinstance(o, OverlayNode)]
    assert len(nodes) == 2
    tool.press(ev(150, 150))
    tool.release(ev(150, 150))
    assert session.selection.ids == []
    tool.press(ev(30, 10))
    tool.release(ev(30, 10))
    assert session.selection.ids == ["r"]
