"""Layers panel: tree of layers, groups and objects.

- Topmost objects are listed first (reverse paint order), as in Inkscape.
- Clicking a layer makes it the current layer; clicking objects selects them
  (also hidden or locked ones, which cannot be picked on the canvas).
- Double-click a name to rename it; the Show / Lock columns toggle
  visibility and locking.
- Drag and drop reorders and reparents (objects keep their place on the canvas).
- Right click: make a group a switch group, or show a child in its switch
  group (keyed at the current frame in pose mode with an animation).
  Children a switch group does not show are greyed out.

The tree is a view of the document: every change goes through commands.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QBrush, QDropEvent, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QMenu,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.commands.base import Command
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.commands.structure_cmds import (
    StructureError,
    add_layer,
    delete_layer,
    reparent_nodes,
)
from chareditor.core.commands.switch_cmds import SwitchError, set_switch, show_in_switch
from chareditor.core.document import Container, Document, DocumentChange, Group, Layer, Node
from chareditor.core.i18n import tr
from chareditor.core.session import Session

ID_ROLE = Qt.ItemDataRole.UserRole
COL_NAME, COL_SHOW, COL_LOCK = 0, 1, 2


def _label(node: Node) -> str:
    return node.name or node.id  # unnamed objects show their id, as in Inkscape


class LayerTree(QTreeWidget):
    """Tree widget whose drops become ``reparent_nodes`` commands."""

    def __init__(self, panel: LayersPanel) -> None:
        super().__init__()
        self.panel = panel
        self.setColumnCount(3)
        self.setHeaderLabels([tr("Name"), tr("Show"), tr("Lock")])
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked)
        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(COL_NAME, header.ResizeMode.Stretch)
        for col in (COL_SHOW, COL_LOCK):
            header.setSectionResizeMode(col, header.ResizeMode.ResizeToContents)

    def dropEvent(self, event: QDropEvent) -> None:
        target = self.itemAt(event.position().toPoint())
        indicator = self.dropIndicatorPosition()
        moved = [str(i.data(COL_NAME, ID_ROLE)) for i in self.selectedItems()]
        event.ignore()  # the model is changed by a command, not by Qt
        self.panel.drop(moved, target, indicator)


class LayersPanel(QWidget):
    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self._syncing = False
        self._items: dict[str, QTreeWidgetItem] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.tree = LayerTree(self)
        layout.addWidget(self.tree)
        buttons = QHBoxLayout()
        self.add_button = QPushButton(tr("Add layer"))
        self.delete_button = QPushButton(tr("Delete layer"))
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.delete_button)
        layout.addLayout(buttons)

        self.add_button.clicked.connect(self.add_layer)
        self.delete_button.clicked.connect(self.delete_current_layer)
        self.tree.itemSelectionChanged.connect(self._on_tree_selection)
        self.tree.itemChanged.connect(self._on_item_changed)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._context_menu)
        session.selection.changed.connect(lambda _ids: self._sync_selection())
        session.selection.layer_changed.connect(lambda _id: self._mark_current_layer())
        session.document_replaced.connect(self._on_document_replaced)
        session.document.changed.connect(self._on_document_changed)
        self.rebuild()

    # --- building ----------------------------------------------------------------

    def rebuild(self) -> None:
        expanded = {i for i, item in self._items.items() if item.isExpanded()}
        first_build = not self._items
        self._syncing = True
        try:
            self.tree.clear()
            self._items = {}
            for layer in reversed(self.session.document.children):
                self._add_item(self.tree.invisibleRootItem(), layer)
            for node_id, item in self._items.items():
                node = self.session.document.find(node_id)
                is_layer = isinstance(node, Layer)
                item.setExpanded(node_id in expanded or (first_build and is_layer))
        finally:
            self._syncing = False
        self._mark_current_layer()
        self._sync_selection()

    def _add_item(self, parent: QTreeWidgetItem, node: Node) -> None:
        item = QTreeWidgetItem(parent)
        item.setData(COL_NAME, ID_ROLE, node.id)
        flags = (
            Qt.ItemFlag.ItemIsEnabled
            | Qt.ItemFlag.ItemIsSelectable
            | Qt.ItemFlag.ItemIsEditable
            | Qt.ItemFlag.ItemIsDragEnabled
            | Qt.ItemFlag.ItemIsUserCheckable
        )
        if isinstance(node, Container):
            flags |= Qt.ItemFlag.ItemIsDropEnabled
        item.setFlags(flags)
        self._fill_item(item, node)
        self._items[node.id] = item
        if isinstance(node, Container):
            for child in reversed(node.children):
                self._add_item(item, child)

    @staticmethod
    def _fill_item(item: QTreeWidgetItem, node: Node) -> None:
        item.setText(COL_NAME, _label(node))
        kind = tr("switch group") if isinstance(node, Group) and node.switch else node.TYPE
        item.setToolTip(COL_NAME, f"{kind} · {node.id}")
        # Greyed out when its switch group shows another child.
        item.setForeground(
            COL_NAME, QBrush() if node.is_switched_on() else QBrush(Qt.GlobalColor.gray)
        )
        item.setCheckState(
            COL_SHOW, Qt.CheckState.Checked if node.visible else Qt.CheckState.Unchecked
        )
        item.setCheckState(
            COL_LOCK, Qt.CheckState.Checked if node.locked else Qt.CheckState.Unchecked
        )

    def item(self, node_id: str) -> QTreeWidgetItem | None:
        return self._items.get(node_id)

    def _context_menu(self, pos: QPoint) -> None:
        item = self.tree.itemAt(pos)
        if item is None:
            return
        menu = self.context_menu(str(item.data(COL_NAME, ID_ROLE)))
        if not menu.isEmpty():
            menu.popup(self.tree.viewport().mapToGlobal(pos))

    def context_menu(self, node_id: str) -> QMenu:
        """Switch entries for ``node_id`` (and the selection it belongs to)."""
        doc = self.session.document
        node = doc.find(node_id)
        menu = QMenu(self)
        selected = self.session.selection.ids
        ids = selected if node_id in selected else [node_id]
        if isinstance(node, Group):
            action = menu.addAction(tr("Switch Group"))
            action.setCheckable(True)
            action.setChecked(node.switch)
            action.triggered.connect(lambda on: self._run(lambda: set_switch(doc, ids, on)))
        parent = node.parent if node is not None else None
        if isinstance(parent, Group) and parent.switch:
            action = menu.addAction(tr("Show in Switch"))
            action.triggered.connect(
                lambda: self._run(lambda: show_in_switch(doc, self.session.rig, ids))
            )
        return menu

    def _run(self, make: Callable[[], Command]) -> None:
        try:
            cmd = make()
        except SwitchError:
            return
        self.session.execute(cmd)

    # --- model → view --------------------------------------------------------------

    def _on_document_replaced(self, doc: Document) -> None:
        doc.changed.connect(self._on_document_changed)
        self._items = {}
        self.rebuild()

    def _on_document_changed(self, change: DocumentChange) -> None:
        if change.structural:
            self.rebuild()
            return
        self._syncing = True
        try:
            for node_id in change.node_ids:
                node = self.session.document.find(node_id)
                # A switch group's change can grey or ungrey its children.
                nodes = [node, *node.children] if isinstance(node, Group) else [node]
                for n in nodes:
                    item = self._items.get(n.id) if n is not None else None
                    if item is not None and n is not None:
                        self._fill_item(item, n)
        finally:
            self._syncing = False

    def _sync_selection(self) -> None:
        self._syncing = True
        try:
            self.tree.clearSelection()
            for node_id in self.session.selection.ids:
                item = self._items.get(node_id)
                if item is not None:
                    item.setSelected(True)
                    parent = item.parent()
                    while parent is not None:
                        parent.setExpanded(True)
                        parent = parent.parent()
        finally:
            self._syncing = False

    def _mark_current_layer(self) -> None:
        current = self.session.selection.current_layer().id
        it = QTreeWidgetItemIterator(self.tree)
        while it.value() is not None:
            item = it.value()
            font = QFont(item.font(COL_NAME))
            font.setBold(item.data(COL_NAME, ID_ROLE) == current)
            item.setFont(COL_NAME, font)
            it += 1

    # --- view → model ---------------------------------------------------------------

    def _on_tree_selection(self) -> None:
        if self._syncing:
            return
        doc = self.session.document
        nodes = [doc.find(str(i.data(COL_NAME, ID_ROLE))) for i in self.tree.selectedItems()]
        layers = [n for n in nodes if isinstance(n, Layer)]
        objects = [n.id for n in nodes if n is not None and not isinstance(n, Layer)]
        if layers and not objects:
            self.session.selection.set_current_layer(layers[-1].id)
            self.session.selection.clear()
        else:
            self.session.selection.set(objects)

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if self._syncing:
            return
        node_id = str(item.data(COL_NAME, ID_ROLE))
        node = self.session.document.find(node_id)
        if node is None:
            return
        if column == COL_NAME:
            name = item.text(COL_NAME).strip()
            if name and name != _label(node):
                self.session.execute(SetProperties(node_id, {"name": name}, tr("Rename")))
            else:
                self._fill_item(item, node)
        elif column == COL_SHOW:
            visible = item.checkState(COL_SHOW) == Qt.CheckState.Checked
            if visible != node.visible:
                label = tr("Show") if visible else tr("Hide")
                self.session.execute(SetProperties(node_id, {"visible": visible}, label))
        elif column == COL_LOCK:
            locked = item.checkState(COL_LOCK) == Qt.CheckState.Checked
            if locked != node.locked:
                label = tr("Lock") if locked else tr("Unlock")
                self.session.execute(SetProperties(node_id, {"locked": locked}, label))

    def drop(
        self,
        moved: list[str],
        target: QTreeWidgetItem | None,
        indicator: QAbstractItemView.DropIndicatorPosition,
    ) -> None:
        """Turn a drop onto ``target`` into a reparent command."""
        doc = self.session.document
        position = QAbstractItemView.DropIndicatorPosition
        target_node = doc.find(str(target.data(COL_NAME, ID_ROLE))) if target else None
        if target_node is None or indicator == position.OnViewport:
            # Below everything: bottom of the document (layers) or of the current layer.
            parent: Container = (
                doc
                if all(isinstance(doc.find(i), Layer) for i in moved)
                else (self.session.selection.current_layer())
            )
            index = 0
        elif indicator == position.OnItem and isinstance(target_node, Container):
            parent, index = target_node, len(target_node.children)  # on top inside it
        else:
            assert target_node.parent is not None
            parent = target_node.parent
            index = parent.index_of(target_node)
            # The list shows the topmost first: "above" in the list = in front.
            if indicator != position.BelowItem:
                index += 1
        try:
            cmd = reparent_nodes(doc, moved, parent.id, index)
        except StructureError:
            self.rebuild()
            return
        if cmd.children:
            self.session.execute(cmd)
        self.rebuild()

    def add_layer(self) -> None:
        current = self.session.selection.current_layer()
        cmd, layer_id = add_layer(self.session.document, above_id=current.id)
        self.session.execute(cmd)
        self.session.selection.clear()
        self.session.selection.set_current_layer(layer_id)

    def delete_current_layer(self) -> None:
        current = self.session.selection.current_layer()
        try:
            cmd = delete_layer(self.session.document, current.id)
        except StructureError:
            return
        self.session.selection.clear()
        self.session.execute(cmd)
        layers = self.session.document.layers()
        self.session.selection.set_current_layer(layers[-1].id)
