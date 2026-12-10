import pytest

from chareditor.core.commands.history import History
from chareditor.core.commands.path_cmds import BooleanError, boolean_nodes
from chareditor.core.document import Document, Group
from chareditor.core.elements import Ellipse, Path, Rect
from chareditor.core.geometry.bezier import Cubic, Line
from chareditor.core.geometry.boolean import BooleanOp, boolean
from chareditor.core.geometry.path import PathData, ellipse_subpath
from chareditor.core.geometry.transform import Transform
from chareditor.core.style import Color, Style
from chareditor.core.svg.path_data import parse_path_data
from chareditor.render.offscreen import render_to_image

SQUARE = parse_path_data("M 0,0 L 100,0 L 100,100 L 0,100 Z")
CIRCLE = PathData((ellipse_subpath(100, 50, 30, 30),))


def bbox(data):
    box = data.bbox()
    return (round(box.x, 6), round(box.y, 6), round(box.width, 6), round(box.height, 6))


def test_operations_bounding_boxes():
    assert bbox(boolean(BooleanOp.UNION, SQUARE, CIRCLE)) == (0, 0, 130, 100)
    assert bbox(boolean(BooleanOp.DIFFERENCE, SQUARE, CIRCLE)) == (0, 0, 100, 100)
    assert bbox(boolean(BooleanOp.INTERSECTION, SQUARE, CIRCLE)) == (70, 20, 30, 60)
    exclusion = boolean(BooleanOp.EXCLUSION, SQUARE, CIRCLE)
    assert len(exclusion.subpaths) == 2


def test_result_keeps_curves_and_closed_subpaths():
    union = boolean(BooleanOp.UNION, SQUARE, CIRCLE)
    (sp,) = union.subpaths
    assert sp.closed
    assert any(isinstance(s, Cubic) for s in sp.segments)
    assert len(sp.segments) < 12  # not flattened into polylines
    assert sp.node_count == len(sp.node_types)


def test_disjoint_intersection_is_empty_and_hole_from_difference():
    far = parse_path_data("M 500,500 L 510,500 L 510,510 Z")
    assert boolean(BooleanOp.INTERSECTION, SQUARE, far).is_empty()
    inner = parse_path_data("M 40,40 L 60,40 L 60,60 L 40,60 Z")
    donut = boolean(BooleanOp.DIFFERENCE, SQUARE, inner)
    assert len(donut.subpaths) == 2
    assert all(isinstance(s, Line) for sp in donut.subpaths for s in sp.segments)


def make_doc():
    doc = Document.new(200, 200)
    layer = doc.layers()[0]
    style_a = Style(fill=Color(255, 0, 0), stroke=None)
    style_b = Style(fill=Color(0, 0, 255), stroke=None)
    layer.append(Rect(id="a", name="Bottom", x=0, y=0, width=100, height=100, style=style_a))
    layer.append(Rect(id="other", x=150, y=150, width=10, height=10))
    layer.append(Ellipse(id="b", cx=100, cy=50, rx=30, ry=30, style=style_b))
    return doc, layer


def test_union_takes_bottom_identity_and_position():
    doc, layer = make_doc()
    history = History(doc)
    cmd, ids = boolean_nodes(doc, ["b", "a"], BooleanOp.UNION)
    history.execute(cmd)
    assert ids == ["a"]
    assert [c.id for c in layer.children] == ["a", "other"]
    result = doc.get("a")
    assert isinstance(result, Path)
    assert result.name == "Bottom"
    assert result.style.fill == Color(255, 0, 0)
    image = render_to_image(doc)
    assert image.pixelColor(120, 50).red() == 255  # former circle area, now red
    history.undo()
    assert [c.id for c in layer.children] == ["a", "other", "b"]
    assert isinstance(doc.get("a"), Rect)


def test_difference_subtracts_top_from_each_other_operand():
    doc, layer = make_doc()
    history = History(doc)
    cmd, ids = boolean_nodes(doc, ["a", "other", "b"], BooleanOp.DIFFERENCE)
    history.execute(cmd)
    assert ids == ["a", "other"]
    assert doc.find("b") is None
    assert bbox(doc.get("a").data) == (0, 0, 100, 100)
    assert render_to_image(doc).pixelColor(95, 50).alpha() == 0  # bitten by the circle
    history.undo()
    assert [c.id for c in layer.children] == ["a", "other", "b"]


def test_difference_removes_emptied_operand():
    doc, _layer = make_doc()
    small = Rect(id="small", x=90, y=45, width=5, height=5)
    doc.layers()[0].insert(0, small)
    cmd, ids = boolean_nodes(doc, ["small", "b"], BooleanOp.DIFFERENCE)
    History(doc).execute(cmd)
    assert ids == []
    assert doc.find("small") is None


def test_result_is_stored_in_the_bottom_objects_space():
    doc, _layer = make_doc()
    doc.get("a").transform = Transform.translate(10, 0)
    cmd, _ids = boolean_nodes(doc, ["a", "b"], BooleanOp.UNION)
    History(doc).execute(cmd)
    result = doc.get("a")
    assert result.transform == Transform.translate(10, 0)
    world = result.data.transformed(result.world_transform()).bbox()
    assert world.x == pytest.approx(10) and world.right == pytest.approx(130)


def test_errors():
    doc, _layer = make_doc()
    with pytest.raises(BooleanError):
        boolean_nodes(doc, ["a"], BooleanOp.UNION)
    with pytest.raises(BooleanError):
        boolean_nodes(doc, ["a", "other"], BooleanOp.INTERSECTION)  # empty result
    group = Group(id="g")
    doc.layers()[0].append(group)
    with pytest.raises(BooleanError):
        boolean_nodes(doc, ["a", "g"], BooleanOp.UNION)
