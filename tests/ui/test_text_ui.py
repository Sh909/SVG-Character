import pytest
from lxml import etree
from PySide6.QtCore import QPoint, Qt

from chareditor.core.elements import Text
from chareditor.core.text import TextAnchor
from chareditor.ui.main_window import MainWindow


@pytest.fixture
def window(qtbot, fonts):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    return window


def view_pos(window, x, y) -> QPoint:
    return window.view.mapFromScene(x, y)


def texts(window):
    return [n for n in window.session.document.walk() if isinstance(n, Text)]


def test_typing_on_canvas_beats_tool_shortcuts_and_space_pan(qtbot, window):
    window.set_tool("text")
    vp = window.view.viewport()
    qtbot.mouseClick(vp, Qt.MouseButton.LeftButton, pos=view_pos(window, 50, 100))
    window.view.setFocus()
    # "r" and "e" are tool shortcuts and Space pans: while typing they are text.
    qtbot.keyClicks(window.view, "red ok")
    qtbot.keyClick(window.view, Qt.Key.Key_Return)
    qtbot.keyClicks(window.view, "x")
    assert window.view.tool is window.tools["text"]
    (text,) = texts(window)
    assert text.text == "red ok\nx"
    qtbot.keyClick(window.view, Qt.Key.Key_Escape)
    assert window.session.selection.ids == [text.id]
    # Not editing: letters switch tools again.
    qtbot.keyClick(window.view, Qt.Key.Key_R)
    assert window.view.tool is window.tools["rect"]


def test_double_click_with_selector_edits_text(qtbot, window):
    text = Text(x=50, y=100, text="Play", font_size=30)
    window.session.document.layers()[0].append(text)
    window.view.viewport().update()
    center = text.outline().bbox().center
    qtbot.mouseDClick(window.view.viewport(), Qt.MouseButton.LeftButton,
                      pos=view_pos(window, center.x, center.y))  # fmt: skip
    assert window.view.tool is window.tools["text"]
    assert window.tools["text"].editing
    window.view.setFocus()
    qtbot.keyClick(window.view, Qt.Key.Key_End)
    qtbot.keyClicks(window.view, "!")
    assert text.text == "Play!"


def test_tool_controls_change_selected_text(window):
    text = Text(x=50, y=100, text="Score", font_size=30)
    window.session.document.layers()[0].append(text)
    window.session.selection.set([text.id])
    window.set_tool("text")
    controls = window.tool_controls
    assert controls.font_size.value() == 30
    controls.font_size.setValue(40)
    controls.bold.setChecked(True)
    controls.anchor.setCurrentIndex(1)
    assert text.font_size == 40 and text.font_weight == 700
    assert text.anchor == TextAnchor.MIDDLE
    assert window.session.settings.shapes.text_font_size == 40


def test_text_panel_apply_and_set_as_default(window):
    panel = window.text_panel
    window.acts.text_font.trigger()
    assert not panel.apply_button.isEnabled()
    text = Text(x=50, y=100, text="Menu", font_size=30)
    window.session.document.layers()[0].append(text)
    window.session.selection.set([text.id])
    assert panel.text.toPlainText() == "Menu" and panel.font_size.value() == 30
    panel.text.setPlainText("Main\nmenu")
    panel.font_size.setValue(18)
    panel.italic.setChecked(True)
    panel.apply()
    assert text.text == "Main\nmenu" and text.font_size == 18 and text.italic
    window.session.history.undo()
    assert text.text == "Menu" and text.font_size == 30
    panel.letter_spacing.setValue(3)
    panel.set_as_default()
    assert window.session.settings.shapes.text_letter_spacing == 3
    assert window.tool_controls.letter_spacing.value() == 3


def test_export_text_as_paths_preference(window, tmp_path):
    window.session.document.layers()[0].append(Text(x=10, y=50, text="Go"))
    out = tmp_path / "a.svg"
    window.file_export()
    window.export_panel.image_area.set_key("page")
    window.export_panel.save_image(out)
    assert b"<text" in out.read_bytes()
    window.preferences_panel.checks["svg_text_to_path"].setChecked(True)
    window.export_panel.save_image(out)
    root = etree.fromstring(out.read_bytes())
    assert b"<text" not in out.read_bytes()
    assert root.find(".//{http://www.w3.org/2000/svg}path").get("aria-label") == "Go"
