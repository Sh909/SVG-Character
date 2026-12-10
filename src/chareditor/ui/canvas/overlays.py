"""Draws tool overlays (selection box, handles, rubber band) in screen space."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QGraphicsView

from chareditor.core.geometry.transform import BBox
from chareditor.render.qt_path import to_qcolor, to_qpainter_path
from chareditor.tools.base import (
    HandleKind,
    NodeShape,
    Overlay,
    OverlayBone,
    OverlayBoneLink,
    OverlayBox,
    OverlayHandle,
    OverlayLabel,
    OverlayLine,
    OverlayNode,
    OverlayPath,
    OverlayRegion,
    OverlayRubberBand,
    OverlaySnap,
    OverlayTick,
    RegionKind,
)
from chareditor.ui.canvas.viewport import to_screen

ACCENT = QColor(30, 110, 230)
# Fill and outline colors of OverlayRegion kinds (shape builder, eraser).
REGION_COLORS = {
    RegionKind.FRAGMENT: (QColor(30, 110, 230, 30), QColor(30, 110, 230, 160)),
    RegionKind.ADD: (QColor(40, 190, 70, 120), QColor(20, 140, 50)),
    RegionKind.DELETE: (QColor(230, 50, 50, 120), QColor(190, 30, 30)),
    RegionKind.BUILT: (QColor(40, 190, 70, 70), QColor(20, 140, 50)),
    RegionKind.ERASER: (QColor(255, 255, 255, 90), QColor(120, 120, 120)),
}
HANDLE_SIZE = 9.0


def _screen_rect(view: QGraphicsView, box: BBox) -> QRectF:
    p0 = to_screen(view, box.corners()[0])
    p1 = to_screen(view, box.corners()[2])
    return QRectF(p0, p1).normalized()


def _draw_box(painter: QPainter, rect: QRectF) -> None:
    white = QPen(Qt.GlobalColor.white, 1)
    dashed = QPen(Qt.GlobalColor.black, 1, Qt.PenStyle.DashLine)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for pen in (white, dashed):
        painter.setPen(pen)
        painter.drawRect(rect)


def _draw_rotate_handle(painter: QPainter, c: QPointF, angle: float, hot: bool) -> None:
    """Curved double arrow pointing away from the box corner."""
    painter.save()
    painter.translate(c)
    painter.rotate(angle)
    r = HANDLE_SIZE * 0.9
    path = QPainterPath()
    path.arcMoveTo(QRectF(-r, -r, 2 * r, 2 * r), 60)
    path.arcTo(QRectF(-r, -r, 2 * r, 2 * r), 60, -120)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(Qt.GlobalColor.white, 4))
    painter.drawPath(path)
    color = QColor(Qt.GlobalColor.red) if hot else ACCENT
    painter.setPen(QPen(color, 2))
    painter.drawPath(path)
    painter.setBrush(color)
    for t in (0.0, 1.0):
        painter.drawEllipse(path.pointAtPercent(t), 2.0, 2.0)
    painter.restore()


def _draw_move_handle(painter: QPainter, c: QPointF, hot: bool) -> None:
    """Four-way arrow."""
    r, head = HANDLE_SIZE * 1.2, 3.5
    path = QPainterPath()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        tip = QPointF(c.x() + dx * r, c.y() + dy * r)
        path.moveTo(c)
        path.lineTo(tip)
        back = QPointF(tip.x() - dx * head, tip.y() - dy * head)
        path.moveTo(back.x() + dy * head, back.y() + dx * head)
        path.lineTo(tip)
        path.lineTo(back.x() - dy * head, back.y() - dx * head)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(Qt.GlobalColor.white, 4))
    painter.drawPath(path)
    painter.setPen(QPen(QColor(Qt.GlobalColor.red) if hot else ACCENT, 2))
    painter.drawPath(path)


def _draw_handle(painter: QPainter, view: QGraphicsView, handle: OverlayHandle) -> None:
    c = to_screen(view, handle.pos)
    color = QColor(Qt.GlobalColor.red) if handle.hot else ACCENT
    if handle.kind == HandleKind.ROTATE:
        _draw_rotate_handle(painter, c, handle.angle, handle.hot)
        return
    if handle.kind == HandleKind.MOVE:
        _draw_move_handle(painter, c, handle.hot)
        return
    if handle.kind == HandleKind.CENTER:
        painter.setPen(QPen(ACCENT, 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(c, 4, 4)
        painter.drawLine(QPointF(c.x() - 7, c.y()), QPointF(c.x() + 7, c.y()))
        painter.drawLine(QPointF(c.x(), c.y() - 7), QPointF(c.x(), c.y() + 7))
        return
    if handle.kind == HandleKind.CONTROL:
        painter.setPen(QPen(Qt.GlobalColor.white, 1))
        painter.setBrush(QBrush(color))
        painter.drawEllipse(c, 3.5, 3.5)
        return
    half = HANDLE_SIZE / 2
    rect = QRectF(c.x() - half, c.y() - half, HANDLE_SIZE, HANDLE_SIZE)
    painter.setPen(QPen(Qt.GlobalColor.white, 1))
    painter.setBrush(QBrush(color))
    if handle.kind == HandleKind.NODE:
        painter.drawEllipse(rect)
    else:
        painter.drawRect(rect)


def _draw_node(painter: QPainter, view: QGraphicsView, node: OverlayNode) -> None:
    c = to_screen(view, node.pos)
    if node.selected:
        fill, outline = ACCENT, QColor(Qt.GlobalColor.white)
    else:
        fill, outline = QColor(Qt.GlobalColor.white), QColor(60, 60, 60)
    if node.color is not None:
        fill = to_qcolor(node.color.with_alpha(255))  # a clear stop must still be seen
    if node.hot:
        outline = QColor(Qt.GlobalColor.red)
    painter.setPen(QPen(outline, 1.5 if node.hot else 1))
    painter.setBrush(QBrush(fill))
    half = HANDLE_SIZE / 2
    if node.shape == NodeShape.CIRCLE:
        painter.drawEllipse(c, half, half)
    elif node.shape == NodeShape.SQUARE:
        painter.drawRect(
            QRectF(c.x() - half + 0.5, c.y() - half + 0.5, HANDLE_SIZE - 1, HANDLE_SIZE - 1)
        )
    else:
        r = half + 1
        painter.drawPolygon(
            QPolygonF(
                [
                    QPointF(c.x(), c.y() - r),
                    QPointF(c.x() + r, c.y()),
                    QPointF(c.x(), c.y() + r),
                    QPointF(c.x() - r, c.y()),
                ]
            )
        )


SNAP_COLOR = QColor(230, 120, 0)


def _draw_snap(painter: QPainter, view: QGraphicsView, snap: OverlaySnap) -> None:
    c = to_screen(view, snap.pos)
    painter.setPen(QPen(SNAP_COLOR, 2))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(c, 6, 6)
    painter.drawLine(QPointF(c.x() - 3, c.y() - 3), QPointF(c.x() + 3, c.y() + 3))
    painter.drawLine(QPointF(c.x() - 3, c.y() + 3), QPointF(c.x() + 3, c.y() - 3))
    text_pos = QPointF(c.x() + 10, c.y() - 8)
    painter.setPen(QPen(Qt.GlobalColor.white, 3))
    painter.drawText(text_pos, snap.label)
    painter.setPen(QPen(SNAP_COLOR, 1))
    painter.drawText(text_pos, snap.label)


def _draw_label(painter: QPainter, view: QGraphicsView, label: OverlayLabel) -> None:
    """Rounded tag with the text centered on the point (measure tool)."""
    c = to_screen(view, label.pos)
    metrics = painter.fontMetrics()
    w = metrics.horizontalAdvance(label.text) + 10
    h = metrics.height() + 4
    rect = QRectF(c.x() - w / 2, c.y() - h / 2, w, h)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(60, 60, 60, 210) if label.secondary else ACCENT)
    painter.drawRoundedRect(rect, h / 2, h / 2)
    painter.setPen(QPen(Qt.GlobalColor.white))
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label.text)
    painter.setBrush(Qt.BrushStyle.NoBrush)


def _draw_tick(painter: QPainter, view: QGraphicsView, tick: OverlayTick) -> None:
    c = to_screen(view, tick.pos)
    for color, width in ((QColor(Qt.GlobalColor.white), 3.0), (QColor(Qt.GlobalColor.red), 1.5)):
        painter.setPen(QPen(color, width))
        painter.drawLine(QPointF(c.x() - 4, c.y() - 4), QPointF(c.x() + 4, c.y() + 4))
        painter.drawLine(QPointF(c.x() - 4, c.y() + 4), QPointF(c.x() + 4, c.y() - 4))


def _draw_bone(painter: QPainter, view: QGraphicsView, bone: OverlayBone) -> None:
    """Diamond from origin to tip with a joint circle at the origin."""
    o, t = to_screen(view, bone.origin), to_screen(view, bone.tip)
    color = to_qcolor(bone.color)
    outline = QColor(Qt.GlobalColor.white) if bone.selected else color.darker(150)
    d = t - o
    length = (d.x() ** 2 + d.y() ** 2) ** 0.5
    fill = QColor(color)
    fill.setAlpha(220 if bone.selected else 150 if bone.hot else 100)
    painter.setPen(QPen(outline, 2 if bone.selected else 1))
    painter.setBrush(fill)
    if length > 1:
        u = QPointF(d.x() / length, d.y() / length)
        n = QPointF(-u.y(), u.x())
        width = min(max(length * 0.12, 3.0), 10.0)
        shoulder = o + u * min(length * 0.18, 18.0)
        painter.drawPolygon(QPolygonF([o, shoulder + n * width, t, shoulder - n * width]))
    painter.setBrush(color if bone.selected else fill)
    painter.drawEllipse(o, 3.5, 3.5)


def draw_overlays(painter: QPainter, view: QGraphicsView, overlays: list[Overlay]) -> None:
    """Draw ``overlays``; the painter must be in viewport (screen) coordinates."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    for item in overlays:
        if isinstance(item, OverlayBoneLink):
            o, t = to_screen(view, item.origin), to_screen(view, item.parent_tip)
            for pen in (QPen(QColor(255, 255, 255, 160), 3),
                        QPen(QColor(90, 90, 90), 1, Qt.PenStyle.DashLine)):  # fmt: skip
                painter.setPen(pen)
                painter.drawLine(o, t)
    for item in overlays:
        if isinstance(item, OverlayBone):
            _draw_bone(painter, view, item)
    for item in overlays:
        if isinstance(item, OverlayRegion):
            fill, outline = REGION_COLORS[item.kind]
            painter.setBrush(fill)
            painter.setPen(QPen(outline, 1))
            painter.drawPath(view.viewportTransform().map(to_qpainter_path(item.data)))
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    for item in overlays:
        if isinstance(item, OverlayRubberBand):
            rect = _screen_rect(view, item.box)
            painter.setPen(QPen(ACCENT, 1))
            painter.setBrush(QColor(ACCENT.red(), ACCENT.green(), ACCENT.blue(), 40))
            painter.drawRect(rect)
        elif isinstance(item, OverlayBox):
            _draw_box(painter, _screen_rect(view, item.box))
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for item in overlays:
        if isinstance(item, OverlayPath):
            path = view.viewportTransform().map(to_qpainter_path(item.data))
            style = Qt.PenStyle.DashLine if item.dashed else Qt.PenStyle.SolidLine
            painter.setPen(QPen(ACCENT, 1.5, style))
            painter.drawPath(path)
        elif isinstance(item, OverlayLine):
            painter.setPen(QPen(ACCENT, 1))
            painter.drawLine(to_screen(view, item.p0), to_screen(view, item.p1))
    for item in overlays:
        if isinstance(item, OverlayHandle):
            _draw_handle(painter, view, item)
        elif isinstance(item, OverlayNode):
            _draw_node(painter, view, item)
        elif isinstance(item, OverlaySnap):
            _draw_snap(painter, view, item)
        elif isinstance(item, OverlayTick):
            _draw_tick(painter, view, item)
    for item in overlays:
        if isinstance(item, OverlayLabel):
            _draw_label(painter, view, item)
    painter.restore()
