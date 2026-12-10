"""The Export panel, through its real widgets in the window."""

import pytest
from lxml import etree
from PIL import Image
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest

from chareditor.api import EditorApi
from chareditor.cli.main import main as cli_main
from chareditor.core.animation import Animation
from chareditor.core.commands.document_cmds import InsertNode, SetProperties
from chareditor.core.elements import Rect
from chareditor.core.style import Color, Style
from chareditor.ui.main_window import MainWindow
from chareditor.ui.panels.export_panel import ExportPanel


@pytest.fixture
def window(qtbot) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1400, 900)
    win.show()
    layer = win.session.document.layers()[0]
    for node_id, x, color in (("a", 50.0, Color(255, 0, 0)), ("b", 200.0, Color(0, 0, 255))):
        rect = Rect(
            id=node_id, x=x, y=50, width=80, height=100, style=Style(fill=color, stroke=None)
        )
        win.session.execute(InsertNode(layer.id, len(layer.children), rect, "add"))
    return win


@pytest.fixture
def panel(window) -> ExportPanel:
    return window.export_panel


def animated(window: MainWindow) -> None:
    window.session.document.animations = [
        Animation(id="w", name="Walk", length=6, fps=12.0),
        Animation(id="r", name="Run", length=4, fps=12.0),
    ]


def test_menu_entries_open_the_right_tab(window, panel):
    window.acts.export_svg.trigger()
    assert window.export_dock.isVisible()
    assert panel.tabs.tabText(panel.tabs.currentIndex()) == "Image"
    window.acts.export_animation.trigger()
    assert panel.tabs.tabText(panel.tabs.currentIndex()) == "Animation"


def test_the_panel_can_be_closed_and_opened_again(window):
    window.file_export()
    window.export_dock.close()
    assert not window.export_dock.isVisible()
    window.file_export()
    assert window.export_dock.isVisible()


def test_opening_with_objects_selected_exports_the_selection(window, panel):
    window.session.selection.set(["b"])
    window.file_export()
    assert panel.image_area.key() == "selection"
    assert panel.image_area.fields["X"].value() == 200
    assert panel.image_area.fields["W"].value() == 80
    assert "80 x 100" in panel.image_size.text()


def test_opening_with_nothing_selected_exports_the_drawing_and_selection_is_off(window, panel):
    window.file_export()
    assert panel.image_area.key() == "drawing"
    assert not panel.image_area.buttons["selection"].isEnabled()
    assert not panel.image_area.only_selected.isEnabled()
    assert panel.image_area.fields["W"].value() == 230


def test_an_edit_updates_the_numbers_once_it_stops(window, panel, qtbot):
    window.session.selection.set(["b"])
    window.file_export()
    calls = []
    original = panel._refresh_image
    panel._refresh_image = lambda: (calls.append(1), original())
    for x in (210.0, 220.0, 230.0):
        window.session.execute(SetProperties("b", {"x": x}, "move", "m"))
    assert calls == []  # not during the drag
    qtbot.waitUntil(lambda: panel.image_area.fields["X"].value() == 230, timeout=2000)
    assert len(calls) == 1


def test_changing_the_selection_updates_the_numbers(window, panel):
    window.session.selection.set(["a"])
    window.file_export()
    assert panel.image_area.fields["X"].value() == 50
    window.session.selection.set(["b"])
    assert panel.image_area.fields["X"].value() == 200


def test_deselecting_falls_back_to_the_drawing(window, panel):
    window.session.selection.set(["a"])
    window.file_export()
    window.session.selection.clear()
    assert panel.image_area.key() == "drawing"
    assert panel.image_area.fields["W"].value() == 230


def test_area_buttons_set_the_numbers(window, panel):
    window.file_export()
    QTest.mouseClick(panel.image_area.buttons["page"], Qt.MouseButton.LeftButton)
    assert panel.image_area.fields["W"].value() == window.session.document.width


def test_typing_a_number_switches_to_custom(window, panel):
    window.file_export()
    panel.image_area.fields["W"].setValue(33)
    assert panel.image_area.key() == "custom"
    assert panel.image_rect().width == 33
    assert "33 x" in panel.image_size.text()


def test_refreshing_does_not_turn_an_area_into_custom(window, panel):
    window.session.selection.set(["a"])
    window.file_export()
    window.session.selection.set(["b"])
    assert panel.image_area.key() == "selection"


def test_scale_changes_the_size_of_the_file(window, panel, tmp_path):
    window.session.selection.set(["a"])
    window.file_export()
    panel.image_scale.setValue(2.0)
    assert "160 x 200" in panel.image_size.text()
    panel.save_image(tmp_path / "x.png")
    image = QImage(str(tmp_path / "x.png"))
    assert (image.width(), image.height()) == (160, 200)


def test_export_button_writes_the_selection_only(window, panel, tmp_path):
    window.session.selection.set(["a"])
    window.file_export()
    panel.image_area.only_selected.setChecked(True)
    panel.image_file.setText(str(tmp_path / "x.png"))
    QTest.mouseClick(panel.image_export, Qt.MouseButton.LeftButton)
    assert (tmp_path / "x.png").exists()
    assert "x.png" in panel.image_result.text()
    assert "x.png" in window.statusBar().currentMessage()


def test_only_selected_hides_others_inside_a_bigger_area(window, panel, tmp_path):
    window.session.selection.set(["a"])
    window.file_export()
    panel.image_area.set_key("page")
    panel.image_area.only_selected.setChecked(True)
    panel.save_image(tmp_path / "x.png")
    image = QImage(str(tmp_path / "x.png"))
    assert image.pixelColor(100, 100).alpha() == 255
    assert image.pixelColor(240, 100).alpha() == 0


def test_format_changes_the_extension_of_the_file(window, panel):
    window.file_export()
    panel.image_file.setText("C:/somewhere/hero.png")
    panel.image_format.setCurrentIndex(panel.image_format.findData("svg"))
    assert panel.image_file.text().endswith("hero.svg")
    assert not panel.image_background.isEnabled()
    panel.image_format.setCurrentIndex(panel.image_format.findData("webp"))
    assert panel.image_file.text().endswith("hero.webp")
    assert panel.image_background.isEnabled()


def test_a_failed_export_says_why_in_the_panel(window, panel, tmp_path):
    window.file_export()
    panel.image_scale.setValue(64.0)
    panel.image_area.set_key("custom")
    panel.image_area.fields["W"].setValue(900000)
    panel.save_image(tmp_path / "x.png")
    assert "too big" in panel.image_result.text()
    assert not (tmp_path / "x.png").exists()


def test_export_shows_the_pose_mode_frame(window, panel, tmp_path):
    session = window.session
    window.file_export()
    panel.image_area.set_key("page")
    session.rig.set_pose_mode(True)
    panel.save_image(tmp_path / "x.png")
    assert (tmp_path / "x.png").exists()


def test_the_panel_fits_its_dock_with_no_sideways_scrolling(window, panel):
    for show in (window.file_export, window.file_export_animation):
        show()
        QTest.qWait(10)
        for i in range(panel.tabs.count()):
            panel.tabs.setCurrentIndex(i)
            QTest.qWait(10)
            scroll = panel.tabs.widget(i)
            assert not scroll.horizontalScrollBar().isVisible()
            assert scroll.widget().width() <= scroll.viewport().width()
    # Every area button can be seen, Custom included.
    button = panel.animation_area.buttons["custom"]
    assert button.visibleRegion().boundingRect().width() == button.width()
    # And their words and the numbers can be read.
    panel.tabs.setCurrentIndex(1)
    QTest.qWait(10)
    for button in panel.animation_area.buttons.values():
        assert button.fontMetrics().horizontalAdvance(button.text()) + 16 <= button.width()
    assert panel.first_frame.width() >= 90
    combo = panel.animation_format
    for i in range(combo.count()):
        assert combo.fontMetrics().horizontalAdvance(combo.itemText(i)) + 40 <= combo.width()


def test_file_fields_follow_the_project_until_the_user_changes_them(window, panel, tmp_path):
    window.file_export()
    window.session.path = tmp_path / "hero.chrproj"
    panel.refresh()
    assert panel.image_file.text() == str(tmp_path / "hero.png")
    panel.tabs.setCurrentIndex(1)
    panel.refresh()
    assert panel.folder.text() == str(tmp_path)
    assert panel.base_name.text() == "hero"
    QTest.keyClicks(panel.base_name, "x")
    window.session.path = tmp_path / "other.chrproj"
    panel.refresh()
    assert panel.base_name.text() == "herox"  # typed: stays
    assert panel.image_file.text().endswith("other.png")


# --- animation tab ----------------------------------------------------------------------


def test_animation_area_only_shows_numbers_when_custom(window, panel):
    animated(window)
    window.file_export_animation()
    assert not panel.animation_area.numbers.isVisible()
    QTest.mouseClick(panel.animation_area.buttons["custom"], Qt.MouseButton.LeftButton)
    assert panel.animation_area.numbers.isVisible()
    # It starts from the page, not from an empty area that cannot be exported.
    assert panel.animation_area.fields["W"].value() == window.session.document.width
    panel.animation_area.set_key("drawing")
    assert not panel.animation_area.numbers.isVisible()
    assert panel.image_area.always_numbers


def test_only_the_active_animation_starts_ticked(window, panel):
    animated(window)
    window.session.rig.set_animation("r")
    window.file_export_animation()
    assert [a.id for a in panel.chosen_animations()] == ["r"]
    assert panel.last_frame.value() == 3
    assert "Run: 4 images at 12 fps" in panel.frames_info.text()


def test_a_tick_survives_a_refresh(window, panel):
    animated(window)
    window.session.rig.set_animation("r")
    window.file_export_animation()
    panel.animations.item(0).setCheckState(Qt.CheckState.Checked)
    panel.refresh()
    assert {a.id for a in panel.chosen_animations()} == {"w", "r"}


def test_the_range_follows_the_longest_chosen_animation(window, panel):
    animated(window)
    window.session.rig.set_animation("r")
    window.file_export_animation()
    panel.animations.item(0).setCheckState(Qt.CheckState.Checked)
    assert panel.last_frame.maximum() == 5
    assert panel.last_frame.value() == 5


def test_images_count_is_shown_with_its_speed(window, panel):
    animated(window)
    window.session.rig.set_animation("w")
    window.file_export_animation()
    panel.frame_count.setValue(3)
    assert "Walk: 3 images at 6 fps (frames 0, 2, 4)" in panel.frames_info.text()
    panel.frame_count.setValue(0)
    assert "6 images at 12 fps" in panel.frames_info.text()


def test_nothing_ticked_disables_export(window, panel):
    animated(window)
    window.file_export_animation()
    assert panel.chosen_animations() == []
    assert not panel.animation_export.isEnabled()
    assert "Tick" in panel.frames_info.text()


def test_no_animations_at_all_does_not_fail(window, panel):
    window.file_export_animation()
    assert panel.animations.count() == 0
    assert not panel.animation_export.isEnabled()


def test_sheet_options_only_for_sheets(window, panel):
    animated(window)
    window.file_export_animation()
    panel.animation_format.setCurrentIndex(panel.animation_format.findData("gif"))
    assert not panel.spacing.isVisible() and not panel.columns.isVisible()
    panel.animation_format.setCurrentIndex(panel.animation_format.findData("godot"))
    assert panel.spacing.isVisible() and panel.columns.isVisible()


def test_padding_only_when_the_area_is_fitted(window, panel):
    animated(window)
    window.file_export_animation()
    assert panel.padding.isVisible()
    panel.animation_area.set_key("page")
    assert not panel.padding.isVisible()


@pytest.mark.parametrize(
    ("format_key", "expected"),
    [
        ("gif", ["hero_Run.gif"]),
        ("apng", ["hero_Run.png"]),
        ("webp", ["hero_Run.webp"]),
        ("png", [f"hero_Run_{i:04d}.png" for i in (1, 2, 3, 4)]),
        ("svg", [f"hero_Run_{i:04d}.svg" for i in (1, 2, 3, 4)]),
        ("godot", ["hero.tres", "hero_Run.png"]),
        ("unity", ["hero_Run.png", "hero_Run.png.meta"]),
        ("json", ["hero_Run.json", "hero_Run.png"]),
    ],
)
def test_one_animation_among_several_in_every_format(window, panel, tmp_path, format_key, expected):
    animated(window)
    window.session.rig.set_animation("r")
    window.file_export_animation()
    panel.animation_format.setCurrentIndex(panel.animation_format.findData(format_key))
    panel.folder.setText(str(tmp_path))
    panel.base_name.setText("hero")
    QTest.mouseClick(panel.animation_export, Qt.MouseButton.LeftButton)
    assert sorted(p.name for p in tmp_path.iterdir()) == expected
    assert "Wrote" in panel.animation_result.text()


def test_the_animation_selection_exports_only_the_selected_objects_fitted(window, panel, tmp_path):
    animated(window)
    window.session.rig.set_animation("r")
    window.session.selection.set(["b"])
    window.file_export_animation()
    assert panel.animation_area.key() == "selection"
    panel.animation_area.only_selected.setChecked(True)
    panel.animation_format.setCurrentIndex(panel.animation_format.findData("gif"))
    panel.padding.setValue(0)
    panel.frame_count.setValue(2)
    panel.folder.setText(str(tmp_path))
    panel.base_name.setText("hero")
    panel.export_current_animation()
    with Image.open(tmp_path / "hero_Run.gif") as gif:
        assert gif.size == (80, 100)
        assert gif.n_frames in (1, 2)  # identical frames may merge
        assert gif.convert("RGBA").getpixel((40, 50))[:3][2] > 200


def test_only_selected_in_an_animation_hides_the_others_in_the_area(window, panel, tmp_path):
    animated(window)
    window.session.rig.set_animation("r")
    window.session.selection.set(["b"])
    window.file_export_animation()
    panel.animation_area.set_key("page")
    panel.animation_format.setCurrentIndex(panel.animation_format.findData("png"))
    panel.folder.setText(str(tmp_path))
    panel.base_name.setText("all")
    panel.export_current_animation()
    image = QImage(str(tmp_path / "all_Run_0001.png"))
    assert image.pixelColor(90, 100).alpha() == 255  # the other object shows

    panel.animation_area.only_selected.setChecked(True)
    panel.base_name.setText("only")
    panel.export_current_animation()
    image = QImage(str(tmp_path / "only_Run_0001.png"))
    assert image.pixelColor(90, 100).alpha() == 0  # now it does not
    assert image.pixelColor(240, 100).alpha() == 255


def test_export_failure_reports_in_the_panel(window, panel, tmp_path):
    animated(window)
    window.session.rig.set_animation("r")
    window.file_export_animation()
    panel.animation_area.set_key("custom")
    panel.animation_area.fields["W"].setValue(900000)
    panel.animation_area.fields["H"].setValue(10)
    panel.animation_scale.setValue(64.0)
    panel.folder.setText(str(tmp_path))
    panel.export_current_animation()
    assert "too big" in panel.animation_result.text()


def test_the_object_menu_can_open_the_panel_on_the_selection(window, panel):
    window.set_tool("select")
    pos = window.view.mapFromScene(QPointF(240, 100))
    QTest.mouseClick(window.view.viewport(), Qt.MouseButton.RightButton, pos=pos)
    menu = window.tool_menu
    entry = next(a for a in menu.actions() if a.text().replace("&", "") == "Export…")
    menu.close()
    entry.trigger()
    assert window.export_dock.isVisible()
    assert panel.image_area.key() == "selection"
    assert panel.image_area.fields["X"].value() == 200


# --- AI tools and the command line --------------------------------------------------------


@pytest.fixture
def api() -> EditorApi:
    editor = EditorApi()
    editor.new_project(200, 200)
    editor.create_rect(10, 10, 20, 20, name="red", style={"fill": "#ff0000", "stroke": "none"})
    editor.create_rect(100, 100, 30, 50, name="blue", style={"fill": "#0000ff", "stroke": "none"})
    editor.create_animation("wave", fps=10, length=5)
    return editor


def test_ai_exports_a_gif_of_some_objects_and_frames(api, tmp_path):
    result = api.export_sprites(
        str(tmp_path), "x", "gif", ["wave"], only=["blue"], padding=0, frame_count=2
    )
    assert len(result["written"]) == 1
    assert result["frames"] == {"wave": [0, 2]}  # it loops: 5 frames, without the end
    with Image.open(result["written"][0]) as gif:
        assert gif.size == (30, 50)


def test_ai_exports_an_image_of_some_objects(api, tmp_path):
    result = api.export_png(str(tmp_path / "x.png"), only=["red"])
    assert result["size"] == [20, 20]


def test_ai_exports_an_svg_of_some_objects_and_a_region(api, tmp_path):
    api.export_svg(str(tmp_path / "x.svg"), only=["red"], region=[0, 0, 50, 50])
    root = etree.fromstring((tmp_path / "x.svg").read_bytes())
    assert root.get("viewBox") == "0 0 50 50"
    names = {e.get("{http://www.inkscape.org/namespaces/inkscape}label") for e in root.iter()}
    assert "red" in names and "blue" not in names


def test_ai_background(api, tmp_path):
    written = api.export_sprites(
        str(tmp_path), "x", "webp", ["wave"], fit_content=False, background="#ffffff"
    )["written"]
    with Image.open(written[0]) as image:
        assert image.convert("RGBA").getpixel((190, 190)) == (255, 255, 255, 255)


def test_command_line_exports_a_gif(api, tmp_path, capsys):
    project = tmp_path / "p.chrproj"
    api.save_project(str(project))
    code = cli_main(
        [
            "export",
            str(project),
            "-o",
            str(tmp_path / "out"),
            "--format",
            "gif",
            "--count",
            "2",
            "--only",
            "blue",
            "--padding",
            "0",
        ]
    )
    assert code == 0
    assert "p_wave.gif" in capsys.readouterr().out
    with Image.open(tmp_path / "out" / "p_wave.gif") as gif:
        assert gif.size == (30, 50)
