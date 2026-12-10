from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.commands.skeleton_cmds import add_skeleton
from chareditor.core.elements import Rect
from chareditor.core.rig import binding_of, find_bone
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.ui.main_window import MainWindow
from chareditor.ui.panels.bones_panel import BONE, COL_NAME, COL_SHOW, PIECE, SKELETON

ON_ITEM = QAbstractItemView.DropIndicatorPosition.OnItem


def make_window(qtbot) -> MainWindow:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    session = window.session
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="arm", name="Arm", width=10, height=10)))
    session.execute(add_skeleton(session.document, Skeleton(id="sk", name="Hero", bones=(
        Bone(id="upper", name="Upper", bind=BoneTransform(100, 100)),
        Bone(id="lower", name="Lower", parent="upper", bind=BoneTransform(50, 0)),
        Bone(id="hand", name="Hand", parent="lower", bind=BoneTransform(30, 0)),
    ))))  # fmt: skip
    return window


def test_tree_lists_skeletons_bones_and_pieces(qtbot):
    window = make_window(qtbot)
    panel = window.bones_panel
    hero = panel.item(SKELETON, "sk")
    assert hero.text(COL_NAME) == "Hero"
    assert panel.item(BONE, "hand").parent() is panel.item(BONE, "lower")
    # Bind through the menu: the piece appears under its bone.
    window.session.selection.set(["arm"])
    window.acts.bind_bone.trigger()  # no bone selected yet
    assert binding_of(window.session.document, "arm") is None
    panel.item(BONE, "lower").setSelected(True)
    assert window.session.rig.selected_bone_id == "lower"
    window.session.selection.set(["arm"])
    window.acts.bind_bone.trigger()
    piece = panel.item(PIECE, "arm")
    assert piece is not None and piece.text(COL_NAME) == "Arm"
    window.acts.unbind_bone.trigger()
    assert panel.item(PIECE, "arm") is None


def test_rename_hide_reparent_and_delete(qtbot):
    window = make_window(qtbot)
    panel = window.bones_panel
    doc = window.session.document
    # Edits in the tree rebuild it once control is back in the event loop.
    panel.item(BONE, "upper").setText(COL_NAME, "Shoulder")
    qtbot.wait(1)
    assert find_bone(doc, "upper")[1].name == "Shoulder"
    assert panel.item(BONE, "upper").text(COL_NAME) == "Shoulder"
    panel.item(SKELETON, "sk").setCheckState(COL_SHOW, Qt.CheckState.Unchecked)
    qtbot.wait(1)
    assert not doc.skeletons[0].visible
    panel.item(SKELETON, "sk").setText(COL_NAME, "Villain")
    qtbot.wait(1)
    assert doc.skeletons[0].name == "Villain"
    panel.item(BONE, "upper").setText(COL_NAME, "  ")  # empty: restored
    qtbot.wait(1)
    assert panel.item(BONE, "upper").text(COL_NAME) == "Shoulder"
    # Drop "hand" on the skeleton row: it becomes a root and stays in place.
    panel.drop("hand", panel.item(SKELETON, "sk"), ON_ITEM)
    assert find_bone(doc, "hand")[1].parent is None
    panel.drop("hand", panel.item(BONE, "upper"), ON_ITEM)
    assert find_bone(doc, "hand")[1].parent == "upper"
    # Onto its own child: refused with a message.
    panel.drop("upper", panel.item(BONE, "lower"), ON_ITEM)
    assert find_bone(doc, "upper")[1].parent is None and panel.message.text()
    panel.item(BONE, "lower").setSelected(True)
    panel.delete_selected()
    assert find_bone(doc, "lower") is None and find_bone(doc, "hand") is not None
    panel.new_skeleton()
    assert len(doc.skeletons) == 2
    panel.item(SKELETON, doc.skeletons[1].id).setSelected(True)
    panel.delete_selected()
    assert len(doc.skeletons) == 1
    window.acts.bones_panel.trigger()
    assert window.bones_dock.isVisible()
