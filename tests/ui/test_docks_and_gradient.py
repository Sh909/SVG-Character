"""Closing and resizing panels, and editing gradient stops on the canvas."""

import pytest
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QColorDialog, QTabBar, QToolButton

from chareditor.api import EditorApi
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.style import Color, LinearGradient, RadialGradient
from chareditor.tools.base import KeyEvent, MouseButton, PointerEvent
from chareditor.ui.dock_chrome import CLOSE_GLYPH, DockTitleBar
from chareditor.ui.main_window import WINDOW_STATE_KEY, MainWindow
from chareditor.ui.theme import build_style_sheet, colors


@pytest.fixture
def window(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1280, 800)
    win.show()
    qtbot.waitExposed(win)
    qtbot.wait(20)
    return win


def tab_bar_with(window, title):
    for bar in window.findChildren(QTabBar):
        if bar.isVisible() and title in [bar.tabText(i) for i in range(bar.count())]:
            return bar
    return None


def close_tab(qtbot, window, title):
    bar = tab_bar_with(window, title)
    index = [bar.tabText(i) for i in range(bar.count())].index(title)
    button = bar.tabButton(index, QTabBar.ButtonPosition.RightSide)
    assert isinstance(button, QToolButton) and button.text() == CLOSE_GLYPH
    button.click()
    qtbot.wait(20)


# --- closing panels ---------------------------------------------------------------------


def test_every_tab_has_a_close_button_that_closes_its_own_panel(qtbot, window):
    assert window.objects_dock.isVisible() or tab_bar_with(window, "Layers and Objects")
    close_tab(qtbot, window, "Layers and Objects")
    assert window.objects_dock.isHidden()
    assert not window.fill_stroke_dock.isHidden()
    assert not window.bones_dock.isHidden()


def test_a_panel_left_alone_gets_a_title_bar_that_closes_it(qtbot, window):
    close_tab(qtbot, window, "Layers and Objects")
    close_tab(qtbot, window, "Bones")
    bar = window.fill_stroke_dock.titleBarWidget()
    assert isinstance(bar, DockTitleBar)
    bar.close_button.click()
    assert window.fill_stroke_dock.isHidden()


def test_with_every_panel_closed_the_canvas_takes_the_room(qtbot, window):
    before = window.view.width()
    close_tab(qtbot, window, "Layers and Objects")
    close_tab(qtbot, window, "Bones")
    window.fill_stroke_dock.titleBarWidget().close_button.click()
    qtbot.wait(30)
    assert window.view.width() > before + 200


def test_the_menu_opens_a_closed_panel_again(qtbot, window):
    close_tab(qtbot, window, "Bones")
    window.acts.bones_panel.trigger()
    qtbot.wait(20)
    assert window.bones_dock.isVisible()


def test_a_panel_that_joins_a_lone_one_takes_a_tab_with_a_close_button(qtbot, window):
    close_tab(qtbot, window, "Layers and Objects")
    close_tab(qtbot, window, "Bones")
    assert isinstance(window.fill_stroke_dock.titleBarWidget(), DockTitleBar)
    window.show_align()
    qtbot.wait(30)
    assert not isinstance(window.fill_stroke_dock.titleBarWidget(), DockTitleBar)
    close_tab(qtbot, window, "Align and Distribute")
    assert window.align_dock.isHidden()


def test_tabs_stay_right_after_closing_one_in_the_middle(qtbot, window):
    window.show_align()
    window.show_transform()
    qtbot.wait(30)
    close_tab(qtbot, window, "Align and Distribute")
    assert window.align_dock.isHidden()
    close_tab(qtbot, window, "Transform")
    assert window.transform_dock.isHidden()
    assert not window.fill_stroke_dock.isHidden()


def test_the_timeline_can_be_closed_and_floated(qtbot, window):
    bar = window.timeline_dock.titleBarWidget()
    assert isinstance(bar, DockTitleBar)
    bar.float_button.click()
    assert window.timeline_dock.isFloating()
    bar.float_button.click()
    bar.close_button.click()
    assert window.timeline_dock.isHidden()
    window.acts.timeline.trigger()
    assert window.timeline_dock.isVisible()


def test_closed_panels_and_sizes_are_remembered(qtbot, window):
    close_tab(qtbot, window, "Bones")
    window.session.history.mark_clean()
    window.close()
    assert QSettings().contains(WINDOW_STATE_KEY)
    other = MainWindow()
    qtbot.addWidget(other)
    other.show()
    qtbot.waitExposed(other)
    assert other.bones_dock.isHidden()


# --- timeline height --------------------------------------------------------------------


def drag_separator(window, dy):
    """Drag the separator above the timeline with the mouse, in the window."""
    dock = window.timeline_dock
    x = dock.geometry().center().x()
    start = QPoint(x, dock.geometry().top() - 2)
    QTest.mouseMove(window, start)
    QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    for step in range(1, 5):
        QTest.mouseMove(window, start + QPoint(0, dy * step // 4))
        QTest.qWait(5)
    QTest.mouseRelease(
        window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start + QPoint(0, dy)
    )
    QTest.qWait(30)


def test_the_timeline_starts_with_room_for_rows(window):
    assert window.timeline_panel.scroll.height() >= 90


def test_the_timeline_grows_by_dragging_its_separator(window):
    before = window.timeline_dock.height()
    drag_separator(window, -100)
    assert window.timeline_dock.height() >= before + 80


def test_the_timeline_shrinks_by_dragging_its_separator(window):
    before = window.timeline_dock.height()
    drag_separator(window, 60)
    assert window.timeline_dock.height() <= before - 40


def test_the_separator_is_wide_enough_to_grab():
    sheet = build_style_sheet(colors())
    line = next(x for x in sheet.splitlines() if x.startswith("QMainWindow::separator {"))
    assert "width: 5px" in line
    assert "height: 5px" in line


# --- the snap button --------------------------------------------------------------------


def test_the_snap_button_leaves_room_for_its_arrow():
    assert 'QToolButton[popupMode="1"] { padding-right: 20px; }' in build_style_sheet(colors())


def test_panels_with_their_own_tabs_get_no_close_buttons(qtbot, window):
    window.show_transform()
    qtbot.wait(30)
    inner = window.transform_panel.findChildren(QTabBar)
    assert inner
    for bar in inner:
        for index in range(bar.count()):
            assert bar.tabButton(index, QTabBar.ButtonPosition.RightSide) is None


def test_opening_an_open_panel_does_not_narrow_it(qtbot, window):
    before = window.fill_stroke_dock.width()
    window.show_fill_stroke()
    qtbot.wait(30)
    assert window.fill_stroke_dock.width() == before


def test_the_fill_panel_needs_no_sideways_scrolling(qtbot, window):
    editor = EditorApi(window.session)
    editor.create_rect(10, 10, 50, 50)
    window.session.selection.set([window.session.document.layers()[0].children[0].id])
    window.properties.fill_kind.setCurrentText("Linear")
    window.show_fill_stroke()
    qtbot.wait(30)
    scroll = window.fill_stroke_dock.widget()
    assert not scroll.horizontalScrollBar().isVisible()


# --- gradient: the dock -----------------------------------------------------------------


@pytest.fixture
def api(window):
    editor = EditorApi(window.session)
    editor.create_rect(100, 100, 200, 100, name="box", style={"fill": "#e04040"})
    return editor


def rect(window) -> Rect:
    return window.session.document.layers()[0].children[0]


def test_choosing_a_gradient_with_nothing_selected_explains_why_not(window, api):
    window.properties.fill_kind.setCurrentText("Linear")
    assert "Select" in window.statusBar().currentMessage()
    assert window.properties.fill_kind.currentText() == "Flat"


def test_choosing_a_gradient_shows_its_line_on_the_canvas(window, api):
    window.session.selection.set([rect(window).id])
    window.properties.fill_kind.setCurrentText("Linear")
    assert isinstance(rect(window).style.fill, LinearGradient)
    assert window.view.tool.name == "gradient"
    assert len(window.view.tool.handles()) == 2


def test_choosing_a_gradient_in_pose_mode_keeps_the_mode(window, api):
    window.session.selection.set([rect(window).id])
    window.acts.pose_mode.setChecked(True)
    window.session.selection.set([rect(window).id])
    window.properties.fill_kind.setCurrentText("Linear")
    assert window.session.rig.pose_mode
    assert window.view.tool.name == "pose"


def test_changing_the_kind_keeps_the_stops(window, api):
    window.session.selection.set([rect(window).id])
    panel = window.properties
    panel.fill_kind.setCurrentText("Linear")
    panel.stops._add()
    assert len(rect(window).style.fill.stops) == 3
    panel.fill_kind.setCurrentText("Radial")
    assert isinstance(rect(window).style.fill, RadialGradient)
    assert len(rect(window).style.fill.stops) == 3
    panel.fill_kind.setCurrentText("Linear")
    assert len(rect(window).style.fill.stops) == 3


# --- gradient: stops on the canvas ------------------------------------------------------


@pytest.fixture
def tool(window, api):
    window.session.selection.set([rect(window).id])
    window.properties.fill_kind.setCurrentText("Linear")
    return window.view.tool


def press(tool, x, y, double=False):
    event = PointerEvent(Point(x, y), MouseButton.LEFT, double_click=double)
    tool.press(event)
    tool.release(event)


def test_double_clicking_the_line_adds_a_stop_and_selects_it(window, tool):
    press(tool, 200, 150, double=True)
    fill = rect(window).style.fill
    assert sorted(round(s.offset, 2) for s in fill.stops) == [0, 0.5, 1]
    assert window.session.selected_stop == (rect(window).id, 2)
    window.session.history.undo()
    assert len(rect(window).style.fill.stops) == 2


@pytest.mark.parametrize(("x", "index"), [(100, 0), (300, 1)])
def test_the_stops_at_the_ends_can_be_selected(window, tool, x, index):
    press(tool, x, 150)
    assert window.session.selected_stop == (rect(window).id, index)


def test_the_palette_colours_the_selected_stop(window, tool):
    press(tool, 100, 150)
    before = rect(window).style.fill.stops[1]
    from chareditor.core.selection_style import set_selection_style

    set_selection_style(window.session, fill=Color(0, 0, 255))
    fill = rect(window).style.fill
    assert isinstance(fill, LinearGradient)
    assert fill.stops[0].color == Color(0, 0, 255)
    assert fill.stops[1] == before


def test_the_palette_colours_the_object_with_no_stop_selected(window, tool):
    from chareditor.core.selection_style import set_selection_style

    set_selection_style(window.session, fill=Color(0, 0, 255))
    assert rect(window).style.fill == Color(0, 0, 255)


def test_other_style_changes_do_not_go_to_the_stop(window, tool):
    press(tool, 100, 150)
    from chareditor.core.selection_style import set_selection_style

    set_selection_style(window.session, stroke_width=4.0)
    assert rect(window).style.stroke_width == 4.0
    assert isinstance(rect(window).style.fill, LinearGradient)


def test_double_clicking_a_stop_asks_for_its_colour(window, tool, monkeypatch):
    monkeypatch.setattr(QColorDialog, "getColor", lambda *a, **k: QColor(0, 200, 0))
    press(tool, 100, 150, double=True)
    assert rect(window).style.fill.stops[0].color == Color(0, 200, 0)
    window.session.history.undo()
    assert rect(window).style.fill.stops[0].color != Color(0, 200, 0)


def test_cancelling_the_colour_changes_nothing(window, tool, monkeypatch):
    monkeypatch.setattr(QColorDialog, "getColor", lambda *a, **k: QColor())
    undo = len(window.session.history._undo)
    press(tool, 100, 150, double=True)
    assert len(window.session.history._undo) == undo


def test_a_double_click_on_a_stop_does_not_drag_it(window, tool, monkeypatch):
    monkeypatch.setattr(QColorDialog, "getColor", lambda *a, **k: QColor())
    start = rect(window).style.fill
    event = PointerEvent(Point(100, 150), MouseButton.LEFT, double_click=True)
    tool.press(event)
    tool.move(PointerEvent(Point(140, 150), MouseButton.LEFT))
    tool.release(PointerEvent(Point(140, 150), MouseButton.LEFT))
    assert rect(window).style.fill == start


def test_dragging_an_end_still_moves_it_and_selects_its_stop(window, tool):
    down = PointerEvent(Point(100, 150), MouseButton.LEFT)
    tool.press(down)
    tool.move(PointerEvent(Point(120, 150), MouseButton.LEFT))
    tool.release(PointerEvent(Point(120, 150), MouseButton.LEFT))
    assert rect(window).style.fill.x1 == 120
    assert window.session.selected_stop == (rect(window).id, 0)


def test_delete_removes_the_selected_stop_but_keeps_two(window, tool):
    press(tool, 200, 150, double=True)
    assert tool.wants_key(KeyEvent("Delete"))
    tool.key_press(KeyEvent("Delete"))
    assert len(rect(window).style.fill.stops) == 2
    assert window.session.selected_stop is None
    press(tool, 100, 150)
    tool.key_press(KeyEvent("Delete"))
    assert len(rect(window).style.fill.stops) == 2


def test_handles_show_the_colour_of_their_stop(window, tool):
    nodes = [o for o in tool.overlays(1.0) if hasattr(o, "color") and hasattr(o, "shape")]
    assert {n.color.to_hex(False) for n in nodes} == {"#e04040"}


def test_the_dock_marks_the_selected_stop(window, tool):
    press(tool, 300, 150)
    fields = window.properties.stops._offset_fields
    assert [bool(f.styleSheet()) for f in fields] == [False, True]
    window.session.select_stop(None)
    assert not any(f.styleSheet() for f in fields)


def test_changing_the_selection_forgets_the_stop(window, tool):
    press(tool, 100, 150)
    window.session.selection.clear()
    assert window.session.selected_stop is None


def test_leaving_the_tool_forgets_the_stop(window, tool):
    press(tool, 100, 150)
    window.set_tool("select")
    assert window.session.selected_stop is None
    from chareditor.core.selection_style import set_selection_style

    window.session.selection.set([rect(window).id])
    set_selection_style(window.session, fill=Color(0, 0, 255))
    assert rect(window).style.fill == Color(0, 0, 255)
