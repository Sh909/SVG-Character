from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.document import Group
from chareditor.core.elements import Rect
from chareditor.ui.main_window import MainWindow

Pos = QAbstractItemView.DropIndicatorPosition


def make(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    session = window.session
    layer = session.document.layers()[0]
    for k, name in enumerate("ABC"):
        rect = Rect(id=name, name=name, x=k * 20, width=10, height=10)
        session.execute(InsertNode(layer.id, k, rect))
    return window, session, layer, window.layers


def child_names(item):
    return [item.child(i).text(0) for i in range(item.childCount())]


def test_tree_shows_topmost_first(qtbot):
    _window, _session, layer, panel = make(qtbot)
    assert child_names(panel.item(layer.id)) == ["C", "B", "A"]


def test_selection_sync_both_ways(qtbot):
    _window, session, layer, panel = make(qtbot)
    session.selection.set(["B"])
    assert [i.text(0) for i in panel.tree.selectedItems()] == ["B"]
    panel.tree.clearSelection()
    panel.item("A").setSelected(True)
    assert session.selection.ids == ["A"]
    panel.tree.clearSelection()
    panel.item(layer.id).setSelected(True)
    assert session.selection.ids == []
    assert session.selection.current_layer() is layer


def test_rename_show_lock(qtbot):
    window, session, _layer, panel = make(qtbot)
    panel.item("A").setText(0, "Head")
    assert session.document.get("A").name == "Head"
    panel.item("B").setCheckState(1, Qt.CheckState.Unchecked)
    assert not session.document.get("B").visible
    panel.item("C").setCheckState(2, Qt.CheckState.Checked)
    assert session.document.get("C").locked
    window.acts.undo.trigger()
    assert not session.document.get("C").locked
    assert panel.item("C").checkState(2) == Qt.CheckState.Unchecked


def test_drop_reorders_and_reparents(qtbot):
    _window, session, layer, panel = make(qtbot)
    panel.drop(["A"], panel.item("C"), Pos.AboveItem)  # in front of C
    assert [c.id for c in layer.children] == ["B", "C", "A"]
    panel.drop(["A"], panel.item("B"), Pos.BelowItem)  # behind B
    assert [c.id for c in layer.children] == ["A", "B", "C"]
    session.execute(InsertNode(layer.id, 3, Group(id="g", name="G")))
    panel.drop(["A", "B"], panel.item("g"), Pos.OnItem)
    assert [c.id for c in session.document.get("g").children] == ["A", "B"]
    assert child_names(panel.item("g")) == ["B", "A"]
    panel.drop([layer.id], panel.item("A"), Pos.OnItem)  # invalid: ignored
    assert layer.parent is session.document


def test_add_and_delete_layer(qtbot):
    _window, session, layer, panel = make(qtbot)
    panel.add_layer()
    layers = session.document.layers()
    assert len(layers) == 2
    assert session.selection.current_layer() is layers[1]
    assert panel.item(layers[1].id).font(0).bold()
    panel.delete_current_layer()
    assert session.document.layers() == [layer]
    panel.delete_current_layer()  # the last layer stays
    assert session.document.layers() == [layer]


def test_group_ungroup_actions(qtbot):
    window, session, layer, panel = make(qtbot)
    session.selection.set(["A", "B"])
    window.acts.group.trigger()
    (group_id,) = session.selection.ids
    assert [c.id for c in session.document.get(group_id).children] == ["A", "B"]
    assert panel.item(group_id) is not None
    window.acts.ungroup.trigger()
    assert sorted(session.selection.ids) == ["A", "B"]
    assert [c.id for c in layer.children] == ["A", "B", "C"]
