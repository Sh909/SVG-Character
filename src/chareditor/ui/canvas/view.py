"""Canvas view: zoom, pan, background, grid, overlays and tool event routing."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QCursor,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import QFrame, QGraphicsScene, QGraphicsView, QWidget

from chareditor.core.geometry.transform import Point
from chareditor.core.session import Session
from chareditor.render.qt_path import to_qcolor
from chareditor.tools import base as tb
from chareditor.tools.bones import bone_overlays
from chareditor.ui import theme
from chareditor.ui.canvas.grid import draw_grid
from chareditor.ui.canvas.overlays import draw_overlays
from chareditor.ui.canvas.scene_sync import SceneSync
from chareditor.ui.canvas.viewport import MAX_ZOOM, MIN_ZOOM, to_document, zoom_of
from chareditor.ui.icons import icon

SCENE_EXTENT = 100_000.0
CHECKER_SIZE = 8
WHEEL_ZOOM_STEP = 1.2

_CURSORS = {
    "arrow": Qt.CursorShape.ArrowCursor,
    "cross": Qt.CursorShape.CrossCursor,
    "text": Qt.CursorShape.IBeamCursor,
    "move": Qt.CursorShape.SizeAllCursor,
    "rotate": Qt.CursorShape.PointingHandCursor,
    "size_hor": Qt.CursorShape.SizeHorCursor,
    "size_ver": Qt.CursorShape.SizeVerCursor,
    "size_fdiag": Qt.CursorShape.SizeFDiagCursor,
    "size_bdiag": Qt.CursorShape.SizeBDiagCursor,
}

# Cursors drawn from tool icons: name -> (icon, hot spot in a 24 px icon).
_ICON_CURSORS = {
    "zoom": ("tool-zoom", 10, 10),
    "dropper": ("tool-dropper", 5, 19),
    "bucket": ("tool-paintbucket", 20, 19),
}


def _cursor(name: str) -> QCursor | Qt.CursorShape:
    if name in _ICON_CURSORS:
        icon_name, x, y = _ICON_CURSORS[name]
        return QCursor(icon(icon_name).pixmap(24, 24), x, y)
    return _CURSORS.get(name, Qt.CursorShape.ArrowCursor)


_KEY_NAMES = {
    Qt.Key.Key_Return: "Enter",
    Qt.Key.Key_Enter: "Enter",
    Qt.Key.Key_Escape: "Escape",
    Qt.Key.Key_Delete: "Delete",
    Qt.Key.Key_Backspace: "Backspace",
    Qt.Key.Key_Insert: "Insert",
    Qt.Key.Key_Left: "Left",
    Qt.Key.Key_Right: "Right",
    Qt.Key.Key_Up: "Up",
    Qt.Key.Key_Down: "Down",
    Qt.Key.Key_Home: "Home",
    Qt.Key.Key_End: "End",
    Qt.Key.Key_Shift: "Shift",
    Qt.Key.Key_Control: "Control",
    Qt.Key.Key_Alt: "Alt",
}


def _checker_brush() -> QBrush:
    size = CHECKER_SIZE
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.fill(QColor(255, 255, 255))
    painter = QPainter(pixmap)
    painter.fillRect(0, 0, size, size, QColor(230, 230, 230))
    painter.fillRect(size, size, size, size, QColor(230, 230, 230))
    painter.end()
    return QBrush(pixmap)


def _modifiers(mods: Qt.KeyboardModifier) -> tb.Modifiers:
    return tb.Modifiers(
        shift=bool(mods & Qt.KeyboardModifier.ShiftModifier),
        ctrl=bool(mods & Qt.KeyboardModifier.ControlModifier),
        alt=bool(mods & Qt.KeyboardModifier.AltModifier),
    )


def _button(button: Qt.MouseButton) -> tb.MouseButton:
    return {
        Qt.MouseButton.LeftButton: tb.MouseButton.LEFT,
        Qt.MouseButton.MiddleButton: tb.MouseButton.MIDDLE,
        Qt.MouseButton.RightButton: tb.MouseButton.RIGHT,
    }.get(button, tb.MouseButton.NONE)


# The keys of the timeline, which must not change the frame in the middle of a drag.
_TIMELINE_KEYS = (Qt.Key.Key_Space, Qt.Key.Key_Left, Qt.Key.Key_Right)


class CanvasView(QGraphicsView):
    cursor_moved = Signal(float, float)
    space_tapped = Signal()  # Space pressed and let go without dragging
    zoom_changed = Signal(float)
    view_changed = Signal()

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        self._scene = QGraphicsScene()
        super().__init__(self._scene, parent)
        self.session = session
        self.sync = SceneSync(self._scene, session)
        self.tool: tb.Tool | None = None
        self.show_grid = False
        self._checker = _checker_brush()
        self._space_down = False
        self._space_panned = False  # it was held to pan: letting go does not play
        self._panning = False
        self._pan_last = QPointF()
        self._tool_button: tb.MouseButton | None = None

        self._scene.setSceneRect(-SCENE_EXTENT, -SCENE_EXTENT, 2 * SCENE_EXTENT, 2 * SCENE_EXTENT)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.horizontalScrollBar().valueChanged.connect(self.view_changed)
        self.verticalScrollBar().valueChanged.connect(self.view_changed)
        session.document.changed.connect(self._on_document_changed)
        session.document_replaced.connect(self._on_document_replaced)
        session.rig.changed.connect(lambda _: self.viewport().update())
        session.selection.changed.connect(lambda _ids: self.viewport().update())

    # --- zoom ------------------------------------------------------------

    @property
    def zoom(self) -> float:
        return zoom_of(self)

    def pixel_size(self) -> float:
        return 1.0 / self.zoom

    def set_zoom(self, zoom: float, anchor: QPointF | None = None) -> None:
        """Zoom keeping the document point under ``anchor`` (viewport px) fixed."""
        zoom = max(MIN_ZOOM, min(MAX_ZOOM, zoom))
        if anchor is None:
            anchor = QPointF(self.viewport().rect().center())
        before = to_document(self, anchor)
        self.setTransform(QTransform.fromScale(zoom, zoom))
        after = to_document(self, anchor)
        self._scroll_by_document(before.x - after.x, before.y - after.y)
        self.zoom_changed.emit(zoom)
        self.view_changed.emit()

    def zoom_by(self, factor: float, anchor: QPointF | None = None) -> None:
        self.set_zoom(self.zoom * factor, anchor)

    def fit_document(self) -> None:
        doc = self.session.document
        self.fit_rect(QRectF(0, 0, doc.width, doc.height))

    def fit_rect(self, rect: QRectF, margin: float = 0.1) -> None:
        """Zoom and scroll so ``rect`` (document units) fills the view with a margin."""
        size = max(rect.width(), rect.height(), 1e-6)
        mx, my = max(rect.width(), size * 0.01) * margin, max(rect.height(), size * 0.01) * margin
        rect = rect.adjusted(-mx, -my, mx, my)
        vp = self.viewport().rect()
        zoom = min(vp.width() / rect.width(), vp.height() / rect.height())
        zoom = max(MIN_ZOOM, min(MAX_ZOOM, zoom))
        self.setTransform(QTransform.fromScale(zoom, zoom))
        self.centerOn(rect.center())
        self.zoom_changed.emit(self.zoom)
        self.view_changed.emit()

    def center_page(self) -> None:
        doc = self.session.document
        self.centerOn(QRectF(0, 0, doc.width, doc.height).center())
        self.view_changed.emit()

    def _scroll_by_document(self, dx: float, dy: float) -> None:
        h, v = self.horizontalScrollBar(), self.verticalScrollBar()
        h.setValue(round(h.value() + dx * self.zoom))
        v.setValue(round(v.value() + dy * self.zoom))

    # --- painting --------------------------------------------------------

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        painter.fillRect(rect, QColor(theme.colors().desk))
        doc = self.session.document
        page = QRectF(0, 0, doc.width, doc.height)
        brush = QBrush(self._checker)
        brush.setTransform(QTransform.fromScale(1 / self.zoom, 1 / self.zoom))
        painter.fillRect(page, brush)
        if doc.background is not None:
            painter.fillRect(page, to_qcolor(doc.background))

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:
        doc = self.session.document
        page = QRectF(0, 0, doc.width, doc.height)
        if self.show_grid:
            draw_grid(painter, page.intersected(rect), doc.grid_spacing, self.zoom)
        pen = QPen(QColor(90, 90, 90), 1)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(page)
        if self.tool is not None:
            painter.save()
            painter.resetTransform()
            bones = bone_overlays(self.session, self.tool.hot_bone())
            draw_overlays(painter, self, [*bones, *self.tool.overlays(self.pixel_size())])
            painter.restore()

    # --- events ----------------------------------------------------------

    def _pointer_event(self, event: QMouseEvent, button: tb.MouseButton) -> tb.PointerEvent:
        return tb.PointerEvent(
            pos=to_document(self, event.position()),
            button=button,
            modifiers=_modifiers(event.modifiers()),
            pixel_size=self.pixel_size(),
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.setFocus()
        if event.button() == Qt.MouseButton.MiddleButton or (
            self._space_down and event.button() == Qt.MouseButton.LeftButton
        ):
            self._panning = True
            self._space_panned = self._space_down
            self._pan_last = event.position()
            self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        if self.tool is not None and event.button() == Qt.MouseButton.LeftButton:
            self._tool_button = tb.MouseButton.LEFT
            self.tool.press(self._pointer_event(event, tb.MouseButton.LEFT))
            self.viewport().update()
        elif self.tool is not None and event.button() == Qt.MouseButton.RightButton:
            self._release_lost_button(event)
            if self._tool_button is not None:  # in the middle of a drag
                return
            self.tool.context_click(self._pointer_event(event, tb.MouseButton.RIGHT))
            self.viewport().update()

    def _release_lost_button(self, event: QMouseEvent) -> None:
        """Finish a drag whose button is no longer down: its release went elsewhere (a dialog
        took the mouse, say). Otherwise the tool would go on dragging with no button."""
        if self._tool_button is None or self.tool is None:
            return
        if not event.buttons() & Qt.MouseButton.LeftButton:
            self.tool.release(self._pointer_event(event, tb.MouseButton.LEFT))
            self._tool_button = None

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self._release_lost_button(event)
        doc_pos = to_document(self, event.position())
        self.cursor_moved.emit(doc_pos.x, doc_pos.y)
        if self._panning:
            delta = event.position() - self._pan_last
            self._pan_last = event.position()
            h, v = self.horizontalScrollBar(), self.verticalScrollBar()
            h.setValue(round(h.value() - delta.x()))
            v.setValue(round(v.value() - delta.y()))
            return
        if self.tool is None:
            return
        button = self._tool_button or tb.MouseButton.NONE
        self.tool.move(self._pointer_event(event, button))
        if self._tool_button is None and not self._space_down:
            self._update_cursor(doc_pos)
        self.viewport().update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._panning and event.button() in (
            Qt.MouseButton.MiddleButton,
            Qt.MouseButton.LeftButton,
        ):
            self._panning = False
            self._restore_cursor()
            return
        if self.tool is not None and event.button() == Qt.MouseButton.LeftButton:
            if self._tool_button is not None:
                self.tool.release(self._pointer_event(event, tb.MouseButton.LEFT))
            self._tool_button = None
            self.viewport().update()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        # A second press, flagged so tools can react to double clicks.
        if self.tool is not None and event.button() == Qt.MouseButton.LeftButton:
            self.setFocus()
            self._tool_button = tb.MouseButton.LEFT
            pointer = self._pointer_event(event, tb.MouseButton.LEFT)
            self.tool.press(replace(pointer, double_click=True))
            self.viewport().update()
            return
        self.mousePressEvent(event)

    def _key_event(self, event: QKeyEvent) -> tb.KeyEvent | None:
        key = event.key()
        name = _KEY_NAMES.get(Qt.Key(key), "")
        if not name and Qt.Key.Key_A <= key <= Qt.Key.Key_Z:
            name = chr(key)  # event.text() is a control character while Ctrl is held
        elif not name:
            name = event.text().upper()
        text = event.text() if event.text().isprintable() else ""
        return tb.KeyEvent(name, _modifiers(event.modifiers()), text) if name else None

    def event(self, event: QEvent) -> bool:
        # Let the active tool claim keys that are also menu shortcuts.
        if event.type() == QEvent.Type.ShortcutOverride and self.tool is not None:
            assert isinstance(event, QKeyEvent)
            key = self._key_event(event)
            if key is not None and self.tool.wants_key(key):
                event.accept()
                return True
            # Space comes here, as a tap plays only if it was not held to pan. And nothing changes
            # the frame in the middle of a drag.
            dragging = self._tool_button is not None and event.key() in _TIMELINE_KEYS
            if dragging or event.key() == Qt.Key.Key_Space:
                event.accept()
                return True
        return super().event(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        steps = event.angleDelta().y() / 120
        if steps:
            self.zoom_by(WHEEL_ZOOM_STEP**steps, event.position())
        event.accept()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = self._key_event(event)
        typing = self.tool is not None and key is not None and self.tool.wants_key(key)
        if self._tool_button is not None and not typing and event.key() in _TIMELINE_KEYS:
            return
        if event.key() == Qt.Key.Key_Space and not typing:
            if not event.isAutoRepeat():
                self._space_down = True
                self._space_panned = False
                self.viewport().setCursor(Qt.CursorShape.OpenHandCursor)
            return
        if self.tool is not None and key is not None and self.tool.key_press(key):
            self.viewport().update()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            tapped = self._space_down and not self._space_panned
            self._space_down = False
            self._restore_cursor()
            if tapped:
                self.space_tapped.emit()
            return
        super().keyReleaseEvent(event)

    def _update_cursor(self, pos: Point) -> None:
        if self.tool is None:
            return
        self.viewport().setCursor(_cursor(self.tool.cursor_at(pos, self.pixel_size())))

    def _restore_cursor(self) -> None:
        if self.tool is not None:
            self.viewport().setCursor(_cursor(self.tool.cursor))
        else:
            self.viewport().unsetCursor()

    def set_tool(self, tool: tb.Tool) -> None:
        if self.tool is not None:
            self.tool.deactivate()
        self.tool = tool
        tool.activate()
        self._restore_cursor()
        self.viewport().update()

    def _on_document_changed(self, _change: object) -> None:
        self.viewport().update()

    def _on_document_replaced(self, doc: object) -> None:
        self.session.document.changed.connect(self._on_document_changed)
        self.fit_document()
