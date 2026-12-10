"""Editor selection state.

Selection lives in ``core`` (not the UI) so tools, the CLI and the future MCP
server share it. Changing the selection is not an undoable document edit.
"""

from __future__ import annotations

from collections.abc import Iterable

from chareditor.core.document import Document, DocumentChange, Layer, Node
from chareditor.core.events import Signal


class Selection:
    def __init__(self, document: Document) -> None:
        self.changed: Signal[list[str]] = Signal()
        # Emitted with the id of the new current layer.
        self.layer_changed: Signal[str] = Signal()
        self._ids: list[str] = []
        self._current_layer_id: str | None = None
        self._document: Document | None = None
        self.document = document

    @property
    def document(self) -> Document:
        assert self._document is not None
        return self._document

    @document.setter
    def document(self, doc: Document) -> None:
        if self._document is not None:
            self._document.changed.disconnect(self._on_document_changed)
        self._document = doc
        doc.changed.connect(self._on_document_changed)
        self._ids = []
        layers = doc.layers()
        self._current_layer_id = layers[0].id if layers else None
        self.changed.emit([])

    # --- queries ----------------------------------------------------------

    @property
    def ids(self) -> list[str]:
        return list(self._ids)

    def nodes(self) -> list[Node]:
        return [n for i in self._ids if (n := self.document.find(i)) is not None]

    def is_empty(self) -> bool:
        return not self._ids

    def __contains__(self, node_id: object) -> bool:
        return node_id in self._ids

    def current_layer(self) -> Layer:
        """Layer that receives newly created objects."""
        if self._current_layer_id:
            node = self.document.find(self._current_layer_id)
            if isinstance(node, Layer):
                return node
        layers = self.document.layers()
        if not layers:
            layer = Layer(name="Layer 1")
            self.document.append(layer)
            layers = [layer]
        self._current_layer_id = layers[-1].id
        return layers[-1]

    def set_current_layer(self, layer_id: str) -> None:
        if layer_id != self._current_layer_id:
            self._current_layer_id = layer_id
            self.layer_changed.emit(layer_id)

    # --- mutation ---------------------------------------------------------

    def set(self, ids: Iterable[str]) -> None:
        new = list(dict.fromkeys(ids))
        if new != self._ids:
            self._ids = new
            self._sync_current_layer()
            self.changed.emit(self.ids)

    def add(self, ids: Iterable[str]) -> None:
        self.set([*self._ids, *ids])

    def toggle(self, node_id: str) -> None:
        if node_id in self._ids:
            self.set(i for i in self._ids if i != node_id)
        else:
            self.add([node_id])

    def clear(self) -> None:
        self.set([])

    def _sync_current_layer(self) -> None:
        for node in self.nodes():
            for anc in node.ancestors():
                if isinstance(anc, Layer):
                    self.set_current_layer(anc.id)
                    return

    def _on_document_changed(self, change: DocumentChange) -> None:
        if not change.structural:
            return
        alive = [i for i in self._ids if self._is_attached(i)]
        if alive != self._ids:
            self._ids = alive
            self.changed.emit(self.ids)

    def _is_attached(self, node_id: str) -> bool:
        node = self.document.find(node_id)
        return node is not None and node.document() is self.document
