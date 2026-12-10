"""Bones panel: the skeletons as trees of bones, with the pieces bound to each.

- Each skeleton is a top-level row (its check box shows or hides its bones);
  bones nest under their parents and list their bound pieces (in italics).
- Clicking a bone selects it (the canvas highlights it); clicking a piece
  selects that object. Double-click renames skeletons and bones.
- Drag a bone onto another bone of the same skeleton to make it its child,
  or onto the skeleton row to make it a root; it stays where it is.
- Buttons: new skeleton, bind / unbind the selected objects to the selected
  bone, delete the selected bone (with its children) or skeleton.

Like the layers panel, the tree is a view: every change is a command.
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QDropEvent, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.commands.base import Command
from chareditor.core.commands.skeleton_cmds import (
    add_skeleton,
    bind_nodes,
    remove_bones,
    remove_skeleton,
    reparent_bone,
    set_bone,
    unbind_nodes,
    update_skeleton,
)
from chareditor.core.document import Document, DocumentChange
from chareditor.core.i18n import tr
from chareditor.core.rig import find_bone, find_skeleton
from chareditor.core.session import Session
from chareditor.core.skeleton import SMOOTH, Bone, Skeleton, SkeletonError

KIND_ROLE = Qt.ItemDataRole.UserRole
ID_ROLE = Qt.ItemDataRole.UserRole + 1
COL_NAME, COL_SHOW = 0, 1
SKELETON, BONE, PIECE = "skeleton", "bone", "piece"


class BoneTree(QTreeWidget):
    """Tree whose drops become ``reparent_bone`` commands."""

    def __init__(self, panel: BonesPanel) -> None:
        super().__init__()
        self.panel = panel
        self.setColumnCount(2)
        self.setHeaderLabels([tr("Name"), tr("Show")])
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked)
        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(COL_NAME, header.ResizeMode.Stretch)
        header.setSectionResizeMode(COL_SHOW, header.ResizeMode.ResizeToContents)

    def dropEvent(self, event: QDropEvent) -> None:
        target = self.itemAt(event.position().toPoint())
        indicator = self.dropIndicatorPosition()
        moved = [i for i in self.selectedItems() if i.data(COL_NAME, KIND_ROLE) == BONE]
        event.ignore()  # the model is changed by a command, not by Qt
        if moved:
            self.panel.drop(str(moved[0].data(COL_NAME, ID_ROLE)), target, indicator)


class BonesPanel(QWidget):
    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self._syncing = False
        # While Qt is still inside itemChanged, rebuilding would delete the
        # item being edited (a crash): rebuilds wait for the event loop.
        self._editing = False
        self._shown: list[Skeleton] | None = None
        self._bound: set[str] = set()
        self._items: dict[tuple[str, str], QTreeWidgetItem] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.tree = BoneTree(self)
        layout.addWidget(self.tree)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        row1, row2 = QHBoxLayout(), QHBoxLayout()
        self.new_button = QPushButton(tr("New skeleton"))
        self.delete_button = QPushButton(tr("Delete"))
        self.bind_button = QPushButton(tr("Bind selection"))
        self.unbind_button = QPushButton(tr("Unbind"))
        row1.addWidget(self.new_button)
        row1.addWidget(self.delete_button)
        row2.addWidget(self.bind_button)
        row2.addWidget(self.unbind_button)
        layout.addLayout(row1)
        layout.addLayout(row2)

        self.new_button.clicked.connect(self.new_skeleton)
        self.delete_button.clicked.connect(self.delete_selected)
        self.bind_button.clicked.connect(self.bind_selection)
        self.unbind_button.clicked.connect(self.unbind_selection)
        self.tree.itemSelectionChanged.connect(self._on_tree_selection)
        self.tree.itemChanged.connect(self._on_item_changed)
        session.rig.changed.connect(lambda _: self._sync_selection())
        session.document_replaced.connect(self._on_document_replaced)
        session.document.changed.connect(self._on_document_changed)
        self.rebuild()

    # --- building ----------------------------------------------------------------

    @property
    def document(self) -> Document:
        return self.session.document

    def rebuild(self) -> None:
        collapsed = {k for k, item in self._items.items() if not item.isExpanded()}
        self._syncing = True
        try:
            self.tree.clear()
            self._items = {}
            self._bound = set()
            for skeleton in self.document.skeletons:
                item = self._new_item(self.tree.invisibleRootItem(), SKELETON, skeleton.id)
                item.setText(COL_NAME, skeleton.name)
                item.setCheckState(
                    COL_SHOW,
                    Qt.CheckState.Checked if skeleton.visible else Qt.CheckState.Unchecked,
                )
                for root in skeleton.children(None):
                    self._add_bone(item, skeleton, root)
            for key, item in self._items.items():
                item.setExpanded(key not in collapsed)
            self._shown = self.document.skeletons
        finally:
            self._syncing = False
        self._sync_selection()

    def _new_item(self, parent: QTreeWidgetItem, kind: str, item_id: str) -> QTreeWidgetItem:
        item = QTreeWidgetItem(parent)
        item.setData(COL_NAME, KIND_ROLE, kind)
        item.setData(COL_NAME, ID_ROLE, item_id)
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if kind == SKELETON:
            flags |= (
                Qt.ItemFlag.ItemIsEditable
                | Qt.ItemFlag.ItemIsDropEnabled
                | Qt.ItemFlag.ItemIsUserCheckable
            )
        elif kind == BONE:
            flags |= (
                Qt.ItemFlag.ItemIsEditable
                | Qt.ItemFlag.ItemIsDragEnabled
                | Qt.ItemFlag.ItemIsDropEnabled
            )
        item.setFlags(flags)
        self._items[(kind, item_id)] = item
        return item

    def _add_bone(self, parent: QTreeWidgetItem, skeleton: Skeleton, bone: Bone) -> None:
        item = self._new_item(parent, BONE, bone.id)
        item.setText(COL_NAME, bone.name or bone.id)
        item.setToolTip(COL_NAME, tr("bone · {0} · length {1:.1f}").format(bone.id, bone.length))
        for node_id in skeleton.bound_nodes(bone.id):
            node = self.document.find(node_id)
            piece = self._new_item(item, PIECE, node_id)
            binding = skeleton.binding_for(node_id)
            smooth = binding is not None and binding.kind == SMOOTH
            name = (node.name or node.id) if node else tr("{0} (missing)").format(node_id)
            piece.setText(COL_NAME, tr("{0} (smooth)").format(name) if smooth else name)
            font = QFont(piece.font(COL_NAME))
            font.setItalic(True)
            piece.setFont(COL_NAME, font)
            piece.setToolTip(COL_NAME, tr("Bent by several bones") if smooth else tr("Bound piece"))
            self._bound.add(node_id)
        for child in skeleton.children(bone.id):
            self._add_bone(item, skeleton, child)

    def item(self, kind: str, item_id: str) -> QTreeWidgetItem | None:
        return self._items.get((kind, item_id))

    # --- model → view --------------------------------------------------------------

    def _on_document_replaced(self, doc: Document) -> None:
        doc.changed.connect(self._on_document_changed)
        self._items = {}
        self.rebuild()

    def _on_document_changed(self, change: DocumentChange) -> None:
        # Skeleton edits replace the list; renamed or deleted pieces change labels.
        skeletons_changed = self.document.skeletons is not self._shown
        if skeletons_changed or change.structural or change.node_ids & self._bound:
            if self._editing:
                QTimer.singleShot(0, self.rebuild)
            else:
                self.rebuild()

    def _sync_selection(self) -> None:
        bone_id = self.session.rig.selected_bone_id
        self._syncing = True
        try:
            self.tree.clearSelection()
            item = self.item(BONE, bone_id) if bone_id else None
            if item is not None:
                item.setSelected(True)
                self.tree.scrollToItem(item)
        finally:
            self._syncing = False

    # --- view → model ---------------------------------------------------------------

    def _selected(self) -> tuple[str, str] | None:
        items = self.tree.selectedItems()
        if not items:
            return None
        return str(items[0].data(COL_NAME, KIND_ROLE)), str(items[0].data(COL_NAME, ID_ROLE))

    def _on_tree_selection(self) -> None:
        if self._syncing:
            return
        selected = self._selected()
        if selected is None:
            return
        kind, item_id = selected
        if kind == BONE:
            self.session.rig.select_bone(item_id)
        elif kind == PIECE and self.document.find(item_id) is not None:
            self.session.selection.set([item_id])

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if self._syncing:
            return
        self._editing = True
        try:
            self._apply_item_change(item, column)
        finally:
            self._editing = False

    def _apply_item_change(self, item: QTreeWidgetItem, column: int) -> None:
        kind = item.data(COL_NAME, KIND_ROLE)
        item_id = str(item.data(COL_NAME, ID_ROLE))
        name = item.text(COL_NAME).strip()
        if kind == SKELETON:
            skeleton = find_skeleton(self.document, item_id)
            if skeleton is None:
                return
            visible = item.checkState(COL_SHOW) == Qt.CheckState.Checked
            if column == COL_NAME and name and name != skeleton.name:
                rename = update_skeleton(
                    self.document, item_id, lambda s: replace(s, name=name), "Rename skeleton"
                )
                self._run(rename)
            elif column == COL_SHOW and visible != skeleton.visible:
                label = "Show skeleton" if visible else "Hide skeleton"
                toggle = update_skeleton(
                    self.document, item_id, lambda s: replace(s, visible=visible), label
                )
                self._run(toggle)
            else:  # empty name: show the stored one again
                QTimer.singleShot(0, self.rebuild)
        elif kind == BONE and column == COL_NAME:
            found = find_bone(self.document, item_id)
            if found is not None and name and name != found[1].name:
                self._run(set_bone(self.document, replace(found[1], name=name), "Rename bone"))
            else:
                QTimer.singleShot(0, self.rebuild)

    def drop(
        self,
        bone_id: str,
        target: QTreeWidgetItem | None,
        indicator: QAbstractItemView.DropIndicatorPosition,
    ) -> None:
        """Reparent ``bone_id`` onto the bone (or skeleton) dropped on."""
        position = QAbstractItemView.DropIndicatorPosition
        if target is not None and indicator != position.OnItem:
            target = target.parent()  # between rows: the parent of that row
        kind = target.data(COL_NAME, KIND_ROLE) if target is not None else None
        if kind not in (SKELETON, BONE):
            self.rebuild()
            return
        assert target is not None
        target_id = str(target.data(COL_NAME, ID_ROLE))
        parent_id = target_id if kind == BONE else None
        found = find_bone(self.document, bone_id)
        if found is None:
            self.rebuild()
            return
        skeleton = found[0]
        same = (
            target_id == skeleton.id if kind == SKELETON else skeleton.bone(target_id) is not None
        )
        if not same:
            self.message.setText(tr("Bones can only move inside their skeleton"))
            self.rebuild()
            return
        if found[1].parent != parent_id:
            try:
                self._run(reparent_bone(self.document, bone_id, parent_id))
            except SkeletonError as exc:  # onto one of its own children
                self.message.setText(str(exc))
        self.rebuild()

    def _run(self, cmd: Command) -> None:
        self.message.setText("")
        self.session.execute(cmd)

    # --- buttons ---------------------------------------------------------------------

    def new_skeleton(self) -> None:
        skeleton = Skeleton(name=f"Skeleton {len(self.document.skeletons) + 1}")
        self._run(add_skeleton(self.document, skeleton))
        self.message.setText(tr("Draw its first bone with the bone tool (J)"))

    def delete_selected(self) -> None:
        selected = self._selected()
        if selected is None:
            return
        kind, item_id = selected
        if kind == BONE:
            self.session.rig.select_bone(None)
            self._run(remove_bones(self.document, [item_id]))
        elif kind == SKELETON:
            self.session.rig.select_bone(None)
            self._run(remove_skeleton(self.document, item_id))
        elif kind == PIECE:
            self._run(unbind_nodes(self.document, [item_id]))

    def bind_selection(self) -> None:
        bone_id = self.session.rig.selected_bone_id
        if bone_id is None:
            self.message.setText(tr("Select a bone, then the objects to bind"))
            return
        try:
            cmd = bind_nodes(self.document, self.session.selection.ids, bone_id)
        except SkeletonError as exc:
            self.message.setText(str(exc))
            return
        self._run(cmd)

    def unbind_selection(self) -> None:
        ids = self.session.selection.ids
        if not ids:
            self.message.setText(tr("Select the objects to unbind"))
            return
        self._run(unbind_nodes(self.document, ids))
