import math

import pytest

from chareditor.core.document import Document
from chareditor.core.elements import Spiral
from chareditor.core.geometry.transform import Transform
from chareditor.core.project import serializer
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.core.svg.importer import import_svg_bytes


def spiral(**kw: float) -> Spiral:
    return Spiral(**({"cx": 50, "cy": 60, "radius": 40, "revolutions": 2.5} | kw))


def test_outline_follows_inkscape_formula():
    s = spiral(argument=0.3, expansion=1.2, t0=0.1)
    (sub,) = s.outline().subpaths
    assert not sub.closed
    start, end = sub.start, sub.segments[-1].end
    assert start.distance_to(s.point_at(0.1)) < 1e-9
    assert end.distance_to(s.point_at(1.0)) < 1e-9
    assert end.distance_to((50 + 40 * math.cos(2 * math.pi * 2.5 + 0.3),
                            60 + 40 * math.sin(2 * math.pi * 2.5 + 0.3))) < 1e-9  # fmt: skip
    assert len(sub.segments) == math.ceil(0.9 * 2.5 * 16)


@pytest.mark.parametrize("t", [0.13, 0.5, 0.77])
def test_outline_approximation_is_close(t):
    s = spiral()
    (sub,) = s.outline().subpaths
    n = len(sub.segments)
    i = min(int(t * n), n - 1)
    seg = sub.segments[i]
    local = t * n - i
    assert seg.point_at(local).distance_to(s.point_at(t)) < 0.05


def test_center_with_low_expansion_has_finite_outline():
    (sub,) = spiral(expansion=0.5).outline().subpaths
    assert all(math.isfinite(seg.end.x) for seg in sub.segments)


def test_similarity_transform_is_folded_into_parameters():
    s = spiral()
    props = s.transformed_properties(Transform.rotate(90, 50, 60) @ Transform.scale(2, 2, 50, 60))
    assert props["transform"].is_identity()
    assert props["radius"] == pytest.approx(80)
    assert props["argument"] == pytest.approx(math.pi / 2)
    assert (props["cx"], props["cy"]) == (pytest.approx(50), pytest.approx(60))
    skew = s.transformed_properties(Transform.scale(2, 1))
    assert set(skew) == {"transform"}


def test_project_round_trip():
    doc = Document.new(200, 200)
    doc.layers()[0].append(spiral(argument=1.0, t0=0.2))
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    (s,) = loaded.layers()[0].children
    assert isinstance(s, Spiral)
    assert (s.radius, s.revolutions, s.argument, s.t0) == (40, 2.5, 1.0, 0.2)


def test_svg_export_is_an_inkscape_spiral_and_imports_back():
    doc = Document.new(200, 200)
    doc.layers()[0].append(spiral(expansion=1.5, argument=-2.0))
    data = export_svg_bytes(doc)
    assert b'sodipodi:type="spiral"' in data
    (s,) = import_svg_bytes(data).document.layers()[0].children
    assert isinstance(s, Spiral)
    assert (s.cx, s.cy, s.radius, s.revolutions, s.expansion, s.argument) == (
        50, 60, 40, 2.5, 1.5, -2.0,
    )  # fmt: skip
