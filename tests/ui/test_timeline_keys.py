"""Space and the arrow keys for the timeline, through real key presses, and who else has them."""

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit, QSpinBox

from chareditor.core.animation import Animation, Keyframe
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.commands.mesh_cmds import contour_mesh
from chareditor.core.commands.skeleton_cmds import add_skeleton
from chareditor.core.elements import Rect
from chareditor.core.skeleton import Bone, Skeleton
from chareditor.core.style import Color, Style
from chareditor.ui.main_window import MainWindow

CTRL = Qt.KeyboardModifier.ControlModifier


@pytest.fixture
def window(qtbot) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1200, 800)
    win.show()
    qtbot.waitExposed(win)
    win.activateWindow()
    win.view.setFocus()
    session = win.session
    layer = session.document.layers()[0]
    rect = Rect(id="r", x=100, y=100, width=100, height=100, style=Style(fill=Color(255, 0, 0)))
    session.execute(InsertNode(layer.id, 0, rect, "add"))
    animation = Animation(
        id="a",
        name="walk",
        length=20,
        keyframes=(Keyframe(5, "one"), Keyframe(10, "two")),
    )
    session.execute(add_animation(session.document, animation))
    session.execute(add_skeleton(session.document, Skeleton(id="s", bones=(Bone(id="b"),))))
    session.rig.set_animation("a")
    session.rig.set_pose_mode(True)
    win.set_tool("pose")
    win.view.setFocus()
    return win


def frame(window: MainWindow) -> int:
    return window.session.rig.frame


def press(window: MainWindow, key: Qt.Key, modifiers=Qt.KeyboardModifier.NoModifier) -> None:
    QTest.keyClick(window.view, key, modifiers)


@pytest.mark.parametrize(
    ("name", "shortcut"),
    [
        ("play", "Space"),
        ("prev_keyframe", "Left"),
        ("next_keyframe", "Right"),
        ("prev_frame", "Ctrl+Left"),
        ("next_frame", "Ctrl+Right"),
    ],
)
def test_the_menu_shows_the_shortcut(window, name, shortcut):
    assert getattr(window.acts, name).shortcut().toString() == shortcut


def test_the_old_keys_do_nothing_now(window):
    window.session.rig.set_frame(7, window.session.document)
    for key in (
        Qt.Key.Key_Comma,
        Qt.Key.Key_Period,
        Qt.Key.Key_BracketLeft,
        Qt.Key.Key_BracketRight,
    ):
        press(window, key)
    assert frame(window) == 7


def test_no_two_entries_share_a_shortcut(window):
    seen: dict[str, str] = {}
    for action in window.findChildren(type(window.acts.play)):
        for sequence in action.shortcuts():
            text = sequence.toString()
            assert seen.setdefault(text, action.text()) == action.text(), text


def test_arrows_go_to_keyframes_and_ctrl_arrows_to_frames(window):
    press(window, Qt.Key.Key_Right)
    assert frame(window) == 5
    press(window, Qt.Key.Key_Right)
    assert frame(window) == 10
    press(window, Qt.Key.Key_Left)
    assert frame(window) == 5
    press(window, Qt.Key.Key_Right, CTRL)
    assert frame(window) == 6
    press(window, Qt.Key.Key_Left, CTRL)
    assert frame(window) == 5


def test_a_tap_of_space_plays_and_pauses(window):
    rig = window.session.rig
    press(window, Qt.Key.Key_Space)
    assert rig.playing
    press(window, Qt.Key.Key_Space)
    assert not rig.playing


def test_space_works_with_any_tool(window):
    rig = window.session.rig
    for tool in ("select", "rect", "node", "mesh", "zoom"):
        window.set_tool(tool)
        window.view.setFocus()
        press(window, Qt.Key.Key_Space)
        assert rig.playing, tool
        press(window, Qt.Key.Key_Space)
        assert not rig.playing, tool


def test_holding_space_and_dragging_pans_and_does_not_play(window):
    rig = window.session.rig
    view = window.view
    viewport = view.viewport()
    before = view.mapToScene(QPoint(0, 0))
    QTest.keyPress(view, Qt.Key.Key_Space)
    start = QPoint(300, 300)
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(viewport, start + QPoint(60, 40))
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=start + QPoint(60, 40))
    QTest.keyRelease(view, Qt.Key.Key_Space)
    assert view.mapToScene(QPoint(0, 0)) != before
    assert not rig.playing
    press(window, Qt.Key.Key_Space)  # the next tap is a tap
    assert rig.playing


def test_space_without_an_animation_is_harmless_and_stays_in_edit_mode(window):
    rig = window.session.rig
    rig.set_animation(None)
    rig.set_pose_mode(False)
    window.set_tool("select")
    window.view.setFocus()
    press(window, Qt.Key.Key_Space)
    press(window, Qt.Key.Key_Right)
    press(window, Qt.Key.Key_Right, CTRL)
    assert not rig.playing
    assert not rig.pose_mode


# --- who else has these keys ------------------------------------------------------------


def edit_mode_select(window: MainWindow) -> None:
    rig = window.session.rig
    rig.set_pose_mode(False)
    window.set_tool("select")
    window.view.setFocus()


def test_the_selector_keeps_the_arrows_for_what_is_selected(window):
    edit_mode_select(window)
    session = window.session
    session.selection.set(["r"])
    x = session.document.get("r").x
    press(window, Qt.Key.Key_Right)
    assert session.document.get("r").x > x
    assert frame(window) == 0


def test_the_selector_up_and_down_still_move(window):
    edit_mode_select(window)
    session = window.session
    session.selection.set(["r"])
    y = session.document.get("r").y
    press(window, Qt.Key.Key_Down)
    assert session.document.get("r").y > y


def test_with_nothing_selected_the_arrows_reach_the_timeline(window):
    edit_mode_select(window)
    window.session.selection.clear()
    press(window, Qt.Key.Key_Right)
    assert frame(window) == 5


def test_a_locked_selection_does_not_take_the_arrows(window):
    edit_mode_select(window)
    session = window.session
    session.document.get("r").locked = True
    session.selection.set(["r"])
    press(window, Qt.Key.Key_Right)
    assert frame(window) == 5


def test_ctrl_arrows_reach_the_frames_past_the_selector(window):
    edit_mode_select(window)
    session = window.session
    session.selection.set(["r"])
    x = session.document.get("r").x
    press(window, Qt.Key.Key_Right, CTRL)
    assert frame(window) == 1
    assert session.document.get("r").x == x


def test_mesh_tools_keep_the_arrows_for_selected_points(window):
    session = window.session
    session.selection.set(["r"])
    session.execute(contour_mesh(session.document, "r", 4))
    for name in ("contour",):
        window.set_tool(name)
        session.selection.set(["r"])
        window.view.setFocus()
        tool = window.view.tool
        tool.selected = {0}
        press(window, Qt.Key.Key_Right)
        assert frame(window) == 0  # it nudged the point instead
        assert session.document.animations[0].mesh_tracks["r"][0].offsets[0].x > 0
        press(window, Qt.Key.Key_Right, CTRL)
        assert frame(window) == 1
        tool.selected = set()
        press(window, Qt.Key.Key_Right)
        assert frame(window) == 5


def test_typing_a_text_keeps_space_and_the_arrows(window):
    rig = window.session.rig
    rig.set_pose_mode(False)
    window.set_tool("text")
    window.view.setFocus()
    tool = window.view.tool
    point = window.view.mapFromScene(QPointF(300, 300))
    QTest.mouseClick(window.view.viewport(), Qt.MouseButton.LeftButton, pos=point)
    QTest.keyClicks(window.view, "ab")
    press(window, Qt.Key.Key_Space)
    QTest.keyClicks(window.view, "c")
    assert tool.current().text == "ab c"
    assert not rig.playing
    caret = tool.caret
    press(window, Qt.Key.Key_Left)
    assert tool.caret == caret - 1
    press(window, Qt.Key.Key_Left, CTRL)
    assert frame(window) == 0
    press(window, Qt.Key.Key_Escape)


@pytest.mark.parametrize("kind", [QLineEdit, QSpinBox])
def test_a_field_keeps_its_keys(window, qtbot, kind):
    field = kind(window)
    field.show()
    if kind is QSpinBox:
        field.setRange(0, 999)
        field.setValue(123)
    else:
        field.setText("abc")
    field.setFocus()
    for key, mods in (
        (Qt.Key.Key_Left, Qt.KeyboardModifier.NoModifier),
        (Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier),
        (Qt.Key.Key_Left, CTRL),
        (Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier),
    ):
        QTest.keyClick(field, key, mods)
    assert frame(window) == 0
    assert not window.session.rig.playing


def test_after_typing_a_frame_the_arrows_are_the_timelines_again(window):
    box = window.timeline_panel.frame
    box.setFocus()
    box.selectAll()
    QTest.keyClicks(box, "3")
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert frame(window) == 3
    assert not box.hasFocus()
    QTest.keyClick(window, Qt.Key.Key_Right)
    assert frame(window) == 5


def test_the_keys_work_with_the_focus_outside_the_canvas(window):
    window.timeline_panel.play_button.setFocus()
    QTest.keyClick(window.timeline_panel.play_button, Qt.Key.Key_Right)
    assert frame(window) == 5
    QTest.keyClick(window.timeline_panel.play_button, Qt.Key.Key_Space)
    assert window.session.rig.playing


def test_nothing_changes_the_frame_during_a_drag(window):
    session = window.session
    session.rig.set_pose_mode(False)
    window.set_tool("rect")
    viewport = window.view.viewport()
    window.view.setFocus()
    start = QPoint(300, 300)
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(viewport, start + QPoint(30, 30))
    press(window, Qt.Key.Key_Right)
    press(window, Qt.Key.Key_Right, CTRL)
    press(window, Qt.Key.Key_Space)
    assert frame(window) == 0
    assert not session.rig.playing
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=start + QPoint(30, 30))


@pytest.mark.parametrize(("tool_name", "start"), [("pose", "start_modal"), ("bone", "start_grab")])
def test_nothing_changes_the_frame_during_g_r_s(window, tool_name, start):
    rig = window.session.rig
    if tool_name == "bone":
        rig.set_pose_mode(False)
    window.set_tool(tool_name)
    window.view.setFocus()
    tool = window.view.tool
    rig.select_bone("b")
    if tool_name == "pose":
        getattr(tool, start)("b", "rotate")
    else:
        getattr(tool, start)("b")
    press(window, Qt.Key.Key_Right)
    press(window, Qt.Key.Key_Left, CTRL)
    press(window, Qt.Key.Key_Space)
    assert frame(window) == 0
    assert not rig.playing
    assert tool._modal
    press(window, Qt.Key.Key_Escape)
    assert not tool._modal


def test_the_documentation_has_the_new_keys():
    from chareditor.ui.documentation_window import page_slugs, page_text

    text = "\n".join(page_text(slug) for slug in page_slugs())
    for old in ("`,`", "`.`", "`[`", "`]`"):
        assert old not in text, old
    shortcuts = page_text("shortcuts")
    for new in ("`Ctrl+Left`", "`Ctrl+Right`", "`Left`", "`Right`", "`Space`"):
        assert new in shortcuts, new
