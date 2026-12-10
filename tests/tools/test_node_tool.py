import pytest

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.elements import Path, Rect
from chareditor.core.geometry.bezier import Cubic
from chareditor.core.geometry.path import NodeType
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.svg.path_data import format_path_data, parse_path_data
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    OverlayBox,
    OverlayNode,
    OverlayRubberBand,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.node_tool import NodeTool

SHIFT = Modifiers(shift=True)
CTRL = Modifiers(ctrl=True)


def ev(x, y, mods=NO_MODIFIERS, button=MouseButton.LEFT, double=False):
    return PointerEvent(Point(x, y), button, mods, double_click=double)


def click(tool, x, y, mods=NO_MODIFIERS):
    tool.press(ev(x, y, mods))
    tool.release(ev(x, y, mods))


def drag(tool, start, end, mods=NO_MODIFIERS):
    tool.press(ev(*start, mods))
    for t in (0.5, 1.0):
        tool.move(ev(start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t, mods))
    tool.release(ev(*end, mods))


def d(path):
    return format_path_data(path.data, precision=3)


@pytest.fixture
def setup(session):
    path = Path(id="p", data=parse_path_data("M 0,0 L 50,0 L 50,50"))
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, path))
    session.selection.set(["p"])
    return NodeTool(ToolContext(session)), session


def path_of(session):
    return session.document.get("p")


def test_click_selects_node_and_shift_toggles(setup):
    tool, _session = setup
    click(tool, 50, 0)
    assert tool.selected_nodes() == {"p": {(0, 1)}}
    click(tool, 0, 0, SHIFT)
    assert tool.selected_nodes() == {"p": {(0, 0), (0, 1)}}
    click(tool, 0, 0, SHIFT)
    assert tool.selected_nodes() == {"p": {(0, 1)}}


def test_drag_node_moves_it_in_one_undo_step(setup):
    tool, session = setup
    drag(tool, (50, 0), (60, 10))
    assert d(path_of(session)) == "M 0,0 L 60,10 L 50,50"
    session.history.undo()
    assert d(path_of(session)) == "M 0,0 L 50,0 L 50,50"


def test_drag_moves_all_selected_nodes_ctrl_constrains(setup):
    tool, session = setup
    click(tool, 0, 0)
    click(tool, 50, 0, SHIFT)
    drag(tool, (50, 0), (58, 3), CTRL)
    assert d(path_of(session)) == "M 8,0 L 58,0 L 50,50"


def test_rubber_band_selects_nodes(setup):
    tool, _session = setup
    tool.press(ev(40, -10))
    tool.move(ev(60, 60))
    assert any(isinstance(o, OverlayRubberBand) for o in tool.overlays(1.0))
    tool.release(ev(60, 60))
    assert tool.selected_nodes() == {"p": {(0, 1), (0, 2)}}


def test_click_empty_clears_nodes_then_objects(setup):
    tool, session = setup
    click(tool, 50, 0)
    click(tool, 200, 200)
    assert tool.selected_nodes() == {}
    assert session.selection.ids == ["p"]
    click(tool, 200, 200)
    assert session.selection.ids == []


def test_double_click_segment_inserts_node(setup):
    tool, session = setup
    tool.press(ev(25, 0))
    tool.release(ev(25, 0))
    tool.press(ev(25, 0, double=True))
    tool.release(ev(25, 0))
    assert d(path_of(session)) == "M 0,0 L 25,0 L 50,0 L 50,50"
    assert tool.selected_nodes() == {"p": {(0, 1)}}


def test_click_segment_selects_its_nodes(setup):
    tool, _session = setup
    click(tool, 50, 25)
    assert tool.selected_nodes() == {"p": {(0, 1), (0, 2)}}


def test_drag_segment_bends_it(setup):
    tool, session = setup
    drag(tool, (25, 0), (25, -10))
    seg = path_of(session).data.subpaths[0].segments[0]
    assert isinstance(seg, Cubic)
    assert seg.point_at(0.5).y == pytest.approx(-10)


def test_handle_drag_respects_symmetric_type(session):
    path = Path(id="c", data=parse_path_data("M 0,0 C 0,10 10,20 20,20 C 30,20 40,10 40,0"))
    path.data = path.data.with_node_types("czc")
    session.execute(InsertNode(session.document.layers()[0].id, 0, path))
    session.selection.set(["c"])
    tool = NodeTool(ToolContext(session))
    click(tool, 20, 20)
    drag(tool, (30, 20), (30, 25))  # outgoing handle of the middle node
    seg_in, seg_out = session.document.get("c").data.subpaths[0].segments
    assert seg_out.p1 == Point(30, 25)
    assert seg_in.p2 == Point(10, 15)


def test_ctrl_click_cycles_node_type(setup):
    tool, session = setup
    click(tool, 50, 0, CTRL)
    assert path_of(session).data.subpaths[0].node_type(1) == NodeType.SMOOTH
    click(tool, 50, 0, CTRL)
    assert path_of(session).data.subpaths[0].node_type(1) == NodeType.SYMMETRIC
    click(tool, 50, 0, CTRL)
    assert path_of(session).data.subpaths[0].node_type(1) == NodeType.CORNER


def test_ctrl_alt_click_deletes_node(setup):
    tool, session = setup
    click(tool, 50, 0, Modifiers(ctrl=True, alt=True))
    assert d(path_of(session)) == "M 0,0 L 50,50"


def test_keys(setup):
    tool, session = setup
    click(tool, 50, 0)
    assert tool.wants_key(KeyEvent("Delete"))
    assert tool.key_press(KeyEvent("Delete"))
    assert d(path_of(session)) == "M 0,0 L 50,50"
    assert tool.key_press(KeyEvent("A", CTRL))
    assert tool.key_press(KeyEvent("Insert"))
    assert d(path_of(session)) == "M 0,0 L 25,25 L 50,50"
    tool.set_node_selection({"p": {(0, 1)}})
    assert tool.key_press(KeyEvent("B", SHIFT))
    assert len(path_of(session).data.subpaths) == 2
    assert tool.key_press(KeyEvent("J", SHIFT))
    assert d(path_of(session)) == "M 0,0 L 25,25 L 50,50"
    tool.set_node_selection({"p": {(0, 0), (0, 1)}})
    assert tool.key_press(KeyEvent("U", SHIFT))
    assert isinstance(path_of(session).data.subpaths[0].segments[0], Cubic)
    assert tool.key_press(KeyEvent("Escape"))
    assert tool.selected_nodes() == {}
    assert not tool.wants_key(KeyEvent("Delete"))


def test_deleting_all_nodes_removes_the_path(setup):
    tool, session = setup
    tool.select_all_nodes()
    tool.delete_selected()
    assert session.document.find("p") is None
    session.history.undo()
    assert session.document.find("p") is not None


def test_works_in_world_coordinates(session):
    layer = session.document.layers()[0]
    path = Path(id="t", data=parse_path_data("M 0,0 L 10,0"), transform=Transform.scale(2))
    session.execute(InsertNode(layer.id, 0, path))
    session.selection.set(["t"])
    tool = NodeTool(ToolContext(session))
    drag(tool, (20, 0), (30, 10))  # node (10, 0) is at (20, 0) on the canvas
    assert format_path_data(session.document.get("t").data) == "M 0,0 L 15,5"


def test_overlays_and_non_path_hint(session):
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="r", width=10, height=10)))
    session.selection.set(["r"])
    tool = NodeTool(ToolContext(session))
    overlays = tool.overlays(1.0)
    assert any(isinstance(o, OverlayBox) for o in overlays)
    assert not any(isinstance(o, OverlayNode) for o in overlays)
