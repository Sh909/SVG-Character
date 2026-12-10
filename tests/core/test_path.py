import pytest

from chareditor.core.document import Document
from chareditor.core.elements import Ellipse, Path, Polygon, Rect, Star
from chareditor.core.geometry.bezier import Cubic, Line
from chareditor.core.geometry.path import NodeType, PathData, Subpath, polyline
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.project import serializer
from chareditor.core.style import Color, Style
from chareditor.core.svg.path_data import parse_path_data
from chareditor.render import geometry
from chareditor.render.offscreen import render_to_image

P = Point


def test_subpath_rejects_discontinuous_segments():
    with pytest.raises(ValueError):
        Subpath(P(0, 0), (Line(P(1, 0), P(2, 0)),))
    with pytest.raises(ValueError):
        Subpath(P(0, 0), (Line(P(0, 0), P(2, 0)),), closed=True)


def test_nodes_and_adjacent_segments():
    open_sp = polyline([P(0, 0), P(10, 0), P(10, 10)])
    assert open_sp.nodes() == [P(0, 0), P(10, 0), P(10, 10)]
    assert open_sp.segment_in(0) is None
    assert open_sp.segment_out(2) is None
    closed = polyline([P(0, 0), P(10, 0), P(10, 10)], closed=True)
    assert closed.node_count == 3
    assert closed.segment_in(0) == Line(P(10, 10), P(0, 0))


def test_reversed_keeps_shape_and_types():
    sp = Subpath(
        P(0, 0),
        (Line(P(0, 0), P(10, 0)), Cubic(P(10, 0), P(15, 0), P(20, 5), P(20, 10))),
        node_types=(NodeType.CORNER, NodeType.SMOOTH, NodeType.SYMMETRIC),
    )
    r = sp.reversed()
    assert r.nodes() == [P(20, 10), P(10, 0), P(0, 0)]
    assert r.node_types == (NodeType.SYMMETRIC, NodeType.SMOOTH, NodeType.CORNER)
    closed = polyline([P(0, 0), P(10, 0), P(10, 10)], closed=True)
    assert closed.reversed().nodes() == [P(0, 0), P(10, 10), P(10, 0)]


@pytest.mark.parametrize(
    "element",
    [
        Rect(x=10, y=20, width=30, height=40),
        Rect(x=10, y=20, width=30, height=40, rx=5),
        Rect(x=10, y=20, width=30, height=40, rx=50, ry=50),
        Ellipse(cx=25, cy=40, rx=15, ry=20),
        Polygon(points=[P(10, 20), P(40, 20), P(25, 60)]),
        Star(cx=25, cy=40, radius=15, corners=6, angle=0, is_star=False),
    ],
)
def test_outline_bbox_matches_shape(element):
    box = element.outline().bbox()
    assert box is not None
    assert box.x == pytest.approx(10, abs=1e-6)
    assert box.width == pytest.approx(30, abs=1e-6)
    if not isinstance(element, Star):
        assert box.y == pytest.approx(20, abs=1e-6)
        assert box.height == pytest.approx(40, abs=1e-6)


def test_rounded_rect_outline_nodes():
    sp = Rect(x=0, y=0, width=30, height=20, rx=5).outline().subpaths[0]
    assert sp.closed
    assert sp.node_count == 8
    assert all(t is NodeType.SMOOTH for t in sp.node_types)
    # Fully rounded (rx clamped to half the size): no straight segments left on the short side.
    pill = Rect(x=0, y=0, width=30, height=10, rx=5).outline().subpaths[0]
    assert sp.node_count > pill.node_count


def test_path_transformed_properties_bake_transform():
    path = Path(data=parse_path_data("M 0,0 L 10,0"), style=Style(stroke_width=2))
    props = path.transformed_properties(Transform.translate(5, 5) @ Transform.scale(2))
    assert props["transform"].is_identity()
    assert props["data"].subpaths[0].nodes() == [P(5, 5), P(25, 5)]
    assert props["style"].stroke_width == pytest.approx(4)


def test_path_serializer_round_trip():
    doc = Document.new()
    data = parse_path_data("M 0,0 C 0,10 10,10 10,0 Z M 0.1,0.2 Q 1,2 3,4").with_node_types("czcc")
    doc.layers()[0].append(Path(id="p1", data=data))
    encoded = serializer.document_to_dict(doc)
    path_dict = encoded["document"]["children"][0]["children"][0]
    assert path_dict["type"] == "path"
    assert path_dict["data"] == {
        "d": "M 0,0 C 0,10 10,10 10,0 Z M 0.1,0.2 Q 1,2 3,4",
        "node_types": "czccc",
    }
    loaded = serializer.document_from_dict(encoded)
    assert loaded.get("p1").data == data.with_node_types("czccc")


def test_path_renders_and_hit_tests():
    doc = Document.new(20, 20)
    square = parse_path_data("M 5,5 L 15,5 L 15,15 L 5,15 Z")
    path = Path(data=square, style=Style(fill=Color(0, 255, 0), stroke=None))
    doc.layers()[0].append(path)
    image = render_to_image(doc)
    assert image.pixelColor(10, 10).green() == 255
    assert image.pixelColor(2, 2).alpha() == 0
    assert geometry.hit_test(doc, P(10, 10)) is path
    box = geometry.node_bbox(path)
    assert box is not None and (box.x, box.width) == (5, 10)


def test_nonzero_fill_rule_fills_overlapping_subpaths():
    doc = Document.new(20, 20)
    # Two same-direction squares: nonzero fills the overlap, even-odd would not.
    d = "M 2,2 L 18,2 L 18,18 L 2,18 Z M 6,6 L 14,6 L 14,14 L 6,14 Z"
    doc.layers()[0].append(
        Path(data=parse_path_data(d), style=Style(fill=Color(255, 0, 0), stroke=None))
    )
    assert render_to_image(doc).pixelColor(10, 10).red() == 255


def test_empty_path_has_no_bbox():
    doc = Document.new()
    path = Path(data=PathData())
    doc.layers()[0].append(path)
    assert geometry.node_bbox(path) is None


def test_objects_to_paths_keeps_identity_and_undoes():
    from chareditor.core.commands.document_cmds import objects_to_paths
    from chareditor.core.commands.history import History
    from chareditor.core.document import Group

    doc = Document.new()
    layer = doc.layers()[0]
    rect = Rect(id="r", name="Box", x=0, y=0, width=10, height=10, rx=2)
    group = Group(id="g", children=[Ellipse(id="e", cx=5, cy=5, rx=3, ry=3)])
    other = Rect(id="untouched", width=1, height=1)
    for node in (other, rect, group):
        layer.append(node)
    rect.transform = Transform.rotate(30)
    history = History(doc)
    history.execute(objects_to_paths(doc, ["r", "g"]))
    converted = doc.get("r")
    assert isinstance(converted, Path)
    assert converted.name == "Box"
    assert converted.transform == Transform.rotate(30)
    assert [c.id for c in layer.children] == ["untouched", "r", "g"]
    assert isinstance(doc.get("e"), Path)
    assert isinstance(doc.get("untouched"), Rect)
    history.undo()
    assert doc.get("r") is rect
    assert isinstance(doc.get("e"), Ellipse)
    assert [c.id for c in layer.children] == ["untouched", "r", "g"]
