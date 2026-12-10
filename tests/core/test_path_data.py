import math

import pytest

from chareditor.core.geometry.bezier import Cubic, Line, Quadratic
from chareditor.core.geometry.path import NodeType, PathData
from chareditor.core.geometry.transform import Point
from chareditor.core.svg.path_data import (
    PathDataError,
    arc_to_segments,
    format_number,
    format_path_data,
    parse_path_data,
)

P = Point


def nodes(d: str) -> list[list[tuple[float, float]]]:
    return [[(p.x, p.y) for p in sp.nodes()] for sp in parse_path_data(d).subpaths]


def test_absolute_lines_and_close():
    data = parse_path_data("M 0 0 L 10 0 L 10 10 Z")
    (sp,) = data.subpaths
    assert sp.closed
    assert sp.node_count == 3
    # The closing line is explicit in the model.
    assert sp.segments[-1] == Line(P(10, 10), P(0, 0))


def test_relative_commands_and_implicit_lineto():
    assert nodes("m 10 10 20 0 0 20 h -5 v -5") == [
        [(10, 10), (30, 10), (30, 30), (25, 30), (25, 25)]
    ]
    assert nodes("M10 10 H 0 V 3") == [[(10, 10), (0, 10), (0, 3)]]


def test_compact_numbers():
    assert nodes("M1.5.5L10-5") == [[(1.5, 0.5), (10, -5)]]
    assert nodes("M1e1,2E-1l.5.5") == [[(10, 0.2), (10.5, 0.7)]]
    assert nodes("M0,0L+3,-.25") == [[(0, 0), (3, -0.25)]]


def test_relative_move_after_close_uses_subpath_start():
    data = parse_path_data("M 10 10 l 5 0 l 0 5 z m 1 1 l 1 0")
    assert [sp.start for sp in data.subpaths] == [P(10, 10), P(11, 11)]


def test_command_after_close_starts_new_subpath():
    data = parse_path_data("M 0 0 L 5 0 Z L 0 5")
    assert len(data.subpaths) == 2
    assert data.subpaths[1].start == P(0, 0)
    assert not data.subpaths[1].closed


def test_cubic_smooth_reflection():
    (sp,) = parse_path_data("M 0 0 C 0 10 10 10 10 0 S 20 -10 20 0").subpaths
    second = sp.segments[1]
    assert isinstance(second, Cubic)
    assert second.p1 == P(10, -10)
    # S without a previous cubic uses the current point.
    (sp2,) = parse_path_data("M 0 0 S 5 5 10 0").subpaths
    assert sp2.segments[0].p1 == P(0, 0)


def test_quadratic_and_t_reflection():
    (sp,) = parse_path_data("M 0 0 Q 5 10 10 0 T 20 0 t 10 0").subpaths
    q1, q2, q3 = sp.segments
    assert isinstance(q2, Quadratic) and q2.p1 == P(15, -10)
    assert q3.p1 == P(25, 10)
    assert isinstance(q1, Quadratic)


def test_arc_compact_flags_and_geometry():
    (sp,) = parse_path_data("M0 0a10 10 0 0110 10").subpaths
    assert sp.end.x == pytest.approx(10) and sp.end.y == pytest.approx(10)
    # Quarter circle centered at (0, 10): every point at distance 10.
    for seg in sp.segments:
        for t in (0.25, 0.5, 0.75):
            assert seg.point_at(t).distance_to((0, 10)) == pytest.approx(10, abs=0.01)


def test_arc_half_circle_and_radius_scaling():
    segs = arc_to_segments(P(0, 0), 1, 1, 0, False, True, P(20, 0))  # radius scaled to 10
    assert len(segs) == 2
    mid = segs[0].end
    assert mid.x == pytest.approx(10) and abs(mid.y) == pytest.approx(10)
    assert arc_to_segments(P(0, 0), 0, 5, 0, False, True, P(3, 4)) == [Line(P(0, 0), P(3, 4))]
    assert arc_to_segments(P(1, 1), 5, 5, 0, False, True, P(1, 1)) == []


def test_rotated_full_ellipse_arc_points_lie_on_ellipse():
    # Two half arcs of an ellipse rx=20, ry=10 rotated 30°, centered at origin.
    phi = math.radians(30)
    a = P(20 * math.cos(phi), 20 * math.sin(phi))
    b = P(-a.x, -a.y)
    segs = arc_to_segments(a, 20, 10, 30, False, True, b) + arc_to_segments(
        b, 20, 10, 30, False, True, a
    )
    for seg in segs:
        p = seg.point_at(0.5)
        x = math.cos(phi) * p.x + math.sin(phi) * p.y
        y = -math.sin(phi) * p.x + math.cos(phi) * p.y
        assert (x / 20) ** 2 + (y / 10) ** 2 == pytest.approx(1, abs=1e-3)


def test_error_keeps_partial_result():
    with pytest.raises(PathDataError) as info:
        parse_path_data("M 0 0 L 10 10 L 5 X 3")
    assert [p for p in info.value.partial.subpaths[0].nodes()] == [P(0, 0), P(10, 10)]
    with pytest.raises(PathDataError):
        parse_path_data("M 0")
    with pytest.raises(PathDataError):
        parse_path_data("10 10")


def test_empty_string():
    assert parse_path_data("").is_empty()
    assert parse_path_data("   ").is_empty()


def test_format_number():
    assert format_number(10.0) == "10"
    assert format_number(-0.0) == "0"
    assert format_number(0.1 + 0.2) == "0.30000000000000004"
    assert format_number(1.23456, 2) == "1.23"
    assert format_number(-0.0001, 2) == "0"


@pytest.mark.parametrize(
    "d",
    [
        "M 0,0 L 10,0 L 10,10 Z",
        "M 0,0 C 1,2 3,4 5,6 Q 7,8 9,10 L 11,12",
        "M 0,0 C 0,10 10,10 10,0 Z M 20,20 L 30,30",
        "M 1.5,-2.25 Z",
    ],
)
def test_round_trip_is_lossless(d):
    data = parse_path_data(d)
    assert format_path_data(data) == d
    assert parse_path_data(format_path_data(data)) == data


def test_closed_curve_ending_at_start_has_no_extra_line():
    data = parse_path_data("M 0,0 C 0,10 10,10 0,0 Z")
    assert data.subpaths[0].node_count == 1
    assert format_path_data(data) == "M 0,0 C 0,10 10,10 0,0 Z"


def test_node_types_inkscape_format():
    data = parse_path_data("M 0,0 L 10,0 L 10,10 Z M 50,50 L 60,60")
    typed = data.with_node_types("cszcsc")  # closed subpath repeats its first node
    assert typed.subpaths[0].node_types == (NodeType.CORNER, NodeType.SMOOTH, NodeType.SYMMETRIC)
    assert typed.subpaths[1].node_types == (NodeType.SMOOTH, NodeType.CORNER)
    assert typed.node_types_string() == "cszcsc"
    # Variant without the repeated node is accepted too.
    assert data.with_node_types("csz" + "sc").node_types_string() == "cszcsc"


def test_node_types_inferred_when_missing_or_mismatched():
    d = "M 0,0 C 0,-5 10,-5 10,0 C 10,5 20,10 20,0 C 20,-10 30,0 30,0"
    data = parse_path_data(d).with_node_types("bad")
    (sp,) = data.subpaths
    # Node 1: handles (10,-5) and (10,5) collinear, same length → symmetric.
    # Node 2: (20,10) and (20,-10) collinear → symmetric; node ends are corners.
    assert sp.node_types == (
        NodeType.CORNER,
        NodeType.SYMMETRIC,
        NodeType.SYMMETRIC,
        NodeType.CORNER,
    )
    lines = parse_path_data("M 0,0 L 10,0 L 20,0 L 20,10").with_node_types(None)
    assert lines.subpaths[0].node_types[1:3] == (NodeType.SYMMETRIC, NodeType.CORNER)


def test_unknown_node_type_letter_is_corner():
    data = parse_path_data("M 0,0 L 1,1").with_node_types("xs")
    assert data.subpaths[0].node_types == (NodeType.CORNER, NodeType.SMOOTH)


def test_path_data_bbox():
    data = parse_path_data("M 0,0 C 0,10 10,10 10,0 M 20,-5 L 25,-5")
    box = data.bbox()
    assert box is not None
    assert (box.x, box.y, box.right) == (0, -5, 25)
    assert box.bottom == pytest.approx(7.5)
    assert PathData().bbox() is None
