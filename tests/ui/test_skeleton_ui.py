from PySide6.QtGui import QKeySequence

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.commands.skeleton_cmds import add_skeleton, bind_nodes, set_pose_bone
from chareditor.core.elements import Rect
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.ui.main_window import MainWindow


def make_window(qtbot) -> MainWindow:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    return window


def rig(window):
    session = window.session
    doc = session.document
    layer = doc.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="arm", x=100, y=95, width=50, height=10)))
    session.execute(add_skeleton(doc, Skeleton(id="sk", bones=(
        Bone(id="upper", length=50, bind=BoneTransform(100, 100)),
    ))))  # fmt: skip
    session.execute(bind_nodes(doc, ["arm"], "upper"))
    session.execute(set_pose_bone(doc, "upper", BoneTransform(100, 100, 90)))


def test_pose_mode_moves_canvas_items_and_reset_pose(qtbot):
    window = make_window(qtbot)
    rig(window)
    item = window.view.sync.item_for("arm")
    assert item.sceneTransform().isIdentity()
    assert window.acts.pose_mode.shortcut() == QKeySequence("Ctrl+Tab")
    window.acts.pose_mode.trigger()
    assert window.session.rig.pose_mode
    assert not item.sceneTransform().isIdentity()
    window.acts.reset_pose.trigger()
    assert item.sceneTransform().isIdentity()
    window.session.history.undo()
    assert not item.sceneTransform().isIdentity()
    window.acts.show_bones.trigger()
    assert not window.session.rig.show_bones
    window.view.viewport().repaint()  # bones hidden, nothing to draw
    window.acts.show_bones.trigger()
    window.view.viewport().repaint()  # bone overlays drawn
    window.session.new_document()
    assert not window.acts.pose_mode.isChecked()


def test_tools_switch_modes(qtbot):
    window = make_window(qtbot)
    rig_state = window.session.rig
    window.acts.pose_mode.trigger()
    assert window.view.tool is window.tools["pose"] and rig_state.pose_mode
    window.set_tool("zoom")  # zoom and measure keep pose mode
    assert rig_state.pose_mode
    window.set_tool("rect")  # drawing tools edit the art at rest
    assert not rig_state.pose_mode and not window.acts.pose_mode.isChecked()
    window.set_tool("pose")
    assert window.acts.pose_mode.isChecked()
    window.acts.pose_mode.trigger()
    assert window.view.tool is window.tools["select"] and not rig_state.pose_mode
    window.set_tool("bone")
    assert not rig_state.pose_mode


def test_show_bones_has_a_shortcut_and_a_timeline_check_box_in_step_with_the_menu(qtbot):
    window = make_window(qtbot)
    rig(window)
    menu, box = window.acts.show_bones, window.timeline_panel.show_bones
    assert menu.shortcut() == QKeySequence("Ctrl+Shift+H")
    assert box.isChecked() and menu.isChecked()
    box.setChecked(False)  # hide the bones from the timeline
    assert not window.session.rig.show_bones
    assert not menu.isChecked()
    menu.trigger()  # and show them again from the menu
    assert window.session.rig.show_bones
    assert box.isChecked()
