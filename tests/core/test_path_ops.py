import math

import pytest

from chareditor.core.commands.history import History
from chareditor.core.commands.path_cmds import (
    PathOpError,
    break_apart_nodes,
    combine_nodes,
    cut_path_nodes,
    division_nodes,
    reverse_paths,
    simplify_nodes,
    stroke_to_path_nodes,
)
from chareditor.core.document import Document, Group
from chareditor.core.elements import Ellipse, Path, Rect
from chareditor.core.geometry import path_ops
from chareditor.core.geometry.bezier import Cubic, Line
from chareditor.core.geometry.boolean import BooleanOp, boolean, stroke_outline
from chareditor.core.geometry.path import NodeType, PathData, ellipse_subpath, polyline
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.style import Color, LineCap, LineJoin, Style
from chareditor.core.svg.path_data import parse_path_data

SQUARE = parse_path_data("M 0,0 L 100,0 L 100,100 L 0,100 Z")
HOLE = parse_path_data("M 40,40 L 60,40 L 60,60 L 40,60 Z")
LINE = parse_path_data("M -10,50 L 110,50")


def rounded(box):
    return tuple(round(v, 4) for v in (box.x, box.y, box.width, box.height))


# --- geometry -------------------------------------------------------------------------


def test_split_islands_keeps_holes_with_their_outline():
    donut = boolean(BooleanOp.DIFFERENCE, SQUARE, HOLE)
    far = parse_path_data("M 200,0 L 210,0 L 210,10 Z")
    islands = path_ops.split_islands(PathData(donut.subpaths + far.subpaths))
    assert sorted(len(p.subpaths) for p in islands) == [1, 2]


def test_break_apart_gives_one_path_per_subpath():
    data = PathData(SQUARE.subpaths + HOLE.subpaths)
    assert [len(p.subpaths) for p in path_ops.break_apart(data)] == [1, 1]


def test_segment_intersections_line_and_curve():
    line = Line(Point(0, 0), Point(100, 0))
    curve = Cubic(Point(50, -50), Point(50, -10), Point(50, 10), Point(50, 50))
    ((ta, tb),) = path_ops.segment_intersections(line, curve)
    assert ta == pytest.approx(0.5, abs=1e-4)
    assert tb == pytest.approx(0.5, abs=1e-4)
    circle = ellipse_subpath(50, 0, 30, 30)
    hits = [h for seg in circle.segments for h in path_ops.segment_intersections(line, seg)]
    xs = sorted(round(line.point_at(t).x, 3) for t, _ in hits)
    assert xs[0] == pytest.approx(20, abs=1e-3)
    assert xs[-1] == pytest.approx(80, abs=1e-3)


def test_cut_closed_square_in_two_open_halves():
    pieces = path_ops.cut_subpaths(SQUARE, LINE)
    assert pieces is not None and len(pieces) == 2
    assert all(not sp.closed for sp in pieces)
    ends = sorted((round(sp.start.y, 6), round(sp.end.y, 6)) for sp in pieces)
    assert ends == [(50, 50), (50, 50)]
    boxes = sorted(rounded(sp.bbox()) for sp in pieces)
    assert boxes == [(0, 0, 100, 50), (0, 50, 100, 50)]


def test_cut_open_path_and_miss():
    open_path = parse_path_data("M 0,0 L 0,100")
    (a, b) = path_ops.cut_subpaths(open_path, LINE)
    assert a.end == Point(0, 50) and b.start == Point(0, 50)
    assert path_ops.cut_subpaths(SQUARE, parse_path_data("M 200,0 L 300,0")) is None


def test_simplify_polygon_circle_and_keep_square_corners():
    pts = [
        Point(50 + 40 * math.cos(2 * math.pi * k / 64), 50 + 40 * math.sin(2 * math.pi * k / 64))
        for k in range(64)
    ]
    circle = PathData((polyline(pts, closed=True),))
    simple = path_ops.simplify(circle, 0.25)
    assert simple.node_count() < 12
    assert simple.subpaths[0].closed
    for p in pts:
        assert min(seg.distance_to(p) for seg in simple.subpaths[0].segments) < 0.5
    square = path_ops.simplify(SQUARE, 0.25)
    assert square.node_count() == 4
    assert all(isinstance(s, Line) for s in square.subpaths[0].segments)
    assert all(t == NodeType.CORNER for t in square.subpaths[0].node_types)


def test_stroke_outline_of_a_line():
    outline = stroke_outline(parse_path_data("M 0,0 L 100,0"), 10)
    assert rounded(outline.bbox()) == (0, -5, 100, 10)
    rounded_caps = stroke_outline(parse_path_data("M 0,0 L 100,0"), 10, LineCap.ROUND)
    assert rounded(rounded_caps.bbox()) == (-5, -5, 110, 10)
    corner = stroke_outline(parse_path_data("M 0,0 L 50,0 L 50,50"), 10, join=LineJoin.BEVEL)
    assert corner.subpaths and corner.subpaths[0].closed


# --- commands -------------------------------------------------------------------------

RED = Style(fill=Color(255, 0, 0), stroke=None)
BLUE = Style(fill=Color(0, 0, 255), stroke=None)


def make_doc():
    doc = Document.new(300, 300)
    return doc, doc.layers()[0]


def run(doc, cmd):
    history = History(doc)
    history.execute(cmd)
    return history


def test_combine_takes_topmost_identity_and_undo():
    doc, layer = make_doc()
    layer.append(Rect(id="a", x=0, y=0, width=10, height=10, style=RED))
    layer.append(Ellipse(id="b", cx=50, cy=50, rx=5, ry=5, style=BLUE,
                         transform=Transform.translate(5, 0)))  # fmt: skip
    cmd, new_id = combine_nodes(doc, ["a", "b"])
    history = run(doc, cmd)
    assert new_id == "b"
    (path,) = layer.children
    assert isinstance(path, Path) and path.id == "b" and path.style == BLUE
    assert len(path.data.subpaths) == 2
    world = path.data.transformed(path.world_transform())
    assert rounded(world.bbox()) == (0, 0, 60, 55)
    history.undo()
    assert [c.id for c in layer.children] == ["a", "b"]


def test_break_apart_keeps_style_and_first_id():
    doc, layer = make_doc()
    layer.append(Rect(id="under", width=5, height=5))
    layer.append(Path(id="p", data=PathData(SQUARE.subpaths + HOLE.subpaths), style=RED))
    layer.append(Rect(id="over", width=5, height=5))
    cmd, ids = break_apart_nodes(doc, ["p"])
    history = run(doc, cmd)
    assert ids[0] == "p" and len(ids) == 2
    assert [c.id for c in layer.children] == ["under", *ids, "over"]
    assert all(doc.get(i).style == RED for i in ids)
    history.undo()
    assert [c.id for c in layer.children] == ["under", "p", "over"]
    with pytest.raises(PathOpError):
        break_apart_nodes(doc, ["under"])


def test_reverse_paths_inside_groups():
    doc, layer = make_doc()
    path = Path(id="p", data=parse_path_data("M 0,0 L 10,0 L 10,10"))
    layer.append(Group(id="g", children=[path]))
    run(doc, reverse_paths(doc, ["g"]))
    sp = doc.get("p").data.subpaths[0]
    assert sp.start == Point(10, 10) and sp.end == Point(0, 0)


def test_simplify_command_skips_paths_that_do_not_improve():
    doc, layer = make_doc()
    pts = [Point(100 + 50 * math.cos(k / 10), 100 + 50 * math.sin(k / 10)) for k in range(63)]
    layer.append(Path(id="arc", data=PathData((polyline(pts),))))
    layer.append(Path(id="sq", data=SQUARE))
    cmd = simplify_nodes(doc, ["arc", "sq"])
    run(doc, cmd)
    assert [c.node_id for c in cmd.children] == ["arc"]
    assert doc.get("arc").data.node_count() < 10


def test_stroke_to_path_variants():
    doc, layer = make_doc()
    stroked = Style(fill=None, stroke=Color(0, 0, 0), stroke_width=4)
    both = Style(fill=Color(255, 0, 0), stroke=Color(0, 0, 0), stroke_width=4)
    layer.append(Path(id="line", data=parse_path_data("M 0,0 L 100,0"), style=stroked))
    layer.append(Rect(id="box", x=0, y=0, width=50, height=50, style=both))
    cmd, ids = stroke_to_path_nodes(doc, ["line", "box"])
    run(doc, cmd)
    line = doc.get("line")
    assert isinstance(line, Path)
    assert line.style.fill == Color(0, 0, 0) and line.style.stroke is None
    assert rounded(line.data.bbox()) == (0, -2, 100, 4)
    box = doc.get("box")
    assert isinstance(box, Group) and set(ids) == {"line", "box"}
    fill, stroke = box.children
    assert fill.style.fill == Color(255, 0, 0) and fill.style.stroke is None
    assert stroke.style.fill == Color(0, 0, 0)
    assert rounded(stroke.data.bbox()) == (-2, -2, 54, 54)


def test_division_cuts_bottom_into_pieces_and_removes_cutter():
    doc, layer = make_doc()
    layer.append(Rect(id="a", x=0, y=0, width=100, height=100, style=RED))
    layer.append(Rect(id="knife", x=50, y=-10, width=100, height=120, style=BLUE))
    cmd, ids = division_nodes(doc, ["a", "knife"])
    history = run(doc, cmd)
    assert doc.find("knife") is None and ids[0] == "a"
    boxes = sorted(rounded(doc.get(i).data.bbox()) for i in ids)
    assert boxes == [(0, 0, 50, 100), (50, 0, 50, 100)]
    assert all(doc.get(i).style == RED for i in ids)
    history.undo()
    assert [c.id for c in layer.children] == ["a", "knife"]


def test_cut_path_makes_open_pieces_without_fill():
    doc, layer = make_doc()
    layer.append(Rect(id="a", x=0, y=0, width=100, height=100, style=RED))
    layer.append(Rect(id="far", x=200, y=200, width=10, height=10, style=RED))
    layer.append(Path(id="knife", data=LINE))
    cmd, ids = cut_path_nodes(doc, ["a", "far", "knife"])
    run(doc, cmd)
    assert doc.find("knife") is None and len(ids) == 2
    assert isinstance(doc.get("far"), Rect)  # not crossed: unchanged
    for i in ids:
        piece = doc.get(i)
        assert piece.style.fill is None and not piece.data.subpaths[0].closed
    with pytest.raises(PathOpError):
        cut_path_nodes(doc, ["far", ids[0]])
