"""Inkscape-style bottom area: color palette strip and status bar widgets."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QLinearGradient, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QWidget,
)

from chareditor.core.i18n import tr
from chareditor.core.selection_style import set_selection_style, shown_style
from chareditor.core.session import Session
from chareditor.core.style import Color, LinearGradient, Paint, RadialGradient, paint_color
from chareditor.render.qt_path import to_qcolor
from chareditor.ui import theme

SWATCH_SIZE = 18


def _palette_colors() -> list[Color]:
    """Grays, then rows of hues at three lightness levels (an original palette)."""
    colors = [Color(v, v, v) for v in (0, 51, 102, 128, 153, 204, 230, 255)]
    hues = [0, 25, 45, 60, 90, 130, 165, 190, 210, 235, 265, 290, 320, 345]
    for lightness in (35, 50, 72):
        for h in hues:
            q = QColor.fromHsl(h, 200, round(lightness * 2.55))
            colors.append(Color(q.red(), q.green(), q.blue()))
    return colors


def _paint_swatch(painter: QPainter, rect: QRectF, paint: Paint | None) -> None:
    """Draw a paint sample: flat color, gradient preview or the red 'none' cross."""
    if paint is None:
        painter.fillRect(rect, QColor(255, 255, 255))
        painter.setPen(QPen(QColor(220, 40, 40), 1.5))
        painter.drawLine(rect.bottomLeft(), rect.topRight())
        return
    if isinstance(paint, LinearGradient | RadialGradient):
        gradient = QLinearGradient(rect.topLeft(), rect.topRight())
        for stop in paint.stops:
            gradient.setColorAt(stop.offset, to_qcolor(stop.color))
        painter.fillRect(rect, gradient)
        return
    flat = paint_color(paint)
    if flat is not None:
        painter.fillRect(rect, to_qcolor(flat))


class PaletteBar(QWidget):
    """Row of swatches: click sets the fill, Shift+click the stroke (like Inkscape)."""

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.setObjectName("palette_bar")
        self.session = session
        self.colors: list[Color | None] = [None, *_palette_colors()]
        self.setFixedHeight(SWATCH_SIZE + 8)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)

    def sizeHint(self) -> QSize:
        return QSize(len(self.colors) * SWATCH_SIZE, SWATCH_SIZE + 8)

    def _swatch_width(self) -> float:
        return max(8.0, min(SWATCH_SIZE * 1.4, (self.width() - 8) / len(self.colors)))

    def index_at(self, x: float) -> int | None:
        i = int((x - 4) // self._swatch_width())
        return i if 0 <= i < len(self.colors) else None

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        c = theme.colors()
        painter.fillRect(self.rect(), QColor(c.chrome))
        painter.setPen(QColor(c.separator))
        painter.drawLine(0, 0, self.width(), 0)
        w = self._swatch_width()
        for i, color in enumerate(self.colors):
            rect = QRectF(4 + i * w, 4, w - 1, SWATCH_SIZE)
            _paint_swatch(painter, rect, color)
        painter.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        i = self.index_at(event.position().x())
        if i is not None and event.button() == Qt.MouseButton.LeftButton:
            shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            self.apply(self.colors[i], shift)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        i = self.index_at(event.position().x())
        color = self.colors[i] if i is not None else None
        if i is None:
            self.setToolTip("")
        elif color is None:
            self.setToolTip(tr("None (click: no fill, Shift+click: no stroke)"))
        else:
            self.setToolTip(f"#{color.r:02x}{color.g:02x}{color.b:02x}")

    def apply(self, color: Color | None, is_stroke: bool) -> None:
        if is_stroke:
            set_selection_style(self.session, stroke=color)
        else:
            set_selection_style(self.session, fill=color)


_SWATCH_WIDTH = 30


class StyleIndicator(QWidget):
    """Fill and stroke of the selection (or the default style), bottom-left like Inkscape."""

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self.setToolTip(tr("Fill and stroke of the selection"))
        # The words are as long as the language makes them.
        metrics = self.fontMetrics()
        self._fill_end = metrics.horizontalAdvance(tr("Fill")) + 4
        self._fill_box = self._fill_end
        self._stroke_start = self._fill_box + _SWATCH_WIDTH + 6
        self._stroke_box = self._stroke_start + metrics.horizontalAdvance(tr("Stroke")) + 4
        self._width_at = self._stroke_box + _SWATCH_WIDTH + 4
        self.setFixedSize(self._width_at + metrics.horizontalAdvance("000") + 4, 26)

    def paintEvent(self, event: QPaintEvent) -> None:
        style = shown_style(self.session)
        painter = QPainter(self)
        c = theme.colors()
        height = self.height()
        painter.setPen(QColor(c.secondary_text))
        y = (height - 14) / 2
        center = Qt.AlignmentFlag.AlignVCenter
        painter.drawText(QRectF(0, 0, self._fill_end, height), center, tr("Fill"))
        _paint_swatch(painter, QRectF(self._fill_box, y, _SWATCH_WIDTH, 14), style.fill)
        painter.setPen(QColor(c.secondary_text))
        stroke_width = self._stroke_box - self._stroke_start
        painter.drawText(QRectF(self._stroke_start, 0, stroke_width, height), center, tr("Stroke"))
        _paint_swatch(painter, QRectF(self._stroke_box, y, _SWATCH_WIDTH, 14), style.stroke)
        painter.setPen(QColor(c.border))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for x in (self._fill_box, self._stroke_box):
            painter.drawRect(QRectF(x, y, _SWATCH_WIDTH, 14))
        painter.setPen(QColor(c.text))
        width = f"{style.stroke_width:g}" if style.stroke is not None else ""
        painter.drawText(QPointF(self._width_at, height / 2 + 4), width)
        painter.end()


class LayerSelector(QComboBox):
    """Current layer drop-down of the status bar."""

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self.setMinimumWidth(110)
        self.setToolTip(tr("Current layer"))
        self._rebuilding = False
        self.currentIndexChanged.connect(self._on_index)
        session.selection.layer_changed.connect(lambda _id: self.rebuild())
        session.document_replaced.connect(self._on_document_replaced)
        session.document.changed.connect(lambda _c: self.rebuild())
        self.rebuild()

    def _on_document_replaced(self, _doc: object) -> None:
        self.session.document.changed.connect(lambda _c: self.rebuild())
        self.rebuild()

    def rebuild(self) -> None:
        self._rebuilding = True
        try:
            self.clear()
            layers = list(reversed(self.session.document.layers()))
            current = self.session.selection.current_layer()
            for layer in layers:
                self.addItem(layer.name or tr("Layer"), layer.id)
            ids = [layer.id for layer in layers]
            if current.id in ids:
                self.setCurrentIndex(ids.index(current.id))
        finally:
            self._rebuilding = False

    def _on_index(self, index: int) -> None:
        if not self._rebuilding and index >= 0:
            self.session.selection.set_current_layer(self.itemData(index))


class ZoomField(QDoubleSpinBox):
    """Editable zoom percentage ('Z' field of Inkscape's status bar)."""

    def __init__(self, set_zoom: Callable[[float], None]) -> None:
        super().__init__()
        self.setRange(1, 25_600)
        self.setDecimals(0)
        self.setSuffix("%")
        self.setKeyboardTracking(False)
        self.setFixedWidth(84)
        self.setToolTip(tr("Zoom"))
        self._setting = False
        self.valueChanged.connect(lambda v: None if self._setting else set_zoom(v / 100))

    def show_zoom(self, zoom: float) -> None:
        self._setting = True
        self.setValue(zoom * 100)
        self._setting = False


def labeled(text: str, widget: QWidget) -> QWidget:
    box = QWidget()
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(3)
    row.addWidget(QLabel(text))
    row.addWidget(widget)
    return box
