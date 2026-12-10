import math

import pytest

from chareditor.core.geometry.bezier import Cubic, Line, Quadratic
from chareditor.core.geometry.fitting import fit_cubic_refined, fit_cubic_with_tangents, fit_curve
from chareditor.core.geometry.path import NodeType, PathData
from chareditor.core.geometry.path_edit import (
    break_nodes,
    delete_nodes,
    drag_segment,
    insert_midpoints,
    insert_node,
    join_nodes,
    move_handle,
    move_nodes,
    node_handles,
    set_node_types,
    set_segments_kind,
)
from chareditor.core.geometry.transform import Point
from chareditor.core.svg.path_data import format_path_data, parse_path_data

P = Point


def d(data: PathData) -> str:
    return format_path_data(data, precision=3)


def typed(text: str, types: str | None = None) -> PathData:
    return parse_path_data(text).with_node_types(types)


# --- fitting ------------------------------------------------------------------------


def test_fit_cubic_recovers_known_curve():
    curve = Cubic(P(0, 0), P(10, 30), P(40, 30), P(50, 0))
    points = [curve.point_at(i / 20) for i in range(21)]
    fitted = fit_cubic_with_tangents(points, P(10, 30) - P(0, 0), P(40, 30) - P(50, 0))
    for t in (0.25, 0.5, 0.75):
        assert curve.distance_to(fitted.point_at(t)) < 1.5
    refined = fit_cubic_refined(points, P(10, 30) - P(0, 0), P(40, 30) - P(50, 0))
    for p0, p1 in zip(refined.points(), curve.points(), strict=True):
        assert p0.distance_to(p1) < 0.05


def test_fit_curve_on_circle_respects_tolerance():
    points = [
        P(100 * math.cos(a), 100 * math.sin(a))
        for a in (i * math.pi / 60 for i in range(91))  # three quarters of a circle
    ]
    curves = fit_curve(points, tolerance=0.5)
    assert 1 < len(curves) < 8
    assert curves[0].start == points[0] and curves[-1].end == points[-1]
    for c in curves:
        for t in (0.25, 0.5, 0.75):
            assert c.point_at(t).length() == pytest.approx(100, abs=1.0)


def test_fit_curve_degenerate_input():
    assert fit_curve([P(1, 1), P(1, 1)], 1.0) == []
    (line,) = fit_curve([P(0, 0), P(10, 0)], 1.0)
    assert line.point_at(0.5).y == pytest.approx(0)


# --- move ---------------------------------------------------------------------------


def test_move_node_moves_its_handles():
    data = parse_path_data("M 0,0 C 0,10 10,10 10,0 L 20,0")
    moved = move_nodes(data, {(0, 1)}, P(5, 5))
    assert d(moved) == "M 0,0 C 0,10 15,15 15,5 L 20,0"


def test_quadratic_survives_unless_its_subpath_is_edited():
    data = parse_path_data("M 0,0 Q 5,5 10,0 M 20,0 L 30,0")
    moved = move_nodes(data, {(1, 0)}, P(0, 1))
    assert isinstance(moved.subpaths[0].segments[0], Quadratic)
    moved = move_nodes(data, {(0, 0)}, P(0, 1))
    seg = moved.subpaths[0].segments[0]
    assert isinstance(seg, Cubic)
    assert seg.point_at(1) == P(10, 0)


def test_handle_on_symmetric_and_smooth_nodes():
    data = typed("M 0,0 C 0,5 5,10 10,10 C 15,10 20,5 20,0", "czc")
    sym = move_handle(data, (0, 1), "out", P(10, 14))
    assert node_handles(sym, (0, 1)) == (P(10, 6), P(10, 14))
    smooth = typed("M 0,0 C 0,5 5,10 10,10 C 12,10 20,5 20,0", "csc")
    moved = move_handle(smooth, (0, 1), "in", P(10, 5))  # rotate 90°
    h_in, h_out = node_handles(moved, (0, 1))
    assert h_in == P(10, 5)
    assert h_out.x == pytest.approx(10) and h_out.y == pytest.approx(12)  # length 2 kept
    corner = typed("M 0,0 C 0,5 5,10 10,10 C 15,10 20,5 20,0", "ccc")
    assert node_handles(move_handle(corner, (0, 1), "in", P(0, 0)), (0, 1))[1] == P(15, 10)


def test_smooth_handle_next_to_line_slides_along_it():
    data = typed("M 0,0 L 10,0 C 15,0 20,5 20,10", "csc")
    moved = move_handle(data, (0, 1), "out", P(14, 3))
    assert node_handles(moved, (0, 1)) == (None, P(14, 0))


def test_drag_segment_moves_grabbed_point():
    data = parse_path_data("M 0,0 L 30,0")
    moved = drag_segment(data, 0, 0, 0.5, P(0, 10))
    seg = moved.subpaths[0].segments[0]
    assert isinstance(seg, Cubic)
    mid = seg.point_at(0.5)
    assert mid.x == pytest.approx(15) and mid.y == pytest.approx(10)
    assert seg.start == P(0, 0) and seg.end == P(30, 0)


# --- types --------------------------------------------------------------------------


def test_make_symmetric_and_smooth():
    data = typed("M 0,0 C 0,5 5,10 10,10 C 16,8 20,5 20,0", "ccc")
    sym = set_node_types(data, {(0, 1)}, NodeType.SYMMETRIC)
    h_in, h_out = node_handles(sym, (0, 1))
    assert h_in.distance_to(P(10, 10)) == pytest.approx(h_out.distance_to(P(10, 10)))
    assert (h_in + h_out) * 0.5 == pytest.approx(P(10, 10))
    assert sym.subpaths[0].node_types[1] == NodeType.SYMMETRIC


def test_smooth_between_lines_creates_curves():
    data = parse_path_data("M 0,0 L 10,10 L 20,0")
    smooth = set_node_types(data, {(0, 1)}, NodeType.SMOOTH)
    h_in, h_out = node_handles(smooth, (0, 1))
    assert h_in.y == pytest.approx(10) and h_out.y == pytest.approx(10)
    assert all(isinstance(s, Cubic) for s in smooth.subpaths[0].segments)


def test_end_nodes_keep_their_type():
    data = parse_path_data("M 0,0 L 10,10 L 20,0")
    assert set_node_types(data, {(0, 0)}, NodeType.SMOOTH) == data.with_node_types(None)


def test_segments_to_curve_and_back():
    data = parse_path_data("M 0,0 L 30,0 L 30,30")
    curved = set_segments_kind(data, {(0, 0), (0, 1)}, curve=True)
    assert d(curved) == "M 0,0 C 10,0 20,0 30,0 L 30,30"
    assert d(set_segments_kind(curved, {(0, 0), (0, 1)}, curve=False)) == "M 0,0 L 30,0 L 30,30"


# --- insert / delete ---------------------------------------------------------------


def test_insert_node_keeps_shape():
    data = parse_path_data("M 0,0 C 0,10 10,10 10,0")
    new, ref = insert_node(data, 0, 0, 0.5)
    assert ref == (0, 1)
    sp = new.subpaths[0]
    assert sp.node_count == 3
    assert sp.nodes()[1] == P(5, 7.5)
    original = data.subpaths[0].segments[0]
    assert sp.segments[0].point_at(0.5) == pytest.approx(original.point_at(0.25))


def test_insert_midpoints_on_closed_path():
    data = parse_path_data("M 0,0 L 10,0 L 10,10 Z")
    new, sel = insert_midpoints(data, {(0, 0), (0, 1), (0, 2)})
    assert new.subpaths[0].node_count == 6
    assert len(sel) == 6
    assert P(5, 5) in new.subpaths[0].nodes()  # midpoint of the closing segment


def test_delete_line_node_makes_straight_segment():
    data = parse_path_data("M 0,0 L 10,10 L 20,0")
    assert d(delete_nodes(data, {(0, 1)})) == "M 0,0 L 20,0"


def test_delete_curve_node_refits_shape():
    circle = parse_path_data(
        "M 100,0 C 100,55.23 55.23,100 0,100 C -55.23,100 -100,55.23 -100,0 "
        "C -100,-55.23 -55.23,-100 0,-100 C 55.23,-100 100,-55.23 100,0 Z"
    )
    result = delete_nodes(circle, {(0, 1)})
    sp = result.subpaths[0]
    assert sp.closed and sp.node_count == 3
    # The refitted half circle stays close to radius 100.
    assert sp.segments[0].point_at(0.5).length() == pytest.approx(100, abs=5)


def test_delete_end_nodes_and_whole_subpaths():
    data = parse_path_data("M 0,0 L 10,0 L 20,0 M 50,50 L 60,60")
    result = delete_nodes(data, {(0, 0), (1, 1)})
    assert d(result) == "M 10,0 L 20,0"
    assert delete_nodes(data, {(0, 0), (0, 1), (0, 2), (1, 0)}).is_empty()


def test_delete_on_closed_path_wraps_around_start():
    data = parse_path_data("M 0,0 L 10,0 L 10,10 L 0,10 Z")
    result = delete_nodes(data, {(0, 0)})
    sp = result.subpaths[0]
    assert sp.closed and sp.node_count == 3
    assert P(0, 0) not in sp.nodes()


# --- break / join ----------------------------------------------------------------------


def test_break_open_path_in_two():
    data = parse_path_data("M 0,0 L 10,0 L 20,0")
    new, sel = break_nodes(data, {(0, 1)})
    assert d(new) == "M 0,0 L 10,0 M 10,0 L 20,0"
    assert sel == {(0, 1), (1, 0)}


def test_break_closed_path_opens_it():
    data = parse_path_data("M 0,0 L 10,0 L 10,10 Z")
    new, _sel = break_nodes(data, {(0, 1)})
    assert d(new) == "M 10,0 L 10,10 L 0,0 L 10,0"
    assert not new.subpaths[0].closed


def test_join_two_subpaths_by_welding():
    data = parse_path_data("M 0,0 L 10,0 M 12,0 L 20,0")
    result = join_nodes(data, {(0, 1), (1, 0)})
    assert result is not None
    new, sel = result
    assert d(new) == "M 0,0 L 11,0 L 20,0"
    assert sel == {(0, 1)}


def test_join_reverses_subpaths_as_needed():
    data = parse_path_data("M 10,0 L 0,0 M 20,0 L 12,0")
    new, _sel = join_nodes(data, {(0, 0), (1, 1)})
    assert d(new) == "M 0,0 L 11,0 L 20,0"


def test_join_with_segment_and_close():
    data = parse_path_data("M 0,0 L 10,0 M 20,0 L 30,0")
    new, _sel = join_nodes(data, {(0, 1), (1, 0)}, with_segment=True)
    assert d(new) == "M 0,0 L 10,0 L 20,0 L 30,0"
    closed, _ = join_nodes(parse_path_data("M 0,0 L 10,0 L 10,10"), {(0, 0), (0, 2)}, True)
    assert d(closed) == "M 0,0 L 10,0 L 10,10 Z"
    welded, sel = join_nodes(parse_path_data("M 0,0 L 10,0 L 10,10 L 0,2"), {(0, 0), (0, 3)})
    assert d(welded) == "M 0,1 L 10,0 L 10,10 Z"
    assert sel == {(0, 0)}


def test_join_needs_two_end_nodes():
    data = parse_path_data("M 0,0 L 10,0 L 20,0")
    assert join_nodes(data, {(0, 1), (0, 2)}) is None
    assert isinstance(parse_path_data("M 0,0 L 1,1").subpaths[0].segments[0], Line)
