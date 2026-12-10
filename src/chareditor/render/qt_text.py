"""Glyph outlines and caret metrics for ``Text`` with Qt's font engine.

Text is shaped at a fixed 100 px reference size and the outline scaled to the
real size, so sizes keep full precision (``QFont`` pixel sizes are integers)
and outlines can be cached per layout. Generic CSS families (``sans-serif``,
``serif``, ``monospace``) map to Qt style hints.
"""

from __future__ import annotations

from functools import lru_cache

from PySide6.QtGui import QFont, QFontMetricsF, QGuiApplication, QPainterPath

from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.text import TextAnchor, TextLayout, fallback_outline
from chareditor.render.qt_path import from_qpainter_path

REFERENCE_PX = 100

_STYLE_HINTS = {
    "sans-serif": QFont.StyleHint.SansSerif,
    "serif": QFont.StyleHint.Serif,
    "monospace": QFont.StyleHint.Monospace,
    "cursive": QFont.StyleHint.Cursive,
    "fantasy": QFont.StyleHint.Fantasy,
}


def family_font(family: str) -> QFont:
    """``QFont`` for a CSS font family. Generic families resolve to the
    platform's font for that style: asking Qt for a family named
    ``sans-serif`` (missing on macOS) makes it scan every font alias."""
    name = family.strip().strip("'\"") or "sans-serif"
    hint = _STYLE_HINTS.get(name.lower())
    if hint is None:
        return QFont(name)
    font = QFont()
    font.setStyleHint(hint)
    font.setFamily(font.defaultFamily())
    return font


def make_font(layout: TextLayout) -> QFont:
    """Font at the reference size (letter spacing scaled to match)."""
    font = family_font(layout.font_family)
    font.setPixelSize(REFERENCE_PX)
    weight = min(max(round(layout.font_weight / 100) * 100, 100), 900)
    font.setWeight(QFont.Weight(weight))
    font.setItalic(layout.italic)
    scale = REFERENCE_PX / layout.font_size if layout.font_size > 0 else 1.0
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, layout.letter_spacing * scale)
    return font


class TextMetrics:
    """Advances and vertical metrics of a layout in document units (first
    baseline origin at (0, 0))."""

    def __init__(self, layout: TextLayout) -> None:
        self.layout = layout
        self.font = make_font(layout)
        self._fm = QFontMetricsF(self.font)
        self.k = layout.font_size / REFERENCE_PX
        self.ascent = self._fm.ascent() * self.k
        self.descent = self._fm.descent() * self.k

    def advance(self, text: str) -> float:
        return self._fm.horizontalAdvance(text) * self.k

    def line_start(self, line: int) -> float:
        """x where ``line`` starts, after applying the anchor."""
        width = self.advance(self.layout.lines[line])
        return {
            TextAnchor.START: 0.0,
            TextAnchor.MIDDLE: -width / 2,
            TextAnchor.END: -width,
        }[self.layout.anchor]

    def caret(self, line: int, column: int) -> tuple[Point, Point]:
        """Top and bottom of the caret before ``column`` of ``line``."""
        text = self.layout.lines[line]
        x = self.line_start(line) + self.advance(text[:column])
        y = self.layout.baseline(line)
        return Point(x, y - self.ascent), Point(x, y + self.descent)

    def position_at(self, p: Point) -> tuple[int, int]:
        """(line, column) of the caret position nearest to ``p``."""
        lines = self.layout.lines
        step = self.layout.line_height * self.layout.font_size or 1.0
        line = int((p.y + self.ascent) // step)
        line = min(max(line, 0), len(lines) - 1)
        x0 = self.line_start(line)
        text = lines[line]
        best, best_distance = 0, abs(p.x - x0)
        for column in range(1, len(text) + 1):
            distance = abs(p.x - (x0 + self.advance(text[:column])))
            if distance < best_distance:
                best, best_distance = column, distance
        return line, best


@lru_cache(maxsize=1024)
def _outline(layout: TextLayout) -> PathData:
    metrics = TextMetrics(layout)
    path = QPainterPath()
    for i, line in enumerate(layout.lines):
        if line:
            x = metrics.line_start(i) / metrics.k
            path.addText(x, layout.baseline(i) / metrics.k, metrics.font, line)
    return from_qpainter_path(path, close_all=True).transformed(Transform.scale(metrics.k))


def qt_text_outline(layout: TextLayout) -> PathData:
    # Fonts need a Qt application; headless code without one gets boxes.
    if QGuiApplication.instance() is None:
        return fallback_outline(layout)
    return _outline(layout)
