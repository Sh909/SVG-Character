"""Draw skeletons into images (previews); the canvas has its own overlay."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF

from chareditor.core.geometry.transform import Point
from chareditor.core.skeleton import Skeleton
from chareditor.core.style import Color

LABEL_OFFSET = 6.0  # image pixels from the joint to the bone's name


def _qcolor(color: Color) -> QColor:
    return QColor(color.r, color.g, color.b, color.a)


def _draw_bone(
    painter: QPainter, origin: Point, tip: Point, color: Color, name: str, scale: float
) -> None:
    """Diamond from ``origin`` to ``tip`` (document) with a joint and its name."""
    o = QPointF(origin.x * scale, origin.y * scale)
    t = QPointF(tip.x * scale, tip.y * scale)
    d = t - o
    length = (d.x() ** 2 + d.y() ** 2) ** 0.5
    fill = _qcolor(color)
    fill.setAlpha(170)
    painter.setPen(QPen(_qcolor(color).darker(150), 1))
    painter.setBrush(fill)
    if length > 1:
        u = QPointF(d.x() / length, d.y() / length)
        n = QPointF(-u.y(), u.x())
        width = min(max(length * 0.12, 3.0), 10.0)
        shoulder = o + u * min(length * 0.18, 18.0)
        painter.drawPolygon(QPolygonF([o, shoulder + n * width, t, shoulder - n * width]))
    painter.drawEllipse(o, 3.5, 3.5)
    if name:
        at = o + QPointF(LABEL_OFFSET, -LABEL_OFFSET)
        painter.setPen(QPen(QColor(Qt.GlobalColor.white), 3))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            painter.drawText(at + QPointF(dx, dy), name)
        painter.setPen(QPen(QColor(Qt.GlobalColor.black), 1))
        painter.drawText(at, name)


def draw_skeleton(painter: QPainter, skeleton: Skeleton, scale: float) -> None:
    """Draw ``skeleton`` in its current pose; the painter is in image pixels
    with document point (0, 0) at its origin."""
    worlds = skeleton.world_transforms(True)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    for bone in skeleton.bones:
        world = worlds.get(bone.id)
        if world is not None:
            origin = world.map((0.0, 0.0))
            _draw_bone(painter, origin, bone.tip(world), bone.color, bone.name, scale)
    painter.restore()
