"""Geometric queries on the document: bounding boxes and hit testing.

Implemented with QPainterPath (QtGui only), so it works headless.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainterPath, QPainterPathStroker

from chareditor.core.clipping import clip_area
from chareditor.core.document import Container, Document, Layer, Node
from chareditor.core.elements import Element
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.rig import Display
from chareditor.core.style import FillRule
from chareditor.render.painter import CAP_STYLES, JOIN_STYLES
from chareditor.render.qt_path import (
    element_path,
    to_bbox,
    to_qpainter_path,
    to_qtransform,
    world_path,
)


def _stroke_area(element: Element, path: QPainterPath, extra_width: float = 0.0) -> QPainterPath:
    """Area covered by the element's stroke (``path`` in document coordinates)."""
    stroker = QPainterPathStroker()
    stroker.setCapStyle(CAP_STYLES[element.style.stroke_linecap])
    stroker.setJoinStyle(JOIN_STYLES[element.style.stroke_linejoin])
    stroker.setMiterLimit(element.style.stroke_miterlimit)
    stroke_width = element.style.stroke_width if element.style.stroke is not None else 0.0
    scale = abs(element.world_transform().determinant()) ** 0.5
    stroker.setWidth(stroke_width * scale + extra_width)
    return stroker.createStroke(path)


def world_clip(element: Element, world: Transform | None = None) -> QPainterPath | None:
    """The element's clip region in document coordinates (None without clip);
    ``world`` overrides the element's world transform (posed)."""
    clip = clip_area(element)
    if clip is None:
        return None
    world = world or element.world_transform()
    return to_qtransform(world).map(to_qpainter_path(clip))


def node_bbox(node: Node, visual: bool = False) -> BBox | None:
    """Bounding box in document coordinates (None if empty). ``visual`` includes
    the stroke width, as Inkscape's visual bounding box. Clips cut it."""
    rect: QRectF | None = None
    for n in node.walk():
        if isinstance(n, Element) and n.visible:
            path = world_path(n)
            if path.isEmpty():
                continue
            if visual and n.style.stroke is not None and n.style.stroke_width > 0:
                path = path.united(_stroke_area(n, path))
            clip = world_clip(n)
            if clip is not None:
                path = path.intersected(clip)
                if path.isEmpty():
                    continue
            r = path.boundingRect()
            rect = r if rect is None else rect.united(r)
    return to_bbox(rect) if rect is not None else None


def nodes_bbox(nodes: list[Node], visual: bool = False) -> BBox | None:
    result: BBox | None = None
    for node in nodes:
        box = node_bbox(node, visual)
        if box is not None:
            result = box if result is None else result.united(box)
    return result


def selectable_ancestor(node: Node) -> Node:
    """The object a click on ``node`` selects: its top-level ancestor inside a layer."""
    current = node
    while current.parent is not None and not isinstance(current.parent, Layer | Document):
        current = current.parent
    return current


def _element_hit(
    element: Element,
    point: QPointF,
    tolerance: float,
    world: Transform | None = None,
    outline: PathData | None = None,
) -> bool:
    clip = world_clip(element, world)
    if clip is not None and not clip.contains(point):
        return False
    if world is None:
        path = world_path(element)
    else:
        local = element_path(element) if outline is None else to_qpainter_path(outline)
        path = to_qtransform(world).map(local)
    if element.style.fill_rule == FillRule.EVENODD:
        path.setFillRule(Qt.FillRule.OddEvenFill)
    if element.style.fill is not None and path.contains(point):
        return True
    return _stroke_area(element, path, 2 * tolerance).contains(point)


def hit_test(
    doc: Document,
    point: Point,
    tolerance: float = 0.0,
    display: Display | None = None,
) -> Element | None:
    """Topmost visible, unlocked element under ``point`` (document coordinates),
    as ``display`` shows it when given (posed, animated visibility)."""
    q = QPointF(point.x, point.y)
    elements = [
        n
        for n in doc.walk()
        if isinstance(n, Element)
        and (display.visible(n) if display is not None else n.is_effectively_visible())
        and not n.is_effectively_locked()
    ]
    for element in reversed(elements):
        world = display.world(element) if display is not None else None
        outline = display.deformed.get(element.id) if display is not None else None
        if _element_hit(element, q, tolerance, world, outline):
            return element
    return None


def selectable_in_rect(doc: Document, box: BBox) -> list[str]:
    """Ids of selectable objects whose bounding box lies fully inside ``box``."""
    result: list[str] = []
    for layer in doc.children:
        if not isinstance(layer, Container) or not layer.is_effectively_visible():
            continue
        if layer.is_effectively_locked():
            continue
        for child in layer.children:
            if not child.visible or child.locked:
                continue
            child_box = node_bbox(child)
            if child_box is not None and box.contains_rect(child_box):
                result.append(child.id)
    return result
