"""Paint a Document with QPainter (used by the canvas items and offscreen export)."""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QGradient,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygonF,
    QRadialGradient,
    QTransform,
)

from chareditor.core.clipping import clip_area, masks_for
from chareditor.core.document import Container, Document, Node
from chareditor.core.elements import Element
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import Transform
from chareditor.core.gradient_bands import GradientBands, bent_bands
from chareditor.core.mesh import AnyMesh
from chareditor.core.rig import Display
from chareditor.core.style import (
    Color,
    FillRule,
    LinearGradient,
    LineCap,
    LineJoin,
    Paint,
    Spread,
    Style,
)
from chareditor.render.qt_path import element_path, to_qcolor, to_qpainter_path, to_qtransform

CAP_STYLES = {
    LineCap.BUTT: Qt.PenCapStyle.FlatCap,
    LineCap.ROUND: Qt.PenCapStyle.RoundCap,
    LineCap.SQUARE: Qt.PenCapStyle.SquareCap,
}
JOIN_STYLES = {
    LineJoin.MITER: Qt.PenJoinStyle.SvgMiterJoin,
    LineJoin.ROUND: Qt.PenJoinStyle.RoundJoin,
    LineJoin.BEVEL: Qt.PenJoinStyle.BevelJoin,
}
_SPREADS = {
    Spread.PAD: QGradient.Spread.PadSpread,
    Spread.REFLECT: QGradient.Spread.ReflectSpread,
    Spread.REPEAT: QGradient.Spread.RepeatSpread,
}


HARD_STOP_GAP = 1e-4


def make_brush_for(paint: Paint | None) -> QBrush:
    """Brush for a paint in the element's local coordinates."""
    if paint is None:
        return QBrush(Qt.BrushStyle.NoBrush)
    if isinstance(paint, Color):
        return QBrush(to_qcolor(paint))
    gradient: QLinearGradient | QRadialGradient
    if isinstance(paint, LinearGradient):
        gradient = QLinearGradient(paint.x1, paint.y1, paint.x2, paint.y2)
    else:
        gradient = QRadialGradient(paint.cx, paint.cy, paint.r, paint.fx, paint.fy)
    gradient.setSpread(_SPREADS[paint.spread])
    previous = -1.0
    for stop in paint.sorted_stops():
        # Two stops at one place are a hard edge, but Qt would keep only the last.
        offset = max(min(1.0, max(0.0, stop.offset)), previous + HARD_STOP_GAP)
        gradient.setColorAt(min(1.0, offset), to_qcolor(stop.color))
        previous = offset
    brush = QBrush(gradient)
    brush.setTransform(to_qtransform(paint.transform))
    return brush


def make_pen(style: Style) -> QPen:
    if style.stroke is None or style.stroke_width <= 0:
        return QPen(Qt.PenStyle.NoPen)
    pen = QPen(make_brush_for(style.stroke), style.stroke_width)
    pen.setCapStyle(CAP_STYLES[style.stroke_linecap])
    pen.setJoinStyle(JOIN_STYLES[style.stroke_linejoin])
    pen.setMiterLimit(style.stroke_miterlimit)
    return pen


def make_brush(style: Style) -> QBrush:
    return make_brush_for(style.fill)


def _shape_path(element: Element, outline: PathData | None) -> QPainterPath:
    return element_path(element) if outline is None else to_qpainter_path(outline)


@lru_cache(maxsize=64)
def _band_paths(bands: GradientBands) -> tuple[tuple[QColor, QPainterPath], ...]:
    result = []
    for band, color in enumerate(bands.colors):
        if color.a == 0:
            continue
        path = QPainterPath()
        path.setFillRule(Qt.FillRule.OddEvenFill)
        for polygon in bands.polygons(band):
            path.addPolygon(QPolygonF([QPointF(p.x, p.y) for p in polygon]))
            path.closeSubpath()
        result.append((to_qcolor(color), path))
    return tuple(result)


def _paint_bands(painter: QPainter, area: QPainterPath, bands: GradientBands) -> None:
    """Fill ``area`` with a gradient bent into bands. Bands are not smoothed, because smoothing
    both sides of a shared edge lets the background show through as a thin line. The edge of
    the area must be, and Qt does not smooth clip paths, so the bands go to a layer that a
    smooth mask of the area cuts."""
    device = painter.device()
    bounds = QRect(0, 0, device.width(), device.height())
    rect = painter.combinedTransform().mapRect(area.boundingRect()).toAlignedRect()
    rect = rect.adjusted(-1, -1, 1, 1).intersected(bounds)
    if rect.isEmpty():
        return
    ratio = device.devicePixelRatioF()
    to_layer = painter.combinedTransform() * QTransform.fromTranslate(-rect.x(), -rect.y())

    def layer() -> tuple[QImage, QPainter]:
        image = QImage(rect.size() * ratio, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(ratio)
        image.fill(Qt.GlobalColor.transparent)
        layer_painter = QPainter(image)
        layer_painter.setTransform(to_layer)
        layer_painter.setPen(Qt.PenStyle.NoPen)
        return image, layer_painter

    content, p = layer()
    for color, path in _band_paths(bands):
        p.setBrush(color)
        p.drawPath(path)
    mask, m = layer()
    m.setRenderHint(QPainter.RenderHint.Antialiasing)
    m.setBrush(Qt.GlobalColor.black)
    m.drawPath(area)
    m.end()
    p.setWorldTransform(QTransform())
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
    p.drawImage(0, 0, mask)
    p.end()
    painter.save()
    painter.setWorldTransform(QTransform())
    painter.setViewTransformEnabled(False)
    painter.drawImage(rect.topLeft(), content)
    painter.restore()


def _stroke_area(path: QPainterPath, pen: QPen) -> QPainterPath:
    stroker = QPainterPathStroker(pen)
    stroker.setWidth(pen.widthF())
    return stroker.createStroke(path)


def _paint_shape(
    painter: QPainter,
    element: Element,
    style: Style,
    outline: PathData | None = None,
    meshes: Mapping[str, AnyMesh] | None = None,
) -> None:
    painter.setOpacity(painter.opacity() * style.opacity)
    pen = make_pen(style)
    path = _shape_path(element, outline)
    if style.fill_rule == FillRule.EVENODD:
        path.setFillRule(Qt.FillRule.OddEvenFill)
    fill = bent_bands(element, style.fill, meshes)
    stroke = None
    if pen.style() != Qt.PenStyle.NoPen:
        reach = style.stroke_width * max(1.0, style.stroke_miterlimit)
        stroke = bent_bands(element, style.stroke, meshes, reach)
    if fill is None and stroke is None:
        painter.setPen(pen)
        painter.setBrush(make_brush(style))
        painter.drawPath(path)
        return
    if fill is not None:
        _paint_bands(painter, path, fill)
    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(make_brush(style))
        painter.drawPath(path)
    if stroke is not None:
        _paint_bands(painter, _stroke_area(path, pen), stroke)
    else:
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)


def _paint_clipped(
    painter: QPainter,
    element: Element,
    style: Style,
    outline: PathData | None = None,
    meshes: Mapping[str, AnyMesh] | None = None,
) -> None:
    clip = clip_area(element)
    if clip is not None:
        painter.setClipPath(to_qpainter_path(clip), Qt.ClipOperation.IntersectClip)
    _paint_shape(painter, element, style, outline, meshes)


def paint_element_local(
    painter: QPainter,
    element: Element,
    style: Style | None = None,
    outline: PathData | None = None,
    meshes: Mapping[str, AnyMesh] | None = None,
) -> None:
    """Paint ``element`` in its local coordinates (caller sets the transform),
    with its clip and mask and those of its groups. ``style`` replaces the
    element's own (animated opacity and colours, ``Display.style``), ``outline``
    its shape (bent by bones, ``Display.deformed``) and ``meshes`` the meshes its gradients
    bend through (animated ones, ``Display.meshes``)."""
    style = style or element.style
    painter.save()
    try:
        masks = masks_for(element)
        if masks:
            _paint_masked(painter, element, style, masks, outline, meshes)
        else:
            _paint_clipped(painter, element, style, outline, meshes)
    finally:
        painter.restore()


def _device_rect(painter: QPainter, element: Element, outline: PathData | None = None) -> QRect:
    """Device pixels (logical) the element can cover, limited to the device."""
    local = _shape_path(element, outline).boundingRect()
    margin = 1.0 + (element.style.stroke_width * 2 if element.style.stroke is not None else 0.0)
    local = local.adjusted(-margin, -margin, margin, margin)
    device = painter.device()
    bounds = QRect(0, 0, device.width(), device.height())
    return painter.combinedTransform().mapRect(local).toAlignedRect().intersected(bounds)


def _paint_masked(
    painter: QPainter,
    element: Element,
    style: Style,
    masks: list[tuple[Node, Transform]],
    outline: PathData | None = None,
    meshes: Mapping[str, AnyMesh] | None = None,
) -> None:
    """Paint into an image, multiply it by each mask's luminance times alpha and
    draw the image (SVG luminance masks)."""
    rect = _device_rect(painter, element, outline)
    if rect.isEmpty():
        return
    ratio = painter.device().devicePixelRatioF()
    size = rect.size() * ratio
    to_device = painter.combinedTransform() * QTransform.fromTranslate(-rect.x(), -rect.y())

    def layer(fill: Qt.GlobalColor) -> tuple[QImage, QPainter]:
        image = QImage(size, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(ratio)
        image.fill(fill)
        p = QPainter(image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setTransform(to_device)
        return image, p

    content, p = layer(Qt.GlobalColor.transparent)
    p.setOpacity(painter.opacity())
    _paint_clipped(p, element, style, outline, meshes)
    p.end()
    for mask, to_local in masks:
        # Over black, the gray level is luminance times alpha.
        image, m = layer(Qt.GlobalColor.black)
        m.setTransform(to_qtransform(to_local) * to_device)
        paint_node(m, mask)
        m.end()
        gray = image.convertToFormat(QImage.Format.Format_Grayscale8)
        alpha = QImage(
            gray.constBits(), gray.width(), gray.height(), gray.bytesPerLine(),
            QImage.Format.Format_Alpha8,
        ).copy()  # fmt: skip
        alpha.setDevicePixelRatio(ratio)
        c = QPainter(content)
        c.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        c.drawImage(0, 0, alpha)
        c.end()
    painter.setWorldTransform(QTransform())
    painter.setViewTransformEnabled(False)
    painter.setOpacity(1.0)
    painter.drawImage(rect.topLeft(), content)


def paint_node(
    painter: QPainter,
    node: Node,
    display: Display | None = None,
    base: QTransform | None = None,
) -> None:
    """Paint ``node`` and its subtree; the painter must be in parent coordinates.

    ``display`` poses bound nodes and overrides visibility (``core/rig.py``);
    ``base`` is the document to device transform its deltas are applied in.
    """
    if not (display.shown(node) if display is not None else node.is_shown()):
        return
    painter.save()
    if display is not None and base is not None and node.id in display.deltas:
        world = display.deltas[node.id] @ node.world_transform()
        painter.setWorldTransform(to_qtransform(world) * base)
    else:
        painter.setTransform(to_qtransform(node.transform), combine=True)
    if isinstance(node, Container):
        for child in node.children:
            paint_node(painter, child, display, base)
    elif isinstance(node, Element):
        if display is None:
            paint_element_local(painter, node)
        else:
            paint_element_local(
                painter, node, display.style(node), display.deformed.get(node.id), display.meshes
            )
    painter.restore()


def paint_document(
    painter: QPainter,
    doc: Document,
    draw_background: bool = True,
    display: Display | None = None,
) -> None:
    """Paint the whole document in document coordinates (as ``display`` shows it)."""
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if draw_background and doc.background is not None:
        painter.fillRect(QRectF(0, 0, doc.width, doc.height), to_qcolor(doc.background))
    base = painter.worldTransform()
    for child in doc.children:
        paint_node(painter, child, display, base)
