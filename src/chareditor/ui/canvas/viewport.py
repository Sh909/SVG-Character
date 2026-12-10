"""Screen ↔ document coordinate helpers for the canvas view.

Scene coordinates are document coordinates (1 unit = 1 px at 100% zoom).
"""

from __future__ import annotations

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QGraphicsView

from chareditor.core.geometry.transform import Point

MIN_ZOOM = 0.02
MAX_ZOOM = 256.0


def zoom_of(view: QGraphicsView) -> float:
    return view.transform().m11()


def to_screen(view: QGraphicsView, p: Point) -> QPointF:
    """Document point → viewport pixel position (float precision)."""
    return view.viewportTransform().map(QPointF(p.x, p.y))


def to_document(view: QGraphicsView, pos: QPointF) -> Point:
    """Viewport pixel position → document point."""
    scene = view.viewportTransform().inverted()[0].map(pos)
    return Point(scene.x(), scene.y())
