"""Text layout parameters and the pluggable glyph outliner.

``core`` must not import Qt, but text outlines need a font engine. The
render layer registers one with ``set_text_outliner`` (``render/qt_text.py``,
installed when ``chareditor.render`` is imported). Without it, ``fallback``
gives one rough box per line so headless code still gets sensible bounds.

Layout follows SVG / Inkscape: ``(x, y)`` is the baseline origin of the first
line, line ``i`` sits ``i * line_height * font_size`` lower, and the anchor
aligns each line's advance width to ``x`` (start, middle or end).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from chareditor.core.geometry.path import PathData, polyline
from chareditor.core.geometry.transform import Point

DEFAULT_FONT_FAMILY = "sans-serif"
DEFAULT_FONT_SIZE = 24.0
DEFAULT_LINE_HEIGHT = 1.25  # Inkscape's default
NORMAL_WEIGHT = 400
BOLD_WEIGHT = 700


class TextAnchor(StrEnum):
    START = "start"
    MIDDLE = "middle"
    END = "end"


@dataclass(frozen=True, slots=True)
class TextLayout:
    """Everything that shapes the glyphs (hashable, so outlines can be cached)."""

    lines: tuple[str, ...]
    font_family: str = DEFAULT_FONT_FAMILY
    font_size: float = DEFAULT_FONT_SIZE
    font_weight: int = NORMAL_WEIGHT
    italic: bool = False
    anchor: TextAnchor = TextAnchor.START
    line_height: float = DEFAULT_LINE_HEIGHT
    letter_spacing: float = 0.0

    def baseline(self, line: int) -> float:
        """y of the baseline of ``line`` relative to the first one."""
        return line * self.line_height * self.font_size


# Outline of a layout with the first baseline origin at (0, 0).
type TextOutliner = Callable[[TextLayout], PathData]


def fallback_outline(layout: TextLayout) -> PathData:
    """One box per non-empty line (about 0.6 em per character)."""
    size = layout.font_size
    subpaths = []
    for i, line in enumerate(layout.lines):
        if not line:
            continue
        width = len(line) * (0.6 * size + layout.letter_spacing)
        offset = {TextAnchor.START: 0.0, TextAnchor.MIDDLE: -width / 2, TextAnchor.END: -width}
        x0 = offset[layout.anchor]
        y0 = layout.baseline(i)
        corners = [
            Point(x0, y0 - 0.75 * size),
            Point(x0 + width, y0 - 0.75 * size),
            Point(x0 + width, y0 + 0.25 * size),
            Point(x0, y0 + 0.25 * size),
        ]
        subpaths.append(polyline(corners, closed=True))
    return PathData(tuple(subpaths))


_outliner: TextOutliner = fallback_outline


def set_text_outliner(outliner: TextOutliner | None) -> None:
    """Install the glyph outliner (``None`` restores the fallback)."""
    global _outliner
    _outliner = outliner or fallback_outline


def text_outline(layout: TextLayout) -> PathData:
    if not any(layout.lines) or layout.font_size <= 0:
        return PathData()
    return _outliner(layout)
