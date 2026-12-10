from chareditor.core.document import Document
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.style import Color, Style
from chareditor.render import geometry
from chareditor.render.offscreen import render_to_image


def test_offscreen_render_draws_fill():
    doc = Document.new(20, 20)
    doc.layers()[0].append(
        Rect(x=5, y=5, width=10, height=10, style=Style(fill=Color(255, 0, 0), stroke=None))
    )
    image = render_to_image(doc)
    assert (image.width(), image.height()) == (20, 20)
    assert image.pixelColor(10, 10).red() == 255
    assert image.pixelColor(1, 1).alpha() == 0


def test_bbox_and_hit_test_follow_transform():
    doc = Document.new()
    rect = Rect(x=0, y=0, width=10, height=10, transform=Transform.translate(100, 0))
    doc.layers()[0].append(rect)
    box = geometry.node_bbox(rect)
    assert box is not None and (box.x, box.width) == (100, 10)
    assert geometry.hit_test(doc, Point(105, 5)) is rect
    assert geometry.hit_test(doc, Point(5, 5)) is None


def test_hit_test_unfilled_shape_only_on_stroke():
    doc = Document.new()
    rect = Rect(x=0, y=0, width=20, height=20, style=Style(fill=None, stroke_width=2))
    doc.layers()[0].append(rect)
    assert geometry.hit_test(doc, Point(10, 10)) is None
    assert geometry.hit_test(doc, Point(0.5, 10)) is rect
