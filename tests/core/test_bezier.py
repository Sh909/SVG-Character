import itertools
import math

import pytest

from chareditor.core.geometry.bezier import Cubic, Line, Quadratic
from chareditor.core.geometry.transform import Point, Transform

P = Point

# Quarter circle approximation (kappa) from (100, 0) to (0, 100), radius 100.
K = 0.5522847498 * 100
QUARTER = Cubic(P(100, 0), P(100, K), P(K, 100), P(0, 100))


def approx_point(p: Point, x: float, y: float, eps: float = 1e-9) -> None:
    assert p.x == pytest.approx(x, abs=eps)
    assert p.y == pytest.approx(y, abs=eps)


def test_endpoints_and_midpoint():
    c = Cubic(P(0, 0), P(0, 10), P(10, 10), P(10, 0))
    approx_point(c.point_at(0), 0, 0)
    approx_point(c.point_at(1), 10, 0)
    approx_point(c.point_at(0.5), 5, 7.5)
    q = Quadratic(P(0, 0), P(5, 10), P(10, 0))
    approx_point(q.point_at(0.5), 5, 5)
    approx_point(Line(P(0, 0), P(10, 20)).point_at(0.25), 2.5, 5)


@pytest.mark.parametrize(
    "seg",
    [
        Line(P(1, 2), P(9, -4)),
        Quadratic(P(0, 0), P(5, 10), P(10, 0)),
        Cubic(P(0, 0), P(-5, 20), P(30, -10), P(10, 5)),
    ],
)
def test_split_halves_match_original(seg):
    t = 0.3
    first, second = seg.split(t)
    assert first.end == second.start
    for u in (0.0, 0.25, 0.5, 1.0):
        a = first.point_at(u)
        b = seg.point_at(u * t)
        approx_point(a, b.x, b.y)
        c = second.point_at(u)
        d = seg.point_at(t + u * (1 - t))
        approx_point(c, d.x, d.y)


def test_derivative_matches_finite_difference():
    c = Cubic(P(0, 0), P(-5, 20), P(30, -10), P(10, 5))
    h = 1e-6
    for t in (0.1, 0.5, 0.9):
        fd = (c.point_at(t + h) - c.point_at(t - h)) * (1 / (2 * h))
        approx_point(c.derivative_at(t), fd.x, fd.y, 1e-4)


def test_bbox_uses_extrema_not_control_points():
    c = Cubic(P(0, 0), P(0, 10), P(10, 10), P(10, 0))
    box = c.bbox()
    assert (box.x, box.y, box.width) == (0, 0, 10)
    assert box.height == pytest.approx(7.5)
    assert c.control_bbox().height == 10
    q = Quadratic(P(0, 0), P(5, 10), P(10, 0))
    assert q.bbox().height == pytest.approx(5)


def test_lengths():
    assert Line(P(0, 0), P(3, 4)).length() == 5
    assert QUARTER.length() == pytest.approx(math.pi * 50, rel=1e-3)
    # A straight cubic has the length of its chord.
    straight = Line(P(0, 0), P(10, 0)).to_cubic()
    assert straight.length() == pytest.approx(10)


def test_quadratic_degree_elevation_is_exact():
    q = Quadratic(P(0, 0), P(5, 10), P(10, 0))
    c = q.to_cubic()
    for t in (0.0, 0.2, 0.5, 0.8, 1.0):
        a, b = q.point_at(t), c.point_at(t)
        approx_point(a, b.x, b.y)


def test_reversed_and_transformed():
    c = Cubic(P(0, 0), P(1, 2), P(3, 4), P(5, 6))
    r = c.reversed()
    approx_point(r.point_at(0.3), *c.point_at(0.7))
    t = Transform.translate(10, 0) @ Transform.scale(2)
    moved = c.transformed(t)
    approx_point(moved.point_at(0.4), *t.map(c.point_at(0.4)))


def test_nearest_t():
    line = Line(P(0, 0), P(10, 0))
    assert line.nearest_t((3, 5)) == pytest.approx(0.3)
    assert line.nearest_t((-4, 1)) == 0.0
    # Point on the arc diagonal: nearest point is at the middle of the quarter circle.
    t = QUARTER.nearest_t((200, 200))
    p = QUARTER.point_at(t)
    assert p.x == pytest.approx(p.y, abs=1e-6)
    assert QUARTER.distance_to(p) == pytest.approx(0, abs=1e-9)


def test_tangent_falls_back_to_chord_for_degenerate_handles():
    c = Cubic(P(0, 0), P(0, 0), P(10, 0), P(10, 0))
    approx_point(c.tangent_at(0), 1, 0)


def test_flatten_respects_tolerance():
    pts = QUARTER.flatten(0.1)
    assert pts[0] == QUARTER.start
    assert pts[-1] == QUARTER.end
    assert len(pts) > 4
    for a, b in itertools.pairwise(pts):
        mid = Point((a.x + b.x) / 2, (a.y + b.y) / 2)
        assert abs(mid.length() - 100) < 0.2
