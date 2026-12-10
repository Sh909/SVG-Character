import math

import pytest

from chareditor.core.geometry.transform import BBox, Point, Transform


def approx_point(p: Point, x: float, y: float) -> None:
    assert p.x == pytest.approx(x, abs=1e-9)
    assert p.y == pytest.approx(y, abs=1e-9)


def test_translate_scale_rotate_map():
    approx_point(Transform.translate(5, -2).map((1, 1)), 6, -1)
    approx_point(Transform.scale(2, 3).map((1, 1)), 2, 3)
    approx_point(Transform.rotate(90).map((1, 0)), 0, 1)


def test_scale_and_rotate_around_center_keep_center_fixed():
    approx_point(Transform.scale(3, 0.5, 10, 20).map((10, 20)), 10, 20)
    approx_point(Transform.rotate(37, 4, 5).map((4, 5)), 4, 5)


def test_composition_order_applies_right_first():
    t = Transform.translate(10, 0) @ Transform.scale(2)
    approx_point(t.map((1, 1)), 12, 2)


def test_inverse_round_trip():
    t = Transform.translate(3, 4) @ Transform.rotate(30) @ Transform.scale(2, 0.5)
    assert (t @ t.inverted()).is_identity(1e-9)
    p = Point(7.5, -3)
    approx_point(t.inverted().map(t.map(p)), p.x, p.y)


def test_singular_inverse_raises():
    with pytest.raises(ValueError):
        Transform.scale(0, 1).inverted()


@pytest.mark.parametrize(
    ("tx", "ty", "rot", "sx", "sy", "skew"),
    [(0, 0, 0, 1, 1, 0), (5, -3, 30, 2, 0.5, 0), (1, 2, -120, 1.5, 3, 10), (0, 0, 45, 1, -1, 0)],
)
def test_decompose_compose_round_trip(tx, ty, rot, sx, sy, skew):
    from chareditor.core.geometry.transform import Decomposition

    t = Transform.compose(Decomposition(tx, ty, rot, sx, sy, skew))
    assert Transform.compose(t.decompose()).almost_equal(t, 1e-9)


def test_decompose_rotation_value():
    d = (Transform.translate(1, 2) @ Transform.rotate(30) @ Transform.scale(2)).decompose()
    assert d.rotation == pytest.approx(30)
    assert d.scale_x == pytest.approx(2)
    assert d.scale_y == pytest.approx(2)
    assert (d.translate_x, d.translate_y) == (pytest.approx(1), pytest.approx(2))


def test_map_rect_is_bounding_box():
    box = Transform.rotate(45).map_rect(BBox(0, 0, 2, 2))
    assert box.width == pytest.approx(2 * math.sqrt(2))


def test_bbox_helpers():
    a = BBox(0, 0, 10, 10)
    assert a.contains_rect(BBox(1, 1, 2, 2))
    assert not a.contains_rect(BBox(5, 5, 10, 10))
    assert a.intersects(BBox(5, 5, 10, 10))
    assert a.united(BBox(20, 20, 1, 1)) == BBox(0, 0, 21, 21)
