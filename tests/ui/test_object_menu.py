"""The right-click menu of objects, used through the real canvas."""

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QAction, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.commands.mesh_cmds import create_mesh
from chareditor.core.document import Group
from chareditor.core.elements import Rect
from chareditor.core.style import Color, GradientStop, LinearGradient, Style
from chareditor.ui.main_window import MainWindow

GRADIENT = LinearGradient(
    stops=(GradientStop(0.0, Color(255, 0, 0)), GradientStop(1.0, Color(0, 0, 255))),
    x1=0,
    y1=0,
    x2=400,
    y2=0,
)


@pytest.fixture
def window(qtbot) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1200, 800)
    win.show()
    layer = win.session.document.layers()[0]
    for node_id, x in (("a", 50.0), ("b", 200.0)):
        rect = Rect(id=node_id, x=x, y=50, width=100, height=100, style=Style(fill=GRADIENT))
        win.session.execute(InsertNode(layer.id, len(layer.children), rect, "add"))
    win.set_tool("select")
    return win


def right_click(window: MainWindow, x: float, y: float) -> None:
    point = window.view.mapFromScene(QPointF(x, y))
    QTest.mouseClick(window.view.viewport(), Qt.MouseButton.RightButton, pos=point)


def entries(window: MainWindow) -> dict[str, QAction]:
    return {a.text().replace("&", ""): a for a in window.tool_menu.actions() if a.text()}


def close_menu(window: MainWindow) -> None:
    window.tool_menu.close()


def test_right_click_on_an_object_selects_it_and_offers_group_and_ungroup(window):
    right_click(window, 100, 100)
    assert window.session.selection.ids == ["a"]
    menu = entries(window)
    assert {"Group", "Ungroup", "Copy", "Delete", "Duplicate"} <= set(menu)
    assert menu["Group"].isEnabled()
    assert not menu["Ungroup"].isEnabled()  # no group selected
    close_menu(window)


def test_right_click_on_a_selected_object_keeps_the_others_selected(window):
    window.session.selection.set(["a", "b"])
    right_click(window, 100, 100)
    assert set(window.session.selection.ids) == {"a", "b"}
    close_menu(window)


def test_right_click_on_another_object_changes_the_selection(window):
    window.session.selection.set(["a"])
    right_click(window, 250, 100)
    assert window.session.selection.ids == ["b"]
    close_menu(window)


def test_group_from_the_menu_then_ungroup_from_the_menu(window):
    doc = window.session.document
    window.session.selection.set(["a", "b"])
    right_click(window, 100, 100)
    entries(window)["Group"].trigger()
    group = window.session.selection.nodes()[0]
    assert isinstance(group, Group)
    assert {c.id for c in group.children} == {"a", "b"}

    right_click(window, 250, 100)
    assert window.session.selection.ids == [group.id]  # the group, not the object in it
    menu = entries(window)
    assert menu["Ungroup"].isEnabled()
    menu["Ungroup"].trigger()
    assert doc.find(group.id) is None
    assert set(window.session.selection.ids) == {"a", "b"}


def test_right_click_on_empty_canvas_with_nothing_selected_offers_paste_not_group(window):
    right_click(window, 700, 500)
    menu = entries(window)
    assert "Paste" in menu and "Select All" in menu
    assert "Group" not in menu
    close_menu(window)


def test_right_click_on_empty_canvas_keeps_the_selection_and_its_menu(window):
    window.session.selection.set(["a", "b"])
    right_click(window, 700, 500)
    assert set(window.session.selection.ids) == {"a", "b"}
    assert entries(window)["Group"].isEnabled()
    close_menu(window)


def test_bind_entries_only_appear_with_a_skeleton(window):
    right_click(window, 100, 100)
    assert "Bind to Bone" not in entries(window)
    close_menu(window)


def test_it_works_from_the_mesh_tool_and_the_points_of_another_object_do_not_stay(window):
    window.set_tool("mesh")
    tool = window.view.tool
    window.session.selection.set(["a"])
    window.session.execute(create_mesh(window.session.document, "a", 2, 2))
    tool.selected = {8}
    right_click(window, 250, 100)
    assert window.session.selection.ids == ["b"]
    assert tool.selected == set()
    assert "Group" in entries(window)
    close_menu(window)


def test_no_menu_while_typing_in_a_text(window):
    window.set_tool("text")
    tool = window.view.tool
    tool._text_id = "a"  # what editing a text looks like to the tool
    window.tool_menu = None
    right_click(window, 100, 100)
    assert window.tool_menu is None


def test_a_right_click_during_a_left_drag_does_nothing(window):
    window.tool_menu = None
    viewport = window.view.viewport()
    start = window.view.mapFromScene(QPointF(100, 100))
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=start)
    both = QMouseEvent(
        QEvent.Type.MouseButtonPress,
        QPointF(start + QPoint(5, 5)),
        QPointF(viewport.mapToGlobal(start + QPoint(5, 5))),
        Qt.MouseButton.RightButton,
        Qt.MouseButton.LeftButton | Qt.MouseButton.RightButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(viewport, both)
    assert window.tool_menu is None
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=start)


def test_a_lost_release_does_not_take_the_menu_away(window):
    viewport = window.view.viewport()
    start = window.view.mapFromScene(QPointF(100, 100))
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=start)
    window.tool_menu = None
    only_right = QMouseEvent(
        QEvent.Type.MouseButtonPress,
        QPointF(start),
        QPointF(viewport.mapToGlobal(start)),
        Qt.MouseButton.RightButton,
        Qt.MouseButton.RightButton,  # the left button is no longer down
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(viewport, only_right)
    assert window.tool_menu is not None
    assert window.view._tool_button is None
    close_menu(window)


def test_undoing_while_drawing_a_shape_ends_the_drag(window):
    window.set_tool("rect")
    viewport = window.view.viewport()
    start = window.view.mapFromScene(QPointF(400, 300))
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(viewport, start + QPoint(40, 40))
    assert window.session.history.undo_label() == "Create rectangle"
    window.session.history.undo()
    QTest.mouseMove(viewport, start + QPoint(60, 60))  # would raise on the node undone
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=start + QPoint(60, 60))
    assert window.session.document.layers()[0].children[-1].id == "b"


def test_grouped_objects_with_gradients_bend_as_one_with_the_mesh_tool(window):
    """The whole request together: group from the menu, then click and drag with the mesh tool."""
    session = window.session
    session.selection.set(["a", "b"])
    right_click(window, 100, 100)
    entries(window)["Group"].trigger()
    group = session.selection.nodes()[0]

    window.set_tool("mesh")
    viewport = window.view.viewport()
    QTest.mouseClick(
        viewport, Qt.MouseButton.LeftButton, pos=window.view.mapFromScene(QPointF(100, 100))
    )
    assert group.mesh is not None  # the mesh went on the group, not on the object clicked
    before = window.view.tool.page_points(group)
    corner = before[0]
    press = window.view.mapFromScene(QPointF(corner.x, corner.y))
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=press)
    QTest.mouseMove(viewport, press + QPoint(20, 10))
    QTest.mouseMove(viewport, press + QPoint(40, 20))
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=press + QPoint(40, 20))
    assert not group.mesh.is_rest()
    # Both objects change shape, though the moved point is over only one of them.
    a, b = session.document.get("a"), session.document.get("b")
    assert a.shown_outline() != a.outline()
    assert b.shown_outline() != b.outline()
