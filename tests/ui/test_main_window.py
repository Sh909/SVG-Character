from PySide6.QtCore import QPoint, Qt

from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.elements import Rect
from chareditor.core.project import serializer
from chareditor.ui.main_window import MainWindow


def make_window(qtbot) -> MainWindow:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    return window


def doc_to_view(window: MainWindow, x: float, y: float) -> QPoint:
    return window.view.mapFromScene(x, y)


def test_window_starts_with_select_tool(qtbot):
    window = make_window(qtbot)
    assert window.view.tool is window.tools["select"]
    assert "Untitled" in window.windowTitle()


def test_draw_rect_with_mouse_then_undo(qtbot):
    window = make_window(qtbot)
    window.set_tool("rect")
    vp = window.view.viewport()
    start, end = doc_to_view(window, 50, 50), doc_to_view(window, 150, 120)
    qtbot.mousePress(vp, Qt.MouseButton.LeftButton, pos=start)
    qtbot.mouseMove(vp, pos=(start + end) / 2)
    qtbot.mouseMove(vp, pos=end)
    qtbot.mouseRelease(vp, Qt.MouseButton.LeftButton, pos=end)
    children = window.session.document.layers()[0].children
    assert len(children) == 1 and isinstance(children[0], Rect)
    assert window.session.is_modified()
    assert window.windowTitle().startswith("Untitled*")
    window.acts.undo.trigger()
    assert window.session.document.layers()[0].children == []


def test_copy_paste_duplicate_delete(qtbot):
    window = make_window(qtbot)
    layer = window.session.document.layers()[0]
    rect = Rect(x=10, y=10, width=20, height=20)
    layer.append(rect)
    window.session.selection.set([rect.id])
    window.acts.copy.trigger()
    window.acts.paste.trigger()
    assert len(layer.children) == 2
    window.acts.duplicate.trigger()
    assert len(layer.children) == 3
    window.acts.delete.trigger()
    assert len(layer.children) == 2


def test_properties_panel_edits_width(qtbot):
    window = make_window(qtbot)
    layer = window.session.document.layers()[0]
    rect = Rect(x=10, y=10, width=20, height=20)
    layer.append(rect)
    window.session.selection.set([rect.id])
    window.properties.w_box.setValue(50)
    assert rect.width == 50
    window.session.history.undo()
    assert rect.width == 20


def test_open_saved_project(qtbot, tmp_path):
    window = make_window(qtbot)
    layer = window.session.document.layers()[0]
    layer.append(Rect(id="keep", width=5, height=5))
    path = tmp_path / "a.chrproj"
    serializer.save(window.session.document, path)
    window.open_path(path)
    assert window.session.document.find("keep") is not None
    assert not window.session.is_modified()
    assert "a.chrproj" in window.windowTitle()


def test_close_with_unsaved_changes_asks_and_can_cancel(qtbot, message_box_answers):
    from PySide6.QtWidgets import QMessageBox

    window = make_window(qtbot)
    window.session.document.layers()[0].append(Rect(width=5, height=5))
    window.session.execute(SetProperties(window.session.document.id, {"width": 300}))
    message_box_answers["warning"] = QMessageBox.StandardButton.Cancel
    assert not window.close()
    assert message_box_answers["calls"] == 1
    message_box_answers["warning"] = QMessageBox.StandardButton.Discard
    assert window.close()


def test_object_to_path_action(qtbot):
    from chareditor.core.commands.document_cmds import InsertNode
    from chareditor.core.elements import Path

    window = make_window(qtbot)
    session = window.session
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="r", width=10, height=10)))
    session.selection.set(["r"])
    window.acts.object_to_path.trigger()
    assert isinstance(session.document.get("r"), Path)
    assert session.selection.ids == ["r"]
    window.acts.undo.trigger()
    assert isinstance(session.document.get("r"), Rect)


def test_tool_keys_override_menu_shortcuts(qtbot):
    from chareditor.core.commands.document_cmds import InsertNode
    from chareditor.core.elements import Path

    window = make_window(qtbot)
    session = window.session
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="r", x=300, y=300, width=10, height=10)))
    session.selection.set(["r"])
    window.set_tool("pen")
    vp = window.view.viewport()
    for x in (50, 100, 150):
        qtbot.mouseClick(vp, Qt.MouseButton.LeftButton, pos=doc_to_view(window, x, 50))
    window.view.setFocus()
    # Backspace must remove the pen's last node, not delete the selected rect.
    qtbot.keyClick(window.view, Qt.Key.Key_Backspace)
    assert session.document.find("r") is not None
    qtbot.keyClick(window.view, Qt.Key.Key_Return)
    (path,) = [c for c in layer.children if isinstance(c, Path)]
    assert len(path.data.subpaths[0].nodes()) == 2

    window.set_tool("node")
    qtbot.mouseClick(vp, Qt.MouseButton.LeftButton, pos=doc_to_view(window, 100, 50))
    qtbot.keyClick(window.view, Qt.Key.Key_Delete)
    assert session.document.find(path.id) is None  # a 2-node path minus one node is removed
    assert session.document.find("r") is not None


def test_boolean_actions(qtbot):
    from chareditor.core.commands.document_cmds import InsertNode
    from chareditor.core.elements import Path

    window = make_window(qtbot)
    session = window.session
    layer = session.document.layers()[0]
    assert not window.acts.union.isEnabled()
    session.execute(InsertNode(layer.id, 0, Rect(id="a", width=20, height=20)))
    session.execute(InsertNode(layer.id, 1, Rect(id="b", x=10, y=10, width=20, height=20)))
    session.selection.set(["a", "b"])
    assert window.acts.union.isEnabled()
    window.acts.union.trigger()
    assert [c.id for c in layer.children] == ["a"]
    assert isinstance(session.document.get("a"), Path)
    assert session.selection.ids == ["a"]
    window.acts.undo.trigger()
    session.selection.set(["a", "b"])
    session.execute(InsertNode(layer.id, 2, Rect(id="c", x=500, y=500, width=1, height=1)))
    session.selection.set(["a", "c"])
    window.acts.intersection.trigger()  # empty result: nothing changes
    assert [c.id for c in layer.children] == ["a", "b", "c"]


def test_properties_panel_gradient_and_stroke_style(qtbot):
    from chareditor.core.commands.document_cmds import InsertNode
    from chareditor.core.style import LinearGradient, LineCap, RadialGradient

    window = make_window(qtbot)
    session = window.session
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="r", x=10, y=10, width=100, height=50)))
    session.selection.set(["r"])
    panel = window.properties
    assert panel.gradient_box.isHidden()
    panel.fill_kind.setCurrentText("Linear")
    fill = session.document.get("r").style.fill
    assert isinstance(fill, LinearGradient)
    assert (fill.x1, fill.x2) == (10, 110)
    assert not panel.gradient_box.isHidden()
    panel.stops._add()
    assert len(session.document.get("r").style.fill.stops) == 3
    panel.fill_kind.setCurrentText("Radial")
    assert isinstance(session.document.get("r").style.fill, RadialGradient)
    panel.linecap.setCurrentText("round")
    assert session.document.get("r").style.stroke_linecap == LineCap.ROUND
    panel.fill_kind.setCurrentText("None")
    assert session.document.get("r").style.fill is None
    window.acts.undo.trigger()
    assert session.document.get("r").style.stroke_linecap == LineCap.ROUND


def test_snapping_menu_updates_settings(qtbot):
    window = make_window(qtbot)
    snap = window.session.settings.snap
    assert window.acts.snap_enabled.isChecked() and snap.enabled
    window.acts.snap_edges.trigger()
    assert not snap.edges
    window.acts.snap_enabled.trigger()
    assert not snap.enabled
    assert not window.acts.snap_nodes.isEnabled()
    window.acts.toggle_grid.trigger()
    assert snap.grid_visible == window.acts.toggle_grid.isChecked()


def test_open_import_export_svg(qtbot, tmp_path):
    from pathlib import Path as FilePath

    from chareditor.core.document import Group

    fixture = FilePath(__file__).parent.parent / "fixtures" / "svg" / "inkscape_character.svg"
    window = make_window(qtbot)
    session = window.session
    window.open_path(fixture)  # the warnings box is auto-answered by conftest
    assert [layer.name for layer in session.document.layers()] == ["Body", "Head", "Layer 3"]
    assert session.path is None  # saving asks for a .chrproj name
    window.file_new()
    window.import_svg_path(fixture)
    layer = session.document.layers()[0]
    assert [c.name for c in layer.children] == ["Body", "Head", "Layer 3"]
    assert all(isinstance(c, Group) for c in layer.children)
    assert len(session.selection.ids) == 3
    window.acts.undo.trigger()
    assert layer.children == []
    window.file_export()
    window.export_panel.image_area.set_key("page")
    window.export_panel.image_format.setCurrentIndex(2)
    window.export_panel.save_image(tmp_path / "out")
    assert (tmp_path / "out.svg").read_bytes().startswith(b"<?xml")
