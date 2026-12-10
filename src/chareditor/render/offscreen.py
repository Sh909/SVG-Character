"""Render documents to images without any window.

Run with ``QT_QPA_PLATFORM=offscreen`` on machines without a display. This is
the base for the PNG / sprite sheet export, the CLI and the MCP server.
"""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter

from chareditor.core.document import Document
from chareditor.core.geometry.transform import BBox
from chareditor.core.rig import Display
from chareditor.render.painter import paint_document

MAX_IMAGE_SIDE = 32767  # pixels; QPainter cannot draw on larger images


class ImageTooBigError(ValueError):
    """The requested image cannot be made (message for the user)."""


def ensure_gui_application() -> QGuiApplication:
    """Return the running Qt application, creating a headless one if needed."""
    app = QGuiApplication.instance()
    if app is None:
        # Qt's offscreen platform finds no fonts on Windows; the native one
        # needs no window there either.
        platform = "windows" if sys.platform == "win32" else "offscreen"
        os.environ.setdefault("QT_QPA_PLATFORM", platform)
        app = QGuiApplication([])
    assert isinstance(app, QGuiApplication)
    return app


def render_to_image(doc: Document, scale: float = 1.0, display: Display | None = None) -> QImage:
    """Render the document area to a premultiplied ARGB image (transparent
    background), as ``display`` shows it (``RigState.display``)."""
    return render_region(doc, BBox(0.0, 0.0, doc.width, doc.height), scale, display)


def render_region(
    doc: Document, rect: BBox, scale: float = 1.0, display: Display | None = None
) -> QImage:
    """Render ``rect`` (document coordinates, also outside the page) to a
    transparent premultiplied ARGB image ``scale`` times its size."""
    ensure_gui_application()
    width = max(1, round(rect.width * scale))
    height = max(1, round(rect.height * scale))
    too_big = ImageTooBigError(
        f"The image would be {width} x {height} pixels, too big: use a smaller scale or area"
    )
    if max(width, height) > MAX_IMAGE_SIDE:
        raise too_big
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    if image.isNull():  # not enough memory
        raise too_big
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    try:
        painter.scale(scale, scale)
        painter.translate(-rect.x, -rect.y)
        paint_document(painter, doc, display=display)
    finally:
        painter.end()
    return image
