"""Arrow keys on the real window: they reach the Selector, and nothing else moves."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from chareditor.api import EditorApi
from chareditor.core.elements import node_bbox
from chareditor.ui.main_window import MainWindow
from chareditor.ui.preferences import load_preferences, save_preferences


@pytest.fixture
def window(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    win.show()
    qtbot.waitExposed(win)
    EditorApi(win.session).create_rect(10, 10, 20, 20, name="box")
    win.session.selection.set([win.session.document.layers()[0].children[0].id])
    return win


def box(window):
    return node_bbox(window.session.document.layers()[0].children[0])


def key(window, code, mods=Qt.KeyboardModifier.NoModifier):
    QTest.keyClick(window.view.viewport(), code, mods)


def test_arrows_move_the_selection(window):
    key(window, Qt.Key.Key_Right)
    key(window, Qt.Key.Key_Down)
    assert (box(window).x, box(window).y) == (12, 12)


def test_shift_and_alt_reach_the_tool(window):
    key(window, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    assert box(window).x == 30
    key(window, Qt.Key.Key_Left, Qt.KeyboardModifier.AltModifier)
    assert box(window).x == pytest.approx(30 - window.view.pixel_size())


def test_one_ctrl_z_undoes_the_presses(window):
    for _ in range(4):
        key(window, Qt.Key.Key_Right)
    window.acts.undo.trigger()
    assert box(window).x == 10


def test_other_tools_do_not_move_it(window):
    window.set_tool("rect")
    key(window, Qt.Key.Key_Right)
    assert box(window).x == 10


def test_text_tool_arrows_still_move_the_caret(window):
    window.set_tool("text")
    key(window, Qt.Key.Key_Right)
    assert box(window).x == 10


def test_the_step_is_a_saved_preference(window):
    window.session.settings.arrow_step = 5.0
    key(window, Qt.Key.Key_Right)
    assert box(window).x == 15
    save_preferences(window.session.settings)
    window.session.settings.arrow_step = 1.0
    load_preferences(window.session.settings)
    assert window.session.settings.arrow_step == 5.0


def test_a_hide_key_shows_on_the_canvas_only_from_its_frame(window):
    api = EditorApi(window.session)
    api.create_animation("a", length=10)
    api.key_visibility("a", 5, ["box"], False)
    rig = window.session.rig
    rig.set_animation(window.session.document.animations[0].id)
    window.acts.pose_mode.setChecked(True)
    item = window.view.sync.item_for(window.session.document.layers()[0].children[0].id)
    rig.set_frame(2, window.session.document)
    assert item.isVisible()
    rig.set_frame(5, window.session.document)
    assert not item.isVisible()
