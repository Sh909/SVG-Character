"""Color sampling of the rendered document (dropper tool)."""

from __future__ import annotations

import math

from PySide6.QtGui import QColor, QImage, QPainter

from chareditor.core.document import Document
from chareditor.core.geometry.transform import BBox
from chareditor.core.style import Color
from chareditor.render.painter import paint_document
from chareditor.render.qt_path import to_qcolor

MAX_SAMPLE_PX = 64
WHITE = Color(255, 255, 255)


def average_visible_color(doc: Document, box: BBox, pixel_size: float) -> Color:
    """Average color of ``box`` as seen on screen at ``pixel_size`` document units per
    pixel, composited over the page background (white when transparent), like
    Inkscape's "pick visible color"."""
    scale = 1.0 / max(pixel_size, 1e-9)
    w = min(MAX_SAMPLE_PX, max(1, math.ceil(box.width * scale)))
    h = min(MAX_SAMPLE_PX, max(1, math.ceil(box.height * scale)))
    image = QImage(w, h, QImage.Format.Format_ARGB32)
    background = doc.background if doc.background is not None else WHITE
    image.fill(to_qcolor(Color(background.r, background.g, background.b)))
    painter = QPainter(image)
    sx = w / box.width if box.width > 1e-12 else scale
    sy = h / box.height if box.height > 1e-12 else scale
    painter.scale(sx, sy)
    painter.translate(-box.x, -box.y)
    paint_document(painter, doc, draw_background=False)
    painter.end()
    r = g = b = 0
    for y in range(h):
        for x in range(w):
            pixel = QColor(image.pixel(x, y))
            r, g, b = r + pixel.red(), g + pixel.green(), b + pixel.blue()
    n = w * h
    return Color(round(r / n), round(g / n), round(b / n))
