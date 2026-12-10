"""Horizontal and vertical rulers in document units."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import QGraphicsView, QWidget

RULER_SIZE = 20
MIN_LABEL_SPACING_PX = 60.0


def tick_step(zoom: float) -> float:
    """Smallest 1/2/5 x 10^n step whose labels are at least MIN_LABEL_SPACING_PX apart."""
    raw = MIN_LABEL_SPACING_PX / zoom
    exponent = math.floor(math.log10(raw))
    for mult in (1, 2, 5, 10):
        step = mult * 10**exponent
        if step >= raw:
            return step
    return 10 ** (exponent + 1)


class Ruler(QWidget):
    def __init__(self, view: QGraphicsView, orientation: Qt.Orientation) -> None:
        super().__init__()
        self.view = view
        self.orientation = orientation
        self.cursor_pos: float | None = None  # document coordinate
        if orientation == Qt.Orientation.Horizontal:
            self.setFixedHeight(RULER_SIZE)
        else:
            self.setFixedWidth(RULER_SIZE)

    def sizeHint(self) -> QSize:
        return QSize(RULER_SIZE, RULER_SIZE)

    def set_cursor(self, x: float, y: float) -> None:
        self.cursor_pos = x if self.orientation == Qt.Orientation.Horizontal else y
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        palette = self.palette()
        painter.fillRect(self.rect(), palette.color(QPalette.ColorRole.Window))
        text_color = palette.color(QPalette.ColorRole.WindowText)
        painter.setPen(QPen(text_color, 1))
        font = painter.font()
        font.setPointSizeF(7.5)
        painter.setFont(font)

        horizontal = self.orientation == Qt.Orientation.Horizontal
        t = self.view.viewportTransform()
        zoom = t.m11()
        offset = t.dx() if horizontal else t.dy()
        length = self.width() if horizontal else self.height()
        step = tick_step(zoom)
        minor = step / 5 if str(step)[0] in "15" else step / 4

        start = math.floor((-offset / zoom) / minor) * minor
        end = (length - offset) / zoom
        v = start
        index = round(start / minor)
        while v <= end:
            screen = v * zoom + offset
            is_major = math.isclose(v / step, round(v / step), abs_tol=1e-6)
            size = RULER_SIZE * (0.6 if is_major else 0.25)
            if horizontal:
                painter.drawLine(QPointF(screen, RULER_SIZE), QPointF(screen, RULER_SIZE - size))
                if is_major:
                    painter.drawText(QPointF(screen + 2, 9), f"{v:g}")
            else:
                painter.drawLine(QPointF(RULER_SIZE, screen), QPointF(RULER_SIZE - size, screen))
                if is_major:
                    painter.save()
                    painter.translate(9, screen + 2)
                    painter.rotate(-90)
                    painter.drawText(QRectF(-60, -9, 58, 12), Qt.AlignmentFlag.AlignRight, f"{v:g}")
                    painter.restore()
            index += 1
            v = index * minor

        if self.cursor_pos is not None:
            pos = self.cursor_pos * zoom + offset
            painter.setPen(QPen(QColor(220, 40, 40), 1))
            if horizontal:
                painter.drawLine(QPointF(pos, 0), QPointF(pos, RULER_SIZE))
            else:
                painter.drawLine(QPointF(0, pos), QPointF(RULER_SIZE, pos))
        painter.setPen(QPen(text_color.lighter(150), 1))
        if horizontal:
            painter.drawLine(0, RULER_SIZE - 1, length, RULER_SIZE - 1)
        else:
            painter.drawLine(RULER_SIZE - 1, 0, RULER_SIZE - 1, length)
        painter.end()
