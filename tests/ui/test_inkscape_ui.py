from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QInputDialog

from chareditor.core.elements import Rect
from chareditor.core.style import Color, Style
from chareditor.render.geometry import node_bbox
from chareditor.ui import icons, theme
from chareditor.ui.actions import _todo
from chareditor.ui.main_window import MainWindow
from chareditor.ui.toolbar import TOOLS, tool_icon_name


def make_window(qtbot) -> MainWindow:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    return window


def add_rect(window: MainWindow, **kw: float) -> Rect:
    rect = Rect(**({"x": 10, "y": 20, "width": 100, "height": 50} | kw))
    window.session.document.layers()[0].append(rect)
    window.session.selection.set([rect.id])
    return rect


def test_toolbox_lists_in_scope_tools_in_order(qtbot):
    window = make_window(qtbot)
    names = list(window.toolbox.actions_by_name)
    assert names == [spec.name for spec in TOOLS]
    assert len(names) == 20
    for removed in ("3dbox", "calligraphy", "tweak", "spray", "connector", "pages"):
        assert removed not in names
    for name, action in window.toolbox.actions_by_name.items():
        assert action.isEnabled() == (name in window.tools)
    assert all(action.isEnabled() for action in window.toolbox.actions_by_name.values())


def test_tool_shortcuts_follow_inkscape(qtbot):
    window = make_window(qtbot)
    acts = window.toolbox.actions_by_name
    assert QKeySequence("P") in acts["pencil"].shortcuts()
    assert QKeySequence("*") in acts["polygon"].shortcuts()
    assert QKeySequence("F1") in acts["select"].shortcuts()
    assert window.acts.union.shortcut() == QKeySequence("Ctrl++")
    assert window.acts.difference.shortcut() == QKeySequence("Ctrl+-")
    assert QKeySequence("+") in window.acts.zoom_in.shortcuts()


def test_every_tool_and_command_has_an_icon(qtbot):
    window = make_window(qtbot)
    for spec in TOOLS:
        assert icons.has_icon(tool_icon_name(spec.name)), spec.name
    for action in window.commands_bar.actions():
        assert action.isSeparator() or not action.icon().isNull(), action.text()


def test_unimplemented_entries_are_disabled_placeholders(qtbot):
    window = make_window(qtbot)
    # Every in-scope entry is implemented; _todo() still makes placeholders.
    assert window.acts.text_font.isEnabled() and window.acts.set_clip.isEnabled()
    placeholder = _todo(window, "&Future")
    assert not placeholder.isEnabled()
    assert "not available yet" in placeholder.toolTip()
    menus = [a.text().replace("&", "") for a in window.menuBar().actions()]
    assert menus == [
        "File",
        "Edit",
        "View",
        "Layer",
        "Object",
        "Path",
        "Text",
        "Skeleton",
        "Animation",
        "Help",
    ]


def test_palette_click_sets_fill_and_shift_click_sets_stroke(qtbot):
    window = make_window(qtbot)
    rect = add_rect(window)
    red = Color(200, 0, 0)
    window.palette_bar.apply(red, is_stroke=False)
    assert rect.style.fill == red
    window.palette_bar.apply(None, is_stroke=True)
    assert rect.style.stroke is None
    window.acts.undo.trigger()
    assert rect.style.stroke is not None


def test_palette_mouse_click(qtbot):
    window = make_window(qtbot)
    rect = add_rect(window)
    bar = window.palette_bar
    x = int(4 + bar._swatch_width() * 1.5)  # first color after the "none" swatch
    qtbot.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(x, 10))
    assert rect.style.fill == bar.colors[1]


def test_select_controls_edit_bbox_with_proportion_lock(qtbot):
    window = make_window(qtbot)
    rect = add_rect(window)
    controls = window.tool_controls
    assert controls.w_box.value() == 100
    controls.x_box.setValue(40)
    assert node_bbox(rect).x == 40
    controls.lock.setChecked(True)
    controls.w_box.setValue(200)
    box = node_bbox(rect)
    assert round(box.width) == 200 and round(box.height) == 100


def test_rotate_and_flip(qtbot):
    window = make_window(qtbot)
    rect = add_rect(window)
    window.acts.rotate_cw.trigger()
    box = node_bbox(rect)
    assert round(box.width) == 50 and round(box.height) == 100
    window.acts.flip_h.trigger()
    assert rect.world_transform().determinant() < 0
    window.acts.undo.trigger()
    window.acts.undo.trigger()
    assert rect.world_transform().is_identity()


def test_zoom_selection_and_status_zoom_field(qtbot):
    window = make_window(qtbot)
    add_rect(window, width=10, height=10)
    window.acts.zoom_selection.trigger()
    assert window.view.zoom > 5
    assert round(window.zoom_field.value()) == round(window.view.zoom * 100)
    window.zoom_field.setValue(50)
    assert abs(window.view.zoom - 0.5) < 1e-6


def test_layer_selector_switches_current_layer(qtbot):
    window = make_window(qtbot)
    window.acts.add_layer.trigger()
    layers = window.session.document.layers()
    assert window.layer_selector.count() == len(layers) == 2
    window.layer_selector.setCurrentIndex(window.layer_selector.findData(layers[0].id))
    assert window.session.selection.current_layer() is layers[0]


def test_show_hide_bars(qtbot):
    window = make_window(qtbot)
    window.acts.toggle_palette.setChecked(False)
    window.acts.toggle_commands.setChecked(False)
    assert not window.palette_bar.isVisible() and not window.commands_bar.isVisible()
    window.acts.toggle_palette.setChecked(True)
    assert window.palette_bar.isVisible()


def test_theme_has_light_and_dark_palettes():
    for colors in (theme.LIGHT, theme.DARK):
        sheet = theme.build_style_sheet(colors)
        assert colors.accent in sheet
        assert theme.build_palette(colors).color(theme.QPalette.ColorRole.Highlight).name()


def test_path_menu_commands_run_on_the_selection(qtbot):
    window = make_window(qtbot)
    a = add_rect(window)
    b = add_rect(window, x=50)
    window.session.selection.set([a.id, b.id])
    assert window.acts.combine.isEnabled()
    window.acts.combine.trigger()
    (path,) = window.session.document.layers()[0].children
    assert window.session.selection.ids == [path.id]
    window.acts.break_apart.trigger()
    assert len(window.session.selection.ids) == 2
    window.acts.undo.trigger()
    window.session.selection.clear()
    window.acts.simplify.trigger()  # disabled without a selection: nothing happens
    assert len(window.session.document.layers()[0].children) == 1


def test_paste_in_place_keeps_position(qtbot):
    window = make_window(qtbot)
    rect = add_rect(window)
    window.acts.copy.trigger()
    window.acts.paste_in_place.trigger()
    (pasted_id,) = window.session.selection.ids
    pasted = window.session.document.get(pasted_id)
    assert pasted_id != rect.id
    assert node_bbox(pasted) == node_bbox(rect)


def test_rename_and_duplicate_layer(qtbot, monkeypatch):
    window = make_window(qtbot)
    add_rect(window)
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Arms", True))
    window.acts.rename_layer.trigger()
    layers = window.session.document.layers()
    assert layers[0].name == "Arms"
    window.acts.duplicate_layer.trigger()
    layers = window.session.document.layers()
    assert [layer.name for layer in layers] == ["Arms", "Arms copy"]
    assert window.session.selection.current_layer() is layers[1]


def test_dialog_docks_open_as_tabs(qtbot):
    window = make_window(qtbot)
    assert not window.align_dock.isVisible()
    window.acts.align.trigger()
    window.acts.transform.trigger()
    window.acts.document_properties.trigger()
    assert window.align_dock.isVisible() and window.document_dock.isVisible()
    assert window.align_dock in window.tabifiedDockWidgets(window.objects_dock)


def test_align_panel_aligns_left_edges_to_first_selected(qtbot):
    window = make_window(qtbot)
    a = add_rect(window, x=10, y=0, width=20, height=20)
    b = add_rect(window, x=50, y=40, width=30, height=10)
    window.session.selection.set([a.id, b.id])
    panel = window.align_panel
    panel.target.setCurrentIndex(panel.target.findData("first"))
    panel.buttons["align-h-start"].click()
    assert node_bbox(b).x == 10 and node_bbox(a).x == 10
    panel.buttons["align-v-end"].click()
    assert node_bbox(b).bottom == 20
    window.acts.undo.trigger()
    assert node_bbox(b).bottom == 50


def test_transform_panel_tabs(qtbot):
    window = make_window(qtbot)
    rect = add_rect(window, x=0, y=0, width=10, height=10)
    panel = window.transform_panel
    panel.move_x.setValue(5)
    panel.apply()
    assert node_bbox(rect).x == 5
    panel.move_relative.setChecked(False)  # converts to absolute values
    assert panel.move_x.value() == 10
    panel.tabs.setCurrentIndex(1)
    panel.scale_w.setValue(200)
    panel.apply()
    box = node_bbox(rect)
    assert (box.width, box.height, box.center.x) == (20, 10, 10)
    panel.tabs.setCurrentIndex(2)
    panel.angle.setValue(90)
    panel.apply()
    box = node_bbox(rect)
    assert round(box.width, 6) == 10 and round(box.height, 6) == 20


def test_document_panel_background_and_resize_page(qtbot):
    window = make_window(qtbot)
    rect = add_rect(window, x=100, y=50, width=40, height=20)
    rect.style = Style(fill=Color(255, 0, 0), stroke=Color(0, 0, 0), stroke_width=4)
    doc = window.session.document
    panel = window.document_panel
    panel.background_on.setChecked(True)
    assert doc.background is not None
    panel.margin.setValue(8)
    window.session.selection.clear()
    window.acts.resize_page.trigger()
    assert (doc.width, doc.height) == (40 + 4 + 16, 20 + 4 + 16)  # stroke included
    assert node_bbox(rect).x == 10 and node_bbox(rect).y == 10
    assert panel.width_box.value() == doc.width
    window.acts.undo.trigger()
    assert (doc.width, doc.height) == (512, 512)
