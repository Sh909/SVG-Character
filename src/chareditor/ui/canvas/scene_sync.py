"""Keeps QGraphicsItems in sync with the document model.

Items are pure views: each one only knows its node id and reads geometry and
style from the model when asked to paint. Structural changes rebuild the item
list; property changes refresh the affected items.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QGraphicsItem, QGraphicsScene, QStyleOptionGraphicsItem, QWidget

from chareditor.core.document import Document, DocumentChange
from chareditor.core.elements import Element
from chareditor.core.rig import REST, Display
from chareditor.core.session import Session
from chareditor.render.painter import paint_element_local
from chareditor.render.qt_path import element_path, to_qpainter_path, to_qtransform


class ElementItem(QGraphicsItem):
    def __init__(self, sync: SceneSync, node_id: str) -> None:
        super().__init__()
        self._sync = sync
        self.node_id = node_id

    def element(self) -> Element | None:
        node = self._sync.document.find(self.node_id)
        return node if isinstance(node, Element) else None

    def boundingRect(self) -> QRectF:
        element = self.element()
        if element is None:
            return QRectF()
        outline = self._sync.display.deformed.get(self.node_id)
        path = element_path(element) if outline is None else to_qpainter_path(outline)
        rect = path.boundingRect()
        margin = 1.0
        if element.style.stroke is not None:
            # Generous margin for miter joins.
            margin += element.style.stroke_width * 2
        return rect.adjusted(-margin, -margin, margin, margin)

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        element = self.element()
        if element is not None:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            display = self._sync.display
            outline = display.deformed.get(self.node_id)
            paint_element_local(painter, element, display.style(element), outline, display.meshes)

    def refresh(self, z: float) -> None:
        element = self.element()
        if element is None:
            return
        self.prepareGeometryChange()
        display = self._sync.display
        self.setTransform(to_qtransform(display.world(element)))
        self.setVisible(display.visible(element))
        self.setZValue(z)
        self.update()


class SceneSync:
    def __init__(self, scene: QGraphicsScene, session: Session) -> None:
        self.scene = scene
        self.session = session
        self._items: dict[str, ElementItem] = {}
        self._document: Document | None = None
        # What is shown (posed, animated visibility); the rest pose in edit mode.
        self.display: Display = REST
        session.document_replaced.connect(self._attach)
        session.rig.changed.connect(lambda _: self.refresh_all())
        self._attach(session.document)

    @property
    def document(self) -> Document:
        assert self._document is not None
        return self._document

    def _attach(self, doc: Document) -> None:
        if self._document is not None:
            self._document.changed.disconnect(self._on_changed)
        self._document = doc
        doc.changed.connect(self._on_changed)
        self.display = self.session.rig.display(doc)
        self.rebuild()

    def rebuild(self) -> None:
        for item in self._items.values():
            self.scene.removeItem(item)
        self._items.clear()
        for z, node in enumerate(self.document.walk()):
            if isinstance(node, Element):
                item = ElementItem(self, node.id)
                self.scene.addItem(item)
                self._items[node.id] = item
                item.refresh(z)

    def refresh_all(self) -> None:
        self.display = self.session.rig.display(self.document)
        for item in self._items.values():
            item.refresh(item.zValue())

    def item_for(self, node_id: str) -> ElementItem | None:
        return self._items.get(node_id)

    def _on_changed(self, change: DocumentChange) -> None:
        self.display = self.session.rig.display(self.document)
        if change.structural:
            self.rebuild()
            return
        # A group change (transform, clip, mask) affects every element inside;
        # each item is refreshed once even when the change lists its ancestors.
        ids: set[str] = set()
        for node_id in change.node_ids:
            if node_id in ids:
                continue
            node = self.document.find(node_id)
            ids |= {n.id for n in node.walk()} if node is not None else {node_id}
        for element_id in ids:
            item = self._items.get(element_id)
            if item is not None:
                item.refresh(item.zValue())
