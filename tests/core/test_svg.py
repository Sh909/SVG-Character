from pathlib import Path

import pytest
from lxml import etree
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

from chareditor.core.document import Document, Group, Layer
from chareditor.core.elements import Ellipse, Polygon, Rect, Star, Text
from chareditor.core.elements import Path as PathElement
from chareditor.core.geometry.path import NodeType
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.project import serializer
from chareditor.core.style import (
    Color,
    FillRule,
    GradientStop,
    LinearGradient,
    LineCap,
    LineJoin,
    RadialGradient,
    Spread,
    Style,
    default_gradient,
)
from chareditor.core.svg.attributes import parse_color, parse_length, parse_style, parse_transform
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.core.svg.importer import (
    SODIPODI_NS,
    SvgImportError,
    import_svg,
    import_svg_bytes,
    layers_as_groups,
)
from chareditor.core.svg.path_data import parse_path_data
from chareditor.render.offscreen import render_to_image

FIXTURE = Path(__file__).parent.parent / "fixtures" / "svg" / "inkscape_character.svg"
MM = 96 / 25.4


def svg(body: str, attrs: str = 'width="100" height="100"') -> bytes:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f"{attrs}>{body}</svg>"
    ).encode()


def only_element(body: str):
    doc = import_svg_bytes(svg(body)).document
    (layer,) = doc.layers()
    (element,) = layer.children
    return element


# --- attribute parsing ----------------------------------------------------------------


def test_lengths_and_units():
    assert parse_length("10") == 10
    assert parse_length("1in") == 96
    assert parse_length("25.4mm") == pytest.approx(96)
    assert parse_length("50%", reference=300) == 150
    assert parse_length("junk", default=7) == 7


def test_transform_lists():
    t = parse_transform("translate(10, 20) rotate(90) scale(2)")
    assert t.map((1, 0)) == pytest.approx(Point(10, 22))
    assert parse_transform("rotate(90 5 5)").map((5, 5)) == pytest.approx(Point(5, 5))
    assert parse_transform("matrix(1 0 0 1 3 4)") == Transform.translate(3, 4)
    assert parse_transform("bogus(1) translate(1)") == Transform.translate(1)


def test_colors():
    assert parse_color("#f00") == Color(255, 0, 0)
    assert parse_color("#FF000080") == Color(255, 0, 0, 128)
    assert parse_color("rgb(10%, 20%, 30%)") == Color(26, 51, 77)
    assert parse_color("rgba(1,2,3,0.5)") == Color(1, 2, 3, 128)
    assert parse_color("hsl(240, 100%, 50%)") == Color(0, 0, 255)
    assert parse_color("RebeccaPurple") == Color(102, 51, 153)
    assert parse_color("transparent") == Color(0, 0, 0, 0)
    assert parse_color("nonsense") is None


def test_style_declarations():
    assert parse_style("fill:red; stroke : blue !important;/* c */ ;bad") == {
        "fill": "red",
        "stroke": "blue",
    }


# --- import -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def fixture_import():
    return import_svg(FIXTURE)


def test_fixture_document_and_layers(fixture_import):
    doc = fixture_import.document
    assert doc.width == pytest.approx(100 * MM)
    assert doc.height == pytest.approx(80 * MM)
    layers = doc.layers()
    assert [layer.name for layer in layers] == ["Body", "Head", "Layer 3"]
    assert layers[0].transform.a == pytest.approx(MM)  # viewBox scale
    assert layers[1].locked
    # The nested Inkscape layer became a group.
    assert isinstance(doc.get("sublayer"), Group)


def test_fixture_elements_and_styles(fixture_import):
    doc = fixture_import.document
    torso = doc.get("torso")
    assert isinstance(torso, Rect) and torso.name == "Torso" and torso.corner_radii() == (3, 3)
    assert torso.style.stroke == Color(0x33, 0x33, 0x33)  # inherited from the layer
    assert torso.style.stroke_width == 0.5
    upper = doc.get("upperArm")
    assert isinstance(upper, PathElement)
    assert upper.style.fill == Color(255, 165, 0)  # presentation attribute on the group
    assert upper.style.opacity == 0.5  # group opacity pushed down
    assert upper.data.subpaths[0].node_types == (NodeType.CORNER,) * 4
    hand = doc.get("hand")
    assert hand.data.subpaths[0].closed
    belt = doc.get("belt")
    assert belt.style.stroke_linecap == LineCap.ROUND
    head = doc.get("headShape")
    assert isinstance(head, Ellipse) and head.style.fill == Color(255, 204, 153, 204)
    mouth = doc.get("mouth")
    assert mouth.style.fill is None and mouth.style.stroke_linejoin == LineJoin.ROUND
    assert isinstance(doc.get("hat"), Polygon)
    assert doc.get("hat").style.fill == Color(0, 128, 0)
    assert not doc.get("hidden").visible
    clone = doc.get("eye2")
    assert isinstance(clone, Group) and clone.transform == Transform.translate(28, 16)


def test_fixture_gradients(fixture_import):
    doc = fixture_import.document
    g = doc.get("torso").style.fill
    assert isinstance(g, LinearGradient)
    assert (g.x1, g.x2) == (10, 40)
    assert g.stops[1].color == Color(0xCC, 0x88, 0x55, 128)  # stops from the href'd gradient
    eye = doc.get("eye").style.fill
    assert isinstance(eye, RadialGradient)
    # objectBoundingBox units: the transform maps the unit square onto the bbox.
    assert eye.transform.map((0, 0)) == pytest.approx(Point(20, 14.5))
    assert eye.transform.map((1, 1)) == pytest.approx(Point(24, 17.5))
    assert eye.stops[1].color == Color(0, 0, 128)


def test_fixture_warnings(fixture_import):
    text = " | ".join(fixture_import.warnings)
    assert "opacity" in text
    clipped = next(n for n in fixture_import.document.walk() if n.id == "clipped")
    assert isinstance(clipped.clip, Rect) and clipped.clip.width == 10
    labels = [n for n in fixture_import.document.walk() if isinstance(n, Text)]
    assert [t.text for t in labels] == ["Hi"]


def test_compact_path_and_errors_are_tolerated():
    path = only_element('<path d="M0,0L10,0 10,10z M 5 5 L 6 X" style="fill:none;stroke:red"/>')
    assert len(path.data.subpaths) == 2
    doc = import_svg_bytes(svg('<path d=""/><rect width="0" height="5"/>')).document
    assert doc.layers()[0].children == []


def test_rect_radius_rules_and_defaults():
    rect = only_element('<rect width="10" height="10" ry="2"/>')
    assert (rect.rx, rect.ry) == (0, 2)
    assert rect.corner_radii() == (2, 2)
    assert rect.style.fill == Color(0, 0, 0)  # SVG default fill
    assert rect.style.stroke is None


def test_fill_rule_and_currentcolor():
    p = only_element(
        '<path d="M0,0 L1,0 L1,1 Z" fill-rule="evenodd" color="lime" fill="currentColor"/>'
    )
    assert p.style.fill_rule == FillRule.EVENODD
    assert p.style.fill == Color(0, 255, 0)


def test_viewbox_with_aspect_ratio():
    doc = import_svg_bytes(
        svg("<rect width='10' height='10'/>", 'width="200" height="100" viewBox="0 0 10 10"')
    ).document
    t = doc.layers()[0].transform
    assert t.map((0, 0)) == pytest.approx(Point(50, 0))  # centered, scale 10
    assert t.map((10, 10)) == pytest.approx(Point(150, 100))


def test_invalid_documents():
    with pytest.raises(SvgImportError):
        import_svg_bytes(b"<html/>")
    with pytest.raises(SvgImportError):
        import_svg_bytes(b"")


def test_layers_as_groups(fixture_import):
    doc = import_svg(FIXTURE).document
    groups = layers_as_groups(doc)
    assert [g.name for g in groups] == ["Body", "Head", "Layer 3"]
    assert doc.layers() == []
    assert all(g.parent is None for g in groups)


# --- export -----------------------------------------------------------------------------


def sample_document() -> Document:
    doc = Document(width=120, height=90)
    body = Layer(id="body", name="Body")
    doc.append(body)
    body.append(
        Rect(id="r", name="Torso", x=10, y=20, width=40, height=50, rx=4,
             style=Style(fill=default_gradient("linear", BBox(10, 20, 40, 50), Color(200, 50, 50)),
                         stroke=Color(0, 0, 0, 128), stroke_width=2,
                         stroke_linecap=LineCap.ROUND, stroke_linejoin=LineJoin.BEVEL))
    )  # fmt: skip
    arm = Group(id="arm", name="Arm", transform=Transform.rotate(20, 60, 30))
    body.append(arm)
    arm.append(
        PathElement(
            id="p",
            data=parse_path_data("M 55,25 C 70,20 80,40 70,50 Q 60,60 55,45 Z").with_node_types(
                "czsc"
            ),
            style=Style(fill=Color(50, 150, 250), stroke=None, fill_rule=FillRule.EVENODD),
        )
    )
    head = Layer(id="head", name="Head", locked=True)
    doc.append(head)
    radial = RadialGradient(
        stops=(GradientStop(0, Color(255, 255, 255)), GradientStop(1, Color(0, 120, 0))),
        spread=Spread.REFLECT, cx=90, cy=30, r=15, fx=85, fy=25,
        transform=Transform.scale(1, 1.2, 90, 30),
    )  # fmt: skip
    head.append(Ellipse(id="e", cx=90, cy=30, rx=20, ry=15, style=Style(fill=radial, opacity=0.8)))
    head.append(Polygon(id="poly", points=[Point(80, 60), Point(110, 60), Point(95, 85)]))
    head.append(Rect(id="hidden", x=0, y=0, width=5, height=5, visible=False))
    return doc


def test_export_structure():
    root = etree.fromstring(export_svg_bytes(sample_document()))
    ns = {
        "svg": "http://www.w3.org/2000/svg",
        "inkscape": "http://www.inkscape.org/namespaces/inkscape",
    }
    layers = root.findall("svg:g", ns)
    assert [g.get("{http://www.inkscape.org/namespaces/inkscape}label") for g in layers] == [
        "Body",
        "Head",
    ]
    path = root.find(".//svg:path", ns)
    assert path.get(f"{{{SODIPODI_NS}}}nodetypes") == "czsc"
    assert root.find(".//svg:linearGradient", ns).get("gradientUnits") == "userSpaceOnUse"
    assert "display:none" in root.find(".//svg:rect[@id='hidden']", ns).get("style")
    assert layers[1].get(f"{{{SODIPODI_NS}}}insensitive") == "true"


def test_export_import_round_trip_is_lossless():
    doc = sample_document()
    again = import_svg_bytes(export_svg_bytes(doc)).document
    assert serializer.document_to_dict(again) == serializer.document_to_dict(doc)


def test_star_exports_as_polygon():
    doc = Document.new(50, 50)
    doc.layers()[0].append(Star(id="s", cx=25, cy=25, radius=20, corners=5))
    again = import_svg_bytes(export_svg_bytes(doc)).document
    star = again.get("s")
    assert isinstance(star, Polygon) and len(star.points) == 10


def _render_svg(data: bytes, width: int, height: int) -> QImage:
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(data).render(painter, QRectF(0, 0, width, height))
    painter.end()
    return image


def _difference(a: QImage, b: QImage) -> float:
    total = 0
    for y in range(0, a.height(), 2):
        for x in range(0, a.width(), 2):
            ca, cb = a.pixelColor(x, y), b.pixelColor(x, y)
            total += sum(abs(u - v) for u, v in zip(ca.getRgb(), cb.getRgb(), strict=True))
    return total / ((a.width() // 2) * (a.height() // 2) * 4 * 255)


def test_exported_svg_renders_like_the_editor():
    """An independent SVG renderer (QtSvg) draws the export like our canvas does."""
    doc = sample_document()
    ours = render_to_image(doc)
    theirs = _render_svg(export_svg_bytes(doc), ours.width(), ours.height())
    assert _difference(ours, theirs) < 0.01
