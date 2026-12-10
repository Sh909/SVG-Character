import pytest
from PySide6.QtGui import QImage, QPainter

import chareditor.render  # noqa: F401  (installs the Qt glyph outliner)
from chareditor.core.document import Document
from chareditor.core.elements import Text
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.project.serializer import node_from_dict, node_to_dict
from chareditor.core.style import Color, Style
from chareditor.core.text import (
    TextAnchor,
    TextLayout,
    fallback_outline,
    set_text_outliner,
    text_outline,
)
from chareditor.render.painter import paint_document
from chareditor.render.qt_text import TextMetrics, qt_text_outline


@pytest.fixture(autouse=True)
def _fonts(fonts):
    pass


def make_text(**kw):
    return Text(**({"x": 10, "y": 50, "text": "Hello", "font_size": 20} | kw))


def test_outline_follows_position_size_and_lines():
    t = make_text()
    box = t.outline().bbox()
    assert box is not None
    assert 10 <= box.x < 13 and box.bottom == pytest.approx(50, abs=1)  # on the baseline
    assert 30 < box.width < 70
    two = make_text(text="Hello\nHello").outline().bbox()
    assert two.height == pytest.approx(box.height + 1.25 * 20, abs=0.5)
    big = make_text(font_size=40).outline().bbox()
    assert big.width == pytest.approx(2 * box.width, rel=0.02)


def test_anchor_aligns_lines():
    start = make_text(anchor=TextAnchor.START).outline().bbox()
    middle = make_text(anchor=TextAnchor.MIDDLE).outline().bbox()
    end = make_text(anchor=TextAnchor.END).outline().bbox()
    assert middle.center.x == pytest.approx(10, abs=1.5)
    assert end.right == pytest.approx(10, abs=2.5)
    assert start.x > middle.x > end.x


def test_bold_italic_and_letter_spacing_change_the_outline():
    plain = make_text().outline().bbox().width
    assert make_text(letter_spacing=5).outline().bbox().width == pytest.approx(plain + 20, abs=6)
    assert make_text(font_weight=700).outline() != make_text().outline()
    assert make_text(italic=True).outline() != make_text().outline()


def test_glyph_holes_are_not_filled():
    doc = Document.new(100, 100)
    text = Text(x=10, y=80, text="O", font_size=80, style=Style(fill=Color(0, 0, 0)))
    doc.layers()[0].append(text)
    box = text.outline().bbox()
    image = QImage(100, 100, QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    paint_document(painter, doc)
    painter.end()
    center = box.center
    assert image.pixelColor(int(center.x), int(center.y)).alpha() == 0
    assert image.pixelColor(int(box.x + 3), int(center.y)).alpha() > 0


def test_empty_text_and_fallback_outliner():
    assert make_text(text="").outline().is_empty()
    assert make_text(text="\n").outline().is_empty()
    layout = TextLayout(("ab",), font_size=10)
    assert fallback_outline(layout).bbox().width == pytest.approx(12)
    set_text_outliner(None)
    try:
        assert text_outline(layout) == fallback_outline(layout)
    finally:
        set_text_outliner(qt_text_outline)


def test_metrics_caret_and_hit_position():
    layout = make_text(text="ab\ncd").layout()
    metrics = TextMetrics(layout)
    top, bottom = metrics.caret(0, 0)
    assert top.x == bottom.x == 0 and top.y < 0 < bottom.y
    end_top, _ = metrics.caret(0, 2)
    assert end_top.x == pytest.approx(metrics.advance("ab"))
    assert metrics.position_at(Point(end_top.x + 50, 0)) == (0, 2)
    assert metrics.position_at(Point(-5, 25)) == (1, 0)
    assert metrics.position_at(Point(0, 500)) == (1, 0)


def test_transform_folds_moves_and_uniform_scales():
    t = make_text(letter_spacing=1, style=Style(stroke_width=2))
    props = t.transformed_properties(Transform.translate(5, 5) @ Transform.scale(2))
    assert (props["x"], props["y"], props["font_size"]) == (25, 105, 40)
    assert props["letter_spacing"] == 2 and props["style"].stroke_width == 4
    rotated = t.transformed_properties(Transform.rotate(30))
    assert set(rotated) == {"transform"}


def test_project_round_trip():
    t = make_text(text="a\nb", anchor=TextAnchor.END, italic=True, font_weight=700)
    loaded = node_from_dict(node_to_dict(t))
    assert isinstance(loaded, Text)
    assert loaded.anchor is TextAnchor.END
    assert loaded.layout() == t.layout()
