import pytest

from chareditor.core.document import Document
from chareditor.core.elements import Path, Rect
from chareditor.core.geometry.transform import BBox, Transform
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
    paint_color,
)
from chareditor.core.svg.path_data import parse_path_data
from chareditor.render.offscreen import render_to_image

RED, BLUE = Color(255, 0, 0), Color(0, 0, 255)
STOPS = (GradientStop(0.0, RED), GradientStop(1.0, BLUE))


def test_style_dict_round_trip_with_gradients():
    style = Style(
        fill=RadialGradient(
            stops=STOPS, spread=Spread.REFLECT, cx=5, cy=6, r=7, fx=4, fy=6,
            transform=Transform.scale(2, 1),
        ),
        stroke=LinearGradient(stops=STOPS, x1=0, y1=0, x2=10, y2=0),
        stroke_linecap=LineCap.ROUND,
        stroke_linejoin=LineJoin.BEVEL,
        stroke_miterlimit=8,
        fill_rule=FillRule.EVENODD,
    )  # fmt: skip
    assert Style.from_dict(style.to_dict()) == style


def test_old_style_dict_still_loads():
    old = {"fill": "#ff0000ff", "stroke": None, "stroke_width": 2, "opacity": 1}
    style = Style.from_dict(old)
    assert style.fill == RED
    assert style.stroke_linecap == LineCap.BUTT
    assert style.fill_rule == FillRule.NONZERO


def test_color_at_interpolates_stops():
    g = LinearGradient(stops=(GradientStop(1.0, BLUE), GradientStop(0.0, RED)))
    assert g.color_at(-1) == RED
    assert g.color_at(0.5) == Color(128, 0, 128)
    assert g.color_at(2) == BLUE
    assert paint_color(g) == RED


def test_default_gradients_span_the_box():
    box = BBox(10, 20, 100, 40)
    linear = default_gradient("linear", box, RED)
    assert (linear.x1, linear.x2, linear.y1) == (10, 110, 40)
    assert linear.stops[-1].color == RED.with_alpha(0)
    radial = default_gradient("radial", box, RED)
    assert (radial.cx, radial.cy, radial.r) == (60, 40, 50)


def test_baking_a_transform_moves_the_gradient():
    g = LinearGradient(stops=STOPS, x1=0, y1=0, x2=10, y2=0)
    rect = Rect(width=10, height=10, style=Style(fill=g))
    props = rect.transformed_properties(Transform.translate(50, 0) @ Transform.scale(2))
    new_fill = props["style"].fill
    assert isinstance(new_fill, LinearGradient)
    assert new_fill.transform.map(new_fill.start) == (50, 0)
    assert new_fill.transform.map(new_fill.end) == (70, 0)


def test_project_round_trip_with_gradient():
    doc = Document.new()
    doc.layers()[0].append(Rect(id="r", width=5, height=5, style=Style(fill=default_gradient(
        "radial", BBox(0, 0, 5, 5), RED))))  # fmt: skip
    data = serializer.document_to_dict(doc)
    again = serializer.document_from_dict(data)
    assert again.get("r").style == doc.get("r").style


def render_rect(style, size=40):
    doc = Document.new(size, size)
    doc.layers()[0].append(Rect(x=0, y=0, width=size, height=size, style=style))
    return render_to_image(doc)


def test_linear_gradient_renders_from_red_to_blue():
    g = LinearGradient(stops=STOPS, x1=0, y1=0, x2=40, y2=0)
    image = render_rect(Style(fill=g, stroke=None))
    left, right = image.pixelColor(1, 20), image.pixelColor(38, 20)
    assert left.red() > 230 and left.blue() < 25
    assert right.blue() > 230 and right.red() < 25


def test_gradient_transform_is_applied():
    # Vertical gradient obtained by rotating a horizontal one 90° around (20, 20).
    g = LinearGradient(
        stops=STOPS, x1=0, y1=20, x2=40, y2=20, transform=Transform.rotate(90, 20, 20)
    )
    image = render_rect(Style(fill=g, stroke=None))
    assert image.pixelColor(20, 1).red() > 230
    assert image.pixelColor(20, 38).blue() > 230


def test_radial_gradient_center_and_edge():
    g = RadialGradient(stops=STOPS, cx=20, cy=20, r=20, fx=20, fy=20)
    image = render_rect(Style(fill=g, stroke=None))
    assert image.pixelColor(20, 20).red() > 230
    assert image.pixelColor(0, 0).blue() > 230  # outside the radius: padded with the last stop


def test_round_cap_extends_line_end():
    doc = Document.new(40, 20)
    line = parse_path_data("M 10,10 L 30,10")
    for cap in (LineCap.BUTT, LineCap.ROUND):
        doc.layers()[0].children.clear()
        doc.layers()[0].append(
            Path(data=line, style=Style(fill=None, stroke=RED, stroke_width=8, stroke_linecap=cap))
        )
        image = render_to_image(doc)
        beyond = image.pixelColor(33, 10).alpha()
        assert (beyond > 200) if cap == LineCap.ROUND else (beyond == 0)


def test_evenodd_leaves_hole():
    d = "M 2,2 L 38,2 L 38,38 L 2,38 Z M 12,12 L 28,12 L 28,28 L 12,28 Z"
    doc = Document.new(40, 40)
    doc.layers()[0].append(
        Path(
            data=parse_path_data(d), style=Style(fill=RED, stroke=None, fill_rule=FillRule.EVENODD)
        )
    )
    image = render_to_image(doc)
    assert image.pixelColor(20, 20).alpha() == 0
    assert image.pixelColor(6, 6).red() == 255


def test_paint_color_of_none_and_flat():
    assert paint_color(None) is None
    assert paint_color(RED) == RED
    with pytest.raises(ValueError):
        Color(300, 0, 0)
