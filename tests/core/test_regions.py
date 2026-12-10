"""Region geometry used by the Shape Builder, Paint Bucket and Eraser."""

import pytest

from chareditor.core.geometry import path_ops
from chareditor.core.geometry.boolean import BooleanOp, boolean
from chareditor.core.geometry.transform import Point
from chareditor.core.svg.path_data import parse_path_data

SQUARE = parse_path_data("M 0,0 L 100,0 L 100,100 L 0,100 Z")
RIGHT = parse_path_data("M 50,0 L 150,0 L 150,100 L 50,100 Z")
HOLE = parse_path_data("M 40,40 L 60,40 L 60,60 L 40,60 Z")
PAGE = parse_path_data("M -50,-50 L 250,-50 L 250,250 L -50,250 Z")


def area(data):
    return sum(abs(path_ops._signed_area(path_ops._polygon(sp))) for sp in data.subpaths)


def rounded(box):
    return tuple(round(v, 4) for v in (box.x, box.y, box.width, box.height))


def test_contains_point_nonzero_and_holes():
    donut = boolean(BooleanOp.DIFFERENCE, SQUARE, HOLE)
    assert path_ops.contains_point(SQUARE, Point(10, 10))
    assert not path_ops.contains_point(SQUARE, Point(110, 10))
    assert path_ops.contains_point(donut, Point(10, 10))
    assert not path_ops.contains_point(donut, Point(50, 50))
    # Open subpaths are closed implicitly, as when filling.
    triangle = parse_path_data("M 0,0 L 100,0 L 0,100")
    assert path_ops.contains_point(triangle, Point(10, 10))


def test_fracture_two_overlapping_squares_in_three_pieces():
    pieces = path_ops.fracture([(SQUARE, "a"), (RIGHT, "b")])
    boxes = sorted((rounded(p.bbox()), key) for p, key in pieces)
    assert boxes == [
        ((0, 0, 50, 100), "a"),
        ((50, 0, 50, 100), "b"),  # the overlap takes the topmost key
        ((100, 0, 50, 100), "b"),
    ]
    assert sum(area(p) for p, _ in pieces) == pytest.approx(150 * 100)


def test_fracture_splits_disconnected_pieces_and_keeps_holes():
    # A bar across the square splits it into a left and a right part.
    bar = parse_path_data("M 40,-10 L 60,-10 L 60,110 L 40,110 Z")
    pieces = path_ops.fracture([(SQUARE, "s"), (bar, "bar")])
    assert sorted(rounded(p.bbox()) for p, k in pieces if k == "s") == [
        (0, 0, 40, 100),
        (60, 0, 40, 100),
    ]
    # A hole inside the square stays a hole of the outer piece.
    donut_pieces = path_ops.fracture([(SQUARE, "s"), (HOLE, "h")])
    outer = next(p for p, k in donut_pieces if k == "s")
    assert len(outer.subpaths) == 2
    assert not path_ops.contains_point(outer, Point(50, 50))


def test_fracture_skips_empty_operands():
    assert path_ops.fracture([]) == []
    pieces = path_ops.fracture([(parse_path_data(""), "e"), (SQUARE, "s")])
    assert [k for _, k in pieces] == ["s"]


def test_component_at():
    two = parse_path_data("M 0,0 L 10,0 L 10,10 Z M 20,0 L 30,0 L 30,10 Z")
    found = path_ops.component_at(two, Point(28, 5))
    assert found is not None and rounded(found.bbox()) == (20, 0, 10, 10)
    assert path_ops.component_at(two, Point(15, 5)) is None


def test_region_at_on_a_shape_is_its_visible_part():
    region = path_ops.region_at(Point(10, 50), [SQUARE, RIGHT], PAGE)
    assert region is not None and rounded(region.bbox()) == (0, 0, 50, 100)
    region = path_ops.region_at(Point(75, 50), [SQUARE, RIGHT], PAGE)
    assert region is not None and rounded(region.bbox()) == (50, 0, 100, 100)


def test_region_at_empty_space_inside_a_ring():
    ring = boolean(BooleanOp.DIFFERENCE, SQUARE, HOLE)
    region = path_ops.region_at(Point(50, 50), [ring], PAGE)
    assert region is not None and rounded(region.bbox()) == (40, 40, 20, 20)
    # Outside everything the region is the page minus the shapes.
    outside = path_ops.region_at(Point(200, 200), [ring], PAGE)
    assert outside is not None and rounded(outside.bbox()) == (-50, -50, 300, 300)
    assert not path_ops.contains_point(outside, Point(50, 50))
    assert path_ops.region_at(Point(500, 500), [ring], PAGE) is None
