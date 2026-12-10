import pytest

from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.elements import Path
from chareditor.core.geometry.bezier import Cubic, Line
from chareditor.core.geometry.path import NodeType
from chareditor.core.geometry.transform import Point, Transform
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    OverlayPath,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.pen_tool import PenTool

SHIFT = Modifiers(shift=True)


def ev(x, y, mods=NO_MODIFIERS, button=MouseButton.LEFT):
    return PointerEvent(Point(x, y), button, mods)


def click(tool, x, y, mods=NO_MODIFIERS):
    tool.press(ev(x, y, mods))
    tool.release(ev(x, y, mods))


def drag(tool, start, end, mods=NO_MODIFIERS):
    tool.press(ev(*start, mods))
    tool.move(ev((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, mods))
    tool.move(ev(*end, mods))
    tool.release(ev(*end, mods))


def paths(session):
    return [c for c in session.document.layers()[0].children if isinstance(c, Path)]


def test_clicks_make_corner_polyline_finished_with_enter(session):
    tool = PenTool(ToolContext(session))
    click(tool, 0, 0)
    click(tool, 10, 0)
    click(tool, 10, 10)
    assert paths(session) == []  # nothing in the document while drawing
    assert tool.key_press(KeyEvent("Enter"))
    (path,) = paths(session)
    (sp,) = path.data.subpaths
    assert not sp.closed
    assert sp.nodes() == [Point(0, 0), Point(10, 0), Point(10, 10)]
    assert all(isinstance(s, Line) for s in sp.segments)
    assert session.selection.ids == [path.id]
    assert not tool.drawing
    session.history.undo()
    assert paths(session) == []


def test_drag_creates_symmetric_node(session):
    tool = PenTool(ToolContext(session))
    click(tool, 0, 0)
    drag(tool, (20, 0), (30, 10))
    click(tool, 40, 0)
    tool.key_press(KeyEvent("Escape"))
    (sp,) = paths(session)[0].data.subpaths
    first, second = sp.segments
    assert isinstance(first, Cubic) and isinstance(second, Cubic)
    assert first.p2 == Point(10, -10)  # mirrored incoming handle
    assert second.p1 == Point(30, 10)
    assert sp.node_types == (NodeType.CORNER, NodeType.SYMMETRIC, NodeType.CORNER)


def test_click_on_first_node_closes(session):
    tool = PenTool(ToolContext(session))
    for x, y in ((0, 0), (10, 0), (10, 10)):
        click(tool, x, y)
    click(tool, 0.5, 0.5)  # within the handle radius of the first node
    (sp,) = paths(session)[0].data.subpaths
    assert sp.closed
    assert sp.node_count == 3
    assert sp.segments[-1] == Line(Point(10, 10), Point(0, 0))


def test_click_on_last_node_finishes(session):
    tool = PenTool(ToolContext(session))
    click(tool, 0, 0)
    click(tool, 10, 0)
    click(tool, 10, 0)  # double click
    assert len(paths(session)) == 1
    assert not tool.drawing


def test_backspace_removes_last_node(session):
    tool = PenTool(ToolContext(session))
    for x in (0, 10, 20):
        click(tool, x, 0)
    assert tool.key_press(KeyEvent("Backspace"))
    tool.key_press(KeyEvent("Enter"))
    assert paths(session)[0].data.subpaths[0].nodes() == [Point(0, 0), Point(10, 0)]


def test_single_node_is_discarded(session):
    tool = PenTool(ToolContext(session))
    click(tool, 0, 0)
    tool.key_press(KeyEvent("Enter"))
    assert paths(session) == []
    assert not tool.drawing


def test_shift_snaps_segment_angle(session):
    tool = PenTool(ToolContext(session))
    click(tool, 0, 0)
    click(tool, 10, 1, SHIFT)
    tool.key_press(KeyEvent("Enter"))
    end = paths(session)[0].data.subpaths[0].end
    assert end.y == pytest.approx(0, abs=1e-9)
    assert end.x == pytest.approx(10.05, abs=0.01)


def test_cancel_discards_and_deactivate_keeps(session):
    tool = PenTool(ToolContext(session))
    click(tool, 0, 0)
    click(tool, 10, 0)
    tool.cancel()
    assert paths(session) == [] and not tool.drawing
    click(tool, 0, 0)
    click(tool, 10, 0)
    tool.deactivate()
    assert len(paths(session)) == 1


def test_overlays_show_path_in_progress_and_rubber_band(session):
    tool = PenTool(ToolContext(session))
    click(tool, 0, 0)
    tool.move(ev(5, 5, button=MouseButton.NONE))
    overlay_paths = [o for o in tool.overlays(1.0) if isinstance(o, OverlayPath)]
    assert len(overlay_paths) == 2
    assert overlay_paths[1].dashed


def test_path_is_stored_in_layer_coordinates(session):
    layer = session.document.layers()[0]
    session.execute(SetProperties(layer.id, {"transform": Transform.translate(100, 0)}))
    tool = PenTool(ToolContext(session))
    click(tool, 100, 0)
    click(tool, 110, 0)
    tool.key_press(KeyEvent("Enter"))
    assert paths(session)[0].data.subpaths[0].nodes() == [Point(0, 0), Point(10, 0)]


def test_open_pen_paths_have_no_fill_closed_ones_do(session):
    tool = PenTool(ToolContext(session))
    click(tool, 0, 0)
    click(tool, 10, 0)
    tool.key_press(KeyEvent("Enter"))
    for x, y in ((50, 50), (60, 50), (60, 60), (50.5, 50.5)):
        click(tool, x, y)
    open_path, closed_path = paths(session)
    assert open_path.style.fill is None
    assert closed_path.style.fill is not None
