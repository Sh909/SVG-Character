import math

import pytest

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.elements import Path
from chareditor.core.geometry.path import NodeType
from chareditor.core.geometry.transform import Point
from chareditor.core.svg.path_data import parse_path_data
from chareditor.tools.base import KeyEvent, MouseButton, OverlayPath, PointerEvent, ToolContext
from chareditor.tools.pencil_tool import PencilTool


def ev(x, y, button=MouseButton.LEFT, pixel_size=1.0):
    return PointerEvent(Point(x, y), button, pixel_size=pixel_size)


def stroke(tool, points, pixel_size=1.0):
    tool.press(ev(*points[0], pixel_size=pixel_size))
    for p in points[1:]:
        tool.move(ev(*p, pixel_size=pixel_size))
    tool.release(ev(*points[-1], pixel_size=pixel_size))


def arc_points(n=60, radius=50.0, start=0.0, end=math.pi):
    return [
        (100 + radius * math.cos(start + (end - start) * i / n),
         100 + radius * math.sin(start + (end - start) * i / n))
        for i in range(n + 1)
    ]  # fmt: skip


def paths(session):
    return [c for c in session.document.layers()[0].children if isinstance(c, Path)]


def test_stroke_is_fitted_with_few_smooth_cubics(session):
    tool = PencilTool(ToolContext(session))
    stroke(tool, arc_points())
    (path,) = paths(session)
    (sp,) = path.data.subpaths
    assert not sp.closed
    assert 1 <= len(sp.segments) <= 4
    assert sp.node_types[0] == NodeType.CORNER and sp.node_types[-1] == NodeType.CORNER
    assert all(t == NodeType.SMOOTH for t in sp.node_types[1:-1])
    for seg in sp.segments:
        assert seg.point_at(0.5).distance_to((100, 100)) == pytest.approx(50, abs=4)
    assert path.style.fill is None  # open freehand paths are not filled
    assert session.selection.ids == [path.id]
    session.history.undo()
    assert paths(session) == []


def test_release_near_start_closes(session):
    tool = PencilTool(ToolContext(session))
    stroke(tool, [*arc_points(80, end=2 * math.pi - 0.05)])
    (path,) = paths(session)
    sp = path.data.subpaths[0]
    assert sp.closed
    assert path.style.fill is not None


def test_click_without_drag_draws_nothing(session):
    tool = PencilTool(ToolContext(session))
    stroke(tool, [(10, 10), (11, 10)])
    assert paths(session) == []


def test_tolerance_scales_with_zoom(session):
    tool = PencilTool(ToolContext(session))
    wobbly = [(x, 100 + 3 * math.sin(x / 4)) for x in range(0, 200, 2)]
    stroke(tool, wobbly, pixel_size=1.0)
    session.selection.clear()  # otherwise the second stroke continues the first one
    stroke(tool, wobbly, pixel_size=10.0)  # zoomed out: wobbles below the tolerance
    detailed, coarse = paths(session)
    assert len(detailed.data.subpaths[0].segments) > len(coarse.data.subpaths[0].segments)


def test_overlay_while_drawing_and_escape_cancels(session):
    tool = PencilTool(ToolContext(session))
    tool.press(ev(0, 0))
    for x in range(5, 50, 5):
        tool.move(ev(x, x))
    assert any(isinstance(o, OverlayPath) for o in tool.overlays(1.0))
    assert tool.wants_key(KeyEvent("Escape"))
    tool.key_press(KeyEvent("Escape"))
    tool.release(ev(50, 50))
    assert paths(session) == []


def test_starting_on_end_node_continues_path(session):
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, Path(id="p", data=parse_path_data("M 0,0 L 50,0"))))
    session.selection.set(["p"])
    tool = PencilTool(ToolContext(session))
    stroke(tool, [(50, 1), *[(50 + i, i * 2) for i in range(1, 30)]])
    assert len(paths(session)) == 1
    sp = session.document.get("p").data.subpaths[0]
    assert sp.start == Point(0, 0)
    assert sp.segments[1].start == Point(50, 0)
    assert sp.node_count == len(sp.node_types)
    session.history.undo()
    assert len(session.document.get("p").data.subpaths[0].segments) == 1


def test_stroke_between_both_ends_closes_subpath(session):
    layer = session.document.layers()[0]
    data = parse_path_data("M 0,0 L 50,0 L 50,50")
    session.execute(InsertNode(layer.id, 0, Path(id="p", data=data)))
    session.selection.set(["p"])
    tool = PencilTool(ToolContext(session))
    # From the start (0,0) around to the end (50,50).
    pts = [
        (0, 0),
        *[(-i, i * 2) for i in range(1, 15)],
        *[(i * 4 - 14, 28 + i) for i in range(1, 16)],
    ]
    pts.append((50, 50))
    stroke(tool, pts)
    sp = session.document.get("p").data.subpaths[0]
    assert sp.closed
    assert sp.node_count == len(sp.node_types)
