"""Rectangular grid drawn over the document area."""

from __future__ import annotations

import math

from PySide6.QtCore import QLineF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen

MIN_SCREEN_SPACING = 8.0
MAJOR_EVERY = 4


def visible_spacing(spacing: float, zoom: float) -> float:
    """Grid spacing multiplied by powers of 2 until lines are far enough apart on screen."""
    s = spacing
    while s * zoom < MIN_SCREEN_SPACING:
        s *= 2
    return s


def draw_grid(painter: QPainter, area: QRectF, spacing: float, zoom: float) -> None:
    """Draw grid lines inside ``area`` (scene coordinates); origin at the document origin."""
    if spacing <= 0 or area.isEmpty():
        return
    step = visible_spacing(spacing, zoom)
    minor = QPen(QColor(40, 100, 220, 70))
    major = QPen(QColor(40, 100, 220, 150))
    minor.setCosmetic(True)
    major.setCosmetic(True)

    def lines(start: float, end: float) -> list[tuple[float, bool]]:
        first = math.ceil(start / step)
        last = math.floor(end / step)
        return [(i * step, i % MAJOR_EVERY == 0) for i in range(first, last + 1)]

    painter.save()
    for x, is_major in lines(area.left(), area.right()):
        painter.setPen(major if is_major else minor)
        painter.drawLine(QLineF(x, area.top(), x, area.bottom()))
    for y, is_major in lines(area.top(), area.bottom()):
        painter.setPen(major if is_major else minor)
        painter.drawLine(QLineF(area.left(), y, area.right(), y))
    painter.restore()
