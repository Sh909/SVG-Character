"""Gradients bent by meshes: the colours must go where the shape goes."""

import pytest
from PySide6.QtGui import QImage

from chareditor.core.animation import Animation, Interpolation, MeshKey
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.commands.history import History
from chareditor.core.commands.mesh_cmds import MeshError, apply_mesh, create_mesh, set_mesh_offsets
from chareditor.core.commands.structure_cmds import group_nodes
from chareditor.core.document import Document
from chareditor.core.elements import Ellipse, Rect
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.gradient_bands import MAX_BANDS, bent_bands
from chareditor.core.rig import animation_display
from chareditor.core.style import Color, GradientStop, LinearGradient, RadialGradient, Spread, Style
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.core.svg.importer import import_svg_bytes
from chareditor.render.offscreen import render_to_image

RED, BLUE, WHITE = Color(255, 0, 0), Color(0, 0, 255), Color(255, 255, 255)
STOPS = (GradientStop(0.0, RED), GradientStop(1.0, BLUE))
ACROSS = LinearGradient(stops=STOPS, x1=50, y1=0, x2=150, y2=0)


def scene(style: Style):
    doc = Document.new(300, 300)
    rect = Rect(id="r", x=50, y=50, width=100, height=100, style=style)
    doc.layers()[0].append(rect)
    return doc, History(doc), rect


def bend(doc, history, node_id="r", rows=2, cols=2, move=(0.0, 0.0), points=None):
    history.execute(create_mesh(doc, node_id, rows, cols))
    count = (rows + 1) * (cols + 1)
    offsets = [Point(*move)] * count
    for index, offset in (points or {}).items():
        offsets[index] = Point(*offset)
    history.execute(set_mesh_offsets(doc, node_id, tuple(offsets)))


def difference(a: QImage, b: QImage, margin: int = 4) -> int:
    """How many pixels change visibly, leaving out the edges of the shapes. A band's edge can
    fall one pixel away from where a real gradient turns, which only a hard stop can show."""
    changed = 0
    for y in range(margin, a.height() - margin):
        for x in range(margin, a.width() - margin):
            around = (
                a.pixelColor(x + dx, y + dy).alpha()
                for dx in (-margin, margin)
                for dy in (-margin, margin)
            )
            if min(around) == 0:
                continue
            p, q = a.pixelColor(x, y), b.pixelColor(x, y)
            worst = max(
                abs(p.red() - q.red()),
                abs(p.green() - q.green()),
                abs(p.blue() - q.blue()),
                abs(p.alpha() - q.alpha()),
            )
            changed += worst > 8
    return changed


GRADIENTS = {
    "linear": ACROSS,
    "diagonal": LinearGradient(stops=STOPS, x1=50, y1=50, x2=150, y2=150),
    "three stops": LinearGradient(
        stops=(*STOPS[:1], GradientStop(0.3, WHITE), STOPS[1]), x1=50, y1=0, x2=150, y2=0
    ),
    "hard stop": LinearGradient(
        stops=(
            GradientStop(0.0, RED),
            GradientStop(0.5, RED),
            GradientStop(0.5, BLUE),
            GradientStop(1.0, BLUE),
        ),
        x1=50,
        y1=0,
        x2=150,
        y2=0,
    ),
    "repeat": LinearGradient(stops=STOPS, spread=Spread.REPEAT, x1=50, y1=0, x2=80, y2=0),
    "reflect": LinearGradient(stops=STOPS, spread=Spread.REFLECT, x1=50, y1=0, x2=80, y2=0),
    "pad past its ends": LinearGradient(stops=STOPS, x1=90, y1=0, x2=110, y2=0),
    "transparent": LinearGradient(
        stops=(GradientStop(0.0, RED), GradientStop(1.0, RED.with_alpha(0))),
        x1=50,
        y1=0,
        x2=150,
        y2=0,
    ),
    "gradient transform": LinearGradient(
        stops=STOPS, x1=0, y1=0, x2=50, y2=0, transform=Transform.translate(50, 0)
    ),
    "radial": RadialGradient(stops=STOPS, cx=100, cy=100, r=50, fx=100, fy=100),
    "radial, focus off centre": RadialGradient(stops=STOPS, cx=100, cy=100, r=50, fx=80, fy=90),
    "radial reflect": RadialGradient(
        stops=STOPS, spread=Spread.REFLECT, cx=100, cy=100, r=20, fx=100, fy=100
    ),
}


@pytest.mark.parametrize("gradient", GRADIENTS.values(), ids=GRADIENTS.keys())
def test_moving_the_whole_mesh_shows_the_gradient_moved_and_otherwise_the_same(gradient):
    """Every point of the mesh moved alike is a plain move, so what the bands paint can be
    compared pixel by pixel with what the renderer paints for the real gradient."""
    style = Style(fill=gradient, stroke=None)
    doc, history, _rect = scene(style)
    bend(doc, history, move=(40.0, 25.0))
    bent = render_to_image(doc)

    other, _h, rect = scene(style)
    rect.transform = Transform.translate(40.0, 25.0)
    assert difference(bent, render_to_image(other)) <= 100  # one column of the 100 px shape


def test_the_colours_follow_the_bend():
    """A column of the grid pushed sideways takes its colour with it."""
    doc, history, _rect = scene(Style(fill=ACROSS, stroke=None))
    # Middle row, right of centre: pulled to the left, so the blue side moves in.
    bend(doc, history, rows=2, cols=2, points={3: (-30.0, 0.0), 4: (-30.0, 0.0), 5: (-30.0, 0.0)})
    image = render_to_image(doc)
    moved = image.pixelColor(100, 100)
    top = image.pixelColor(100, 53)
    assert moved.blue() > top.blue() + 40  # at the middle row, more blue than at the top


def test_no_background_shows_between_bands_at_any_zoom():
    gradient = RadialGradient(stops=STOPS, cx=100, cy=100, r=50, fx=100, fy=100)
    for style in (Style(fill=ACROSS, stroke=None), Style(fill=gradient, stroke=None)):
        doc, history, _rect = scene(style)
        bend(doc, history, rows=3, cols=3, points={5: (15.0, 12.0), 10: (-12.0, 9.0)})
        for scale in (0.7, 1.0, 1.3, 2.0, 3.7):
            image = render_to_image(doc, scale)
            for y in range(round(70 * scale), round(130 * scale)):
                for x in range(round(70 * scale), round(130 * scale)):
                    assert image.pixelColor(x, y).alpha() == 255, (scale, x, y)


def test_the_edge_of_the_shape_stays_smooth():
    doc, history, _rect = scene(Style(fill=ACROSS, stroke=None))
    bend(doc, history, rows=2, cols=2, points={1: (0.0, -30.0)})
    image = render_to_image(doc)
    partial = {
        image.pixelColor(x, y).alpha()
        for y in range(15, 55)
        for x in range(55, 145)
        if 0 < image.pixelColor(x, y).alpha() < 255
    }
    assert len(partial) > 5


def test_group_mesh_bends_the_gradients_of_all_its_objects_as_one():
    doc = Document.new(300, 300)
    layer = doc.layers()[0]
    left = LinearGradient(stops=STOPS, x1=50, y1=0, x2=100, y2=0)
    right = RadialGradient(stops=STOPS, cx=135, cy=100, r=30, fx=135, fy=100)
    layer.append(
        Rect(id="a", x=50, y=50, width=50, height=100, style=Style(fill=left, stroke=None))
    )
    layer.append(
        Ellipse(id="b", cx=135, cy=100, rx=25, ry=50, style=Style(fill=right, stroke=None))
    )
    history = History(doc)
    command, group = group_nodes(doc, ["a", "b"])
    history.execute(command)
    bend(doc, history, group, move=(30.0, 20.0))
    for element in doc.get(group).children:
        bands = bent_bands(element, element.style.fill)
        assert bands is not None
    bent = render_to_image(doc)

    other = Document.new(300, 300)
    layer = other.layers()[0]
    layer.append(
        Rect(
            id="a",
            x=50,
            y=50,
            width=50,
            height=100,
            transform=Transform.translate(30, 20),
            style=Style(fill=left, stroke=None),
        )
    )
    layer.append(
        Ellipse(
            id="b",
            cx=135,
            cy=100,
            rx=25,
            ry=50,
            transform=Transform.translate(30, 20),
            style=Style(fill=right, stroke=None),
        )
    )
    assert difference(bent, render_to_image(other)) == 0


def test_a_moved_group_and_a_scaled_shape_keep_bands_on_the_shape():
    """Bands reach the shape in its own coordinates, whatever transforms are above it."""
    style = Style(fill=ACROSS, stroke=None)
    doc, history, rect = scene(style)
    command, group = group_nodes(doc, ["r"])
    history.execute(command)
    history.execute(SetProperties(group, {"transform": Transform.scale(1.5)}))
    bend(doc, history, group, rows=2, cols=2, move=(10.0, 0.0))
    bands = bent_bands(rect, rect.style.fill)
    assert bands is not None
    # 10 units in the group are 10 units in the element, which has no transform of its own.
    rest_x = min(p.x for p in bands.line(0))
    assert rest_x == pytest.approx(50 - 5 - 1 + 10, abs=1.0)
    assert render_to_image(doc).pixelColor(round((50 + 10 + 2) * 1.5), 150).alpha() == 255


def test_animated_mesh_bends_the_gradient_on_its_frames():
    doc, history, rect = scene(Style(fill=ACROSS, stroke=None))
    history.execute(create_mesh(doc, "r", 2, 2))
    keys = (MeshKey(10, (Point(40.0, 0.0),) * 9, Interpolation.LINEAR),)
    history.execute(add_animation(doc, Animation(id="a", name="a", mesh_tracks={"r": keys})))
    assert bent_bands(rect, rect.style.fill) is None  # at rest outside the animation
    display = animation_display(doc, doc.animations[0], 10)
    bands = bent_bands(rect, rect.style.fill, display.meshes)
    assert bands is not None
    assert min(p.x for p in bands.points) == pytest.approx(50 - 5 - 1 + 40, abs=0.01)
    image = render_to_image(doc, 1.0, display)
    assert image.pixelColor(92, 100).red() > 240  # the red end moved here with the shape


def test_needs_no_bands_when_nothing_bends_a_gradient():
    doc, history, rect = scene(Style(fill=ACROSS, stroke=None))
    assert bent_bands(rect, rect.style.fill) is None
    history.execute(create_mesh(doc, "r", 2, 2))
    assert bent_bands(rect, rect.style.fill) is None  # at rest, the real gradient stays sharp
    bend(doc, history, points={1: (0.0, -20.0)})
    assert bent_bands(rect, RED) is None
    assert bent_bands(rect, None) is None
    assert bent_bands(rect, rect.style.fill) is not None


def test_a_gradient_with_no_length_or_radius_needs_no_bands_and_does_not_fail():
    doc, history, rect = scene(Style(fill=ACROSS, stroke=None))
    bend(doc, history, points={1: (0.0, -20.0)})
    assert bent_bands(rect, LinearGradient(stops=STOPS, x1=5, y1=5, x2=5, y2=5)) is None
    assert bent_bands(rect, RadialGradient(stops=STOPS, r=0.0)) is None
    render_to_image(doc)


def test_a_focus_outside_the_circle_still_covers_the_shape():
    gradient = RadialGradient(stops=STOPS, cx=100, cy=100, r=20, fx=300, fy=100)
    doc, history, _rect = scene(Style(fill=gradient, stroke=None))
    bend(doc, history, points={1: (0.0, -5.0)})
    image = render_to_image(doc)
    assert image.pixelColor(100, 100).alpha() == 255
    assert image.pixelColor(60, 60).alpha() == 255


def test_the_number_of_bands_has_a_limit():
    tiny = LinearGradient(stops=STOPS, spread=Spread.REPEAT, x1=0, y1=0, x2=0.01, y2=0)
    doc, history, rect = scene(Style(fill=tiny, stroke=None))
    bend(doc, history, points={1: (0.0, -20.0)})
    bands = bent_bands(rect, tiny)
    assert bands is not None
    assert len(bands.colors) <= MAX_BANDS


def test_stroke_gradients_bend_too():
    gradient = LinearGradient(stops=STOPS, x1=50, y1=0, x2=150, y2=0)
    doc, history, _rect = scene(Style(fill=None, stroke=gradient, stroke_width=8))
    bend(doc, history, move=(20.0, 0.0))
    image = render_to_image(doc)
    near_start = image.pixelColor(72, 100)
    assert near_start.red() > 200 and near_start.alpha() > 200
    assert image.pixelColor(170, 100).blue() > 200
    assert image.pixelColor(120, 100).alpha() == 0  # no fill


def test_flat_fill_with_a_bent_gradient_stroke_keeps_both():
    gradient = LinearGradient(stops=STOPS, x1=50, y1=0, x2=150, y2=0)
    doc, history, _rect = scene(Style(fill=WHITE, stroke=gradient, stroke_width=8))
    bend(doc, history, move=(20.0, 0.0))
    image = render_to_image(doc)
    assert image.pixelColor(120, 100).green() == 255
    assert image.pixelColor(72, 100).green() < 60


def test_svg_export_keeps_the_bent_colours():
    doc, history, _rect = scene(Style(fill=ACROSS, stroke=Color(0, 0, 0), stroke_width=2))
    bend(doc, history, rows=2, cols=2, points={3: (-30.0, 0.0), 4: (-30.0, 0.0), 5: (-30.0, 0.0)})
    data = export_svg_bytes(doc)
    text = data.decode()
    assert "crispEdges" in text and "linearGradient" not in text
    loaded = render_to_image(import_svg_bytes(data).document)
    shown = render_to_image(doc)
    for x, y in ((60, 60), (100, 60), (140, 60), (60, 100), (100, 100), (120, 100), (100, 140)):
        a, b = shown.pixelColor(x, y), loaded.pixelColor(x, y)
        assert abs(a.red() - b.red()) <= 40 and abs(a.blue() - b.blue()) <= 40, (x, y)


def test_svg_export_of_a_gradient_at_rest_stays_a_real_gradient():
    doc, history, _rect = scene(Style(fill=ACROSS, stroke=None))
    history.execute(create_mesh(doc, "r", 2, 2))
    text = export_svg_bytes(doc).decode()
    assert "linearGradient" in text and "crispEdges" not in text


def test_svg_export_of_an_opacity_and_a_stroke_gradient():
    gradient = LinearGradient(stops=STOPS, x1=50, y1=0, x2=150, y2=0)
    doc, history, _rect = scene(Style(fill=WHITE, stroke=gradient, stroke_width=8, opacity=0.5))
    bend(doc, history, move=(20.0, 0.0))
    text = export_svg_bytes(doc).decode()
    assert "r-stroke" in text and "opacity:0.5" in text
    assert text.count("<clipPath") == 1


def test_apply_refuses_to_straighten_a_gradient():
    doc, history, _rect = scene(Style(fill=ACROSS, stroke=None))
    bend(doc, history, points={1: (0.0, -20.0)})
    with pytest.raises(MeshError, match="gradient"):
        apply_mesh(doc, "r")
    assert doc.get("r").mesh is not None


def test_apply_at_rest_only_takes_the_mesh_off():
    doc, history, _rect = scene(Style(fill=ACROSS, stroke=None))
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(apply_mesh(doc, "r"))
    assert doc.get("r").mesh is None
    assert doc.get("r").style.fill == ACROSS
