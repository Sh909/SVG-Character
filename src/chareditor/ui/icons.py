"""Monochrome SVG icons tinted with the current theme colors.

Icons live in ``resources/icons/<name>.svg`` and draw with ``currentColor``.
The engine renders them on demand, so they follow light/dark changes without
having to be rebuilt.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QIcon, QIconEngine, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from chareditor.ui import theme

ICON_DIR = Path(__file__).parent / "resources" / "icons"


@cache
def _svg_source(name: str) -> str:
    path = ICON_DIR / f"{name}.svg"
    return path.read_text(encoding="utf-8") if path.exists() else ""


def has_icon(name: str) -> bool:
    return bool(_svg_source(name))


def _color_for(mode: QIcon.Mode, state: QIcon.State) -> str:
    c = theme.colors()
    if mode == QIcon.Mode.Disabled:
        return c.disabled_text
    if mode == QIcon.Mode.Selected:
        return c.accent_text
    if state == QIcon.State.On:
        return c.accent
    return c.text


class TintedSvgIconEngine(QIconEngine):
    def __init__(self, name: str) -> None:
        super().__init__()
        self.name = name

    def paint(self, painter: QPainter, rect: QRect, mode: QIcon.Mode, state: QIcon.State) -> None:
        source = _svg_source(self.name).replace("currentColor", _color_for(mode, state))
        renderer = QSvgRenderer(QByteArray(source.encode("utf-8")))
        renderer.render(painter, rect)

    def pixmap(self, size: QSize, mode: QIcon.Mode, state: QIcon.State) -> QPixmap:
        image = QImage(size, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint(painter, QRect(QPoint(0, 0), size), mode, state)
        painter.end()
        return QPixmap.fromImage(image)

    def clone(self) -> QIconEngine:
        return TintedSvgIconEngine(self.name)


def icon(name: str) -> QIcon:
    """Theme-tinted icon, or an empty icon when ``name`` has no SVG file."""
    return QIcon(TintedSvgIconEngine(name)) if has_icon(name) else QIcon()


APP_ICON_PATH = ICON_DIR.parent / "app-icon.svg"
APP_ICON_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def app_icon() -> QIcon:
    """The full-colour application icon, rendered from ``resources/app-icon.svg``."""
    renderer = QSvgRenderer(str(APP_ICON_PATH))
    result = QIcon()
    for size in APP_ICON_SIZES:
        image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter)
        painter.end()
        result.addPixmap(QPixmap.fromImage(image))
    return result
