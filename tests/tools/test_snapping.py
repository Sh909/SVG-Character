import pytest

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.elements import Path, Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.svg.path_data import parse_path_data
from chareditor.tools.base import (
    NO_MODIFIERS,
    MouseButton,
    OverlaySnap,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.node_tool import NodeTool
from chareditor.tools.rect_tool import RectTool
from chareditor.tools.select_tool import SelectTool
from chareditor.tools.snapping import SnapKind, Snapper


def ev(x, y, mods=NO_MODIFIERS):
    return PointerEvent(Point(x, y), MouseButton.LEFT, mods)


def add(session, node):
    session.execute(InsertNode(session.document.layers()[0].id, -1, node))
    return node


@pytest.fixture
def scene(session):
    # Page 200x200. A rect far from the page border and a diagonal path.
    add(session, Rect(id="target", x=100, y=100, width=40, height=20, style=_no_stroke()))
    add(session, Path(id="diag", data=parse_path_data("M 20,150 L 60,190")))
    return session


def _no_stroke():
    from chareditor.core.style import Style

    return Style(stroke=None)


def test_snaps_to_nodes_bbox_and_edges(scene):
    snapper = Snapper(scene)
    node = snapper.snap_point(Point(103, 98), 1.0)
    assert node is not None and node.point == Point(100, 100)
    assert node.kind in (SnapKind.NODE, SnapKind.BBOX)
    mid = snapper.snap_point(Point(121, 97), 1.0)  # midpoint of the top edge
    assert mid is not None and mid.point == Point(120, 100) and mid.kind == SnapKind.BBOX
    edge = snapper.snap_point(Point(31, 159), 1.0)  # near the diagonal, away from box points
    assert edge is not None and edge.kind == SnapKind.EDGE
    assert edge.point.x == pytest.approx(30) and edge.point.y == pytest.approx(160)
    # Near a corner, the corner wins over the (closer) edge.
    corner = snapper.snap_point(Point(103, 99), 1.0)
    assert corner is not None and corner.point == Point(100, 100)
    assert snapper.snap_point(Point(80, 50), 1.0) is None


def test_tolerance_is_in_screen_pixels(scene):
    snapper = Snapper(scene)
    assert snapper.snap_point(Point(112, 100 - 20), 1.0) is None
    assert snapper.snap_point(Point(112, 100 - 20), 4.0) is not None  # zoomed out 4x


def test_page_and_grid(session):
    snapper = Snapper(session)
    page = snapper.snap_point(Point(197, 50), 1.0)
    assert page is not None and page.kind == SnapKind.PAGE and page.point.x == 200
    grid_point = Point(50, 33)
    assert snapper.snap_point(grid_point, 1.0) is None  # grid hidden: no grid snapping
    session.settings.snap.grid_visible = True
    grid = Snapper(session).snap_point(grid_point, 1.0)
    assert grid is not None and grid.kind == SnapKind.GRID
    assert grid.point == Point(48, 32)  # grid spacing 16


def test_settings_switch_targets_off(scene):
    scene.settings.snap.enabled = False
    assert Snapper(scene).snap_point(Point(101, 101), 1.0) is None
    scene.settings.snap.enabled = True
    snap = scene.settings.snap
    snap.nodes = snap.bbox = snap.page = False
    result = Snapper(scene).snap_point(Point(110, 99), 1.0)
    assert result is not None and result.kind == SnapKind.EDGE


def test_excluded_objects_are_not_targets(scene):
    snapper = Snapper(scene, exclude_ids={"target"})
    result = snapper.snap_point(Point(101, 101), 1.0)
    assert result is None or result.kind == SnapKind.PAGE


def test_snap_delta_uses_closest_source(scene):
    snapper = Snapper(scene)
    delta, result = snapper.snap_delta([Point(0, 0), Point(10, 0)], Point(87, 97), 1.0)
    # Source (10, 0) lands on (97, 97), 3 px from the corner (100, 100).
    assert result is not None
    assert delta == Point(90, 100)


def test_select_move_snaps_and_shows_indicator(scene):
    moving = add(scene, Rect(id="m", x=0, y=0, width=40, height=40))
    scene.selection.set(["m"])
    tool = SelectTool(ToolContext(scene))
    tool.press(ev(20, 20))
    tool.move(ev(50, 50))
    tool.move(ev(78, 78))  # bottom-right corner lands on (98, 98), near (100, 100)
    assert any(isinstance(o, OverlaySnap) for o in tool.overlays(1.0))
    tool.release(ev(78, 78))
    assert (moving.x, moving.y) == (60, 60)


def test_rect_tool_snaps_its_corners(scene):
    tool = RectTool(ToolContext(scene))
    tool.press(ev(102, 99))
    tool.move(ev(120, 110))
    tool.move(ev(138, 118))
    tool.release(ev(138, 118))
    rect = scene.document.get(scene.selection.ids[0])
    assert (rect.x, rect.y) == (100, 100)
    assert (rect.x + rect.width, rect.y + rect.height) == (140, 120)


def test_node_drag_does_not_snap_to_itself(scene):
    scene.selection.set(["diag"])
    tool = NodeTool(ToolContext(scene))
    tool.press(ev(60, 190))
    tool.move(ev(61, 188))
    tool.move(ev(62, 187))  # 3 px from its own start: must move freely
    tool.release(ev(62, 187))
    end = scene.document.get("diag").data.subpaths[0].end
    assert end == Point(62, 187)
    tool.press(ev(62, 187))
    tool.move(ev(80, 150))
    tool.move(ev(98, 103))  # near the rect's corner
    tool.release(ev(98, 103))
    assert scene.document.get("diag").data.subpaths[0].end == Point(100, 100)
