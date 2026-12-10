"""The mesh drawn, hit, exported and used through the app and the AI tools."""

import pytest
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QSpinBox

from chareditor.api import ApiError, EditorApi
from chareditor.core.elements import Path
from chareditor.core.geometry.transform import Point
from chareditor.core.rig import animation_display
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.core.svg.importer import import_svg_bytes
from chareditor.export.sprites import ExportOptions, export_animations
from chareditor.render import geometry
from chareditor.render.offscreen import render_to_image
from chareditor.tools.base import KeyEvent, MouseButton, PointerEvent
from chareditor.ui.main_window import MainWindow

FILL = {"fill": "#ff0000", "stroke": "none"}
OUTLINED = {"fill": "none", "stroke": "#0000ff", "stroke_width": 4}
TOP = {"row": 0, "col": 1, "x": 0, "y": -30}


@pytest.fixture
def api() -> EditorApi:
    editor = EditorApi()
    editor.new_project(200, 200)
    editor.create_rect(50, 50, 100, 100, name="box", style=FILL)
    editor.create_mesh("box", rows=2, cols=2)
    return editor


def has_ink(image: QImage, x: int, y: int) -> bool:
    return image.pixelColor(x, y).alpha() > 128


def test_undoing_a_bigger_grid_forgets_its_selected_points(qtbot, api):
    win = MainWindow()
    qtbot.addWidget(win)
    win.session.replace_document(api.doc)
    win.set_tool("mesh")
    tool = win.view.tool
    node = api.node("box")
    win.session.selection.set([node.id])
    tool.set_grid(4, 4)
    tool.selected = {24}
    win.session.history.undo()
    assert len(node.mesh.offsets) == 9
    assert not tool.wants_key(KeyEvent("Right"))
    assert tool.selected == set()


def test_the_tool_reports_the_grid(api):
    assert api.get_node("box")["mesh"]["rows"] == 2
    assert len(api.get_node("box")["mesh"]["points"]) == 9
    assert api.get_summary()["nodes"][0]["children"][0]["mesh"] == [2, 2]


def test_rendering_shows_the_deformation_and_the_art_stays(api):
    assert not has_ink(render_to_image(api.doc), 100, 30)
    api.set_mesh("box", [TOP])
    image = render_to_image(api.doc)
    assert has_ink(image, 100, 30)  # the bulge above the top edge
    assert not has_ink(image, 55, 30)  # the corner did not go up
    assert api.get_node("box")["geometry"]["y"] == 50


def test_the_stroke_follows_the_deformed_edge_with_its_width(api):
    api.set_style(["box"], OUTLINED)
    api.set_mesh("box", [TOP])
    image = render_to_image(api.doc)
    assert has_ink(image, 100, 20)  # on the moved edge, at the top of the bulge
    assert not has_ink(image, 100, 50)  # no longer where the edge was
    # Its thickness there, up and down the centre: about the stroke width.
    column = [y for y in range(10, 40) if has_ink(image, 100, y)]
    assert 3 <= len(column) <= 6


def test_hit_testing_and_boxes_follow_it(api):
    api.set_mesh("box", [TOP])
    assert geometry.hit_test(api.doc, Point(100, 30)) is not None
    box = geometry.node_bbox(api.doc.layers()[0].children[0])
    assert box.y == pytest.approx(20, abs=0.5)
    assert api.get_node("box")["bbox"][1] == pytest.approx(20, abs=0.5)


def test_svg_export_writes_the_deformed_shape(api):
    assert b"<rect" in export_svg_bytes(api.doc)  # at rest, the real shape
    api.set_mesh("box", [TOP])
    svg = export_svg_bytes(api.doc)
    assert b"<rect" not in svg
    again = render_to_image(import_svg_bytes(svg).document)
    assert has_ink(again, 100, 30)


def test_text_deforms_and_exports_as_a_path(api):
    api.create_text("Hola", 60, 120, font_size=30, name="label")
    api.create_mesh("label", rows=2, cols=2)
    api.set_mesh("label", [{"row": 0, "col": 1, "x": 0, "y": -20}])
    assert b"<text" not in export_svg_bytes(api.doc)


def test_an_animation_keys_the_mesh(api):
    api.create_animation("wobble", length=11)
    api.key_mesh("wobble", 0, "box", [])
    api.key_mesh("wobble", 10, "box", [TOP], "linear")
    animation = api.doc.animations[0]
    node = api.node("box").id
    assert animation_display(api.doc, animation, 10).deformed[node].bbox().y == pytest.approx(20)
    assert animation_display(api.doc, animation, 5).deformed[node].bbox().y == pytest.approx(35)
    assert api.get_node("box")["mesh"]["points"][1] == [100, 50]  # the mesh itself is at rest
    keys = api.get_animation("wobble")["tracks"]["mesh"][node]["keys"]
    assert keys[1]["interpolation"] == "linear"
    assert keys[1]["offsets"][1] == [0, -30]


def test_preview_and_sprites_show_the_keys(api, tmp_path):
    api.create_animation("wobble", length=2)
    api.key_mesh("wobble", 0, "box", [])
    api.key_mesh("wobble", 1, "box", [TOP])
    png = api.render_preview(animation="wobble", frame=1, max_size=200)
    image = QImage()
    assert image.loadFromData(png.data, "PNG")
    assert image.pixelColor(100, 30).red() > 200
    assert image.pixelColor(100, 30).green() < 50
    options = ExportOptions(format="png", fit_content=False)
    first, second = sorted(
        export_animations(api.doc, list(api.doc.animations), tmp_path, "x", options)
    )[:2]
    assert not has_ink(QImage(str(first)), 100, 30)
    assert has_ink(QImage(str(second)), 100, 30)


def test_a_mesh_with_a_bone_on_top(api):
    api.set_mesh("box", [TOP])
    api.create_skeleton("S")
    api.add_bone("root", start=[100, 100], end=[100, 50])
    api.bind(["box"], "root")
    api.set_pose({"root": {"x": 40}})
    png = api.render_preview(max_size=200)
    image = QImage()
    image.loadFromData(png.data, "PNG")
    assert image.pixelColor(140, 30).red() > 200  # the bulge, carried by the bone
    assert image.pixelColor(140, 30).green() < 50


def test_apply_and_remove(api):
    api.set_mesh("box", [TOP])
    api.apply_mesh("box")
    node = api.get_node("box")
    assert node["type"] == "path"
    assert "mesh" not in node
    assert node["bbox"][1] == pytest.approx(20, abs=0.5)
    api.undo()
    api.remove_mesh("box")
    assert api.get_node("box")["bbox"][1] == 50


@pytest.mark.parametrize(
    ("call", "message"),
    [
        (lambda a: a.set_mesh("box", [{"row": 9, "col": 0, "x": 0, "y": 0}]), "No mesh point"),
        (lambda a: a.create_mesh("ghost"), "ghost"),
        (lambda a: a.key_mesh("nope", 0, "box", []), "nope"),
        (lambda a: (a.create_rect(0, 0, 9, 9, name="b"), a.set_mesh("b", []))[1], "no mesh"),
    ],
)
def test_errors_are_clear(api, call, message):
    with pytest.raises(ValueError, match=message):
        call(api)


def test_a_key_out_of_range_is_refused(api):
    api.create_animation("a", length=5)
    with pytest.raises(ApiError, match="outside"):
        api.key_mesh("a", 5, "box", [])


def test_batch_checks_the_points(api):
    bad = {"tool": "set_mesh", "args": {"ref": "box", "points": [{"row": 0, "col": 0, "z": 1}]}}
    with pytest.raises(ApiError):
        api.batch([bad])


def test_a_project_keeps_it(api, tmp_path):
    api.set_mesh("box", [TOP])
    path = tmp_path / "m.chrproj"
    api.save_project(str(path))
    other = EditorApi()
    other.open_project(str(path))
    assert other.get_node("box")["bbox"][1] == pytest.approx(20, abs=0.5)


def test_the_cli_renders_it(api, tmp_path):
    from chareditor.cli.main import main

    api.set_mesh("box", [TOP])
    path = tmp_path / "m.chrproj"
    api.save_project(str(path))
    out = tmp_path / "m.png"
    assert main(["render", str(path), "-o", str(out)]) == 0
    assert has_ink(QImage(str(out)), 100, 30)


# --- the app ------------------------------------------------------------------------


@pytest.fixture
def window(qtbot, api):
    win = MainWindow(api.session)
    qtbot.addWidget(win)
    win.show()
    qtbot.waitExposed(win)
    return win


def event(x, y):
    return PointerEvent(Point(x, y), MouseButton.LEFT)


def test_the_tool_is_in_the_tool_box_with_its_shortcut(window):
    action = window.toolbox.actions_by_name["mesh"]
    assert action.isEnabled()
    assert action.shortcut().toString() == "Shift+M"
    action.trigger()
    assert window.view.tool.name == "mesh"


def test_the_canvas_redraws_with_the_mesh(qtbot, window, api):
    item = window.view.sync.item_for(api.node("box").id)
    assert item.boundingRect().top() > 40
    window.set_tool("mesh")
    window.session.selection.set([api.node("box").id])
    tool = window.view.tool
    tool.press(event(100, 50))
    tool.move(event(100, 30))
    tool.move(event(100, 20))
    tool.release(event(100, 20))
    qtbot.wait(20)
    assert item.boundingRect().top() < 25


def test_the_grid_controls_change_the_mesh(qtbot, window, api):
    window.set_tool("mesh")
    window.session.selection.set([api.node("box").id])
    qtbot.wait(30)
    spins = [s for s in window.tool_controls.findChildren(QSpinBox) if s.isVisible()]
    assert len(spins) >= 2
    spins[0].setValue(4)
    assert api.node("box").mesh.rows == 4


def test_the_tool_stays_in_pose_mode_and_keys(qtbot, window, api):
    api.create_animation("wobble", length=10)
    rig = window.session.rig
    rig.set_animation(window.session.document.animations[0].id)
    window.acts.pose_mode.setChecked(True)
    rig.set_frame(3, window.session.document)
    window.session.selection.set([api.node("box").id])
    window.set_tool("mesh")
    assert rig.pose_mode
    tool = window.view.tool
    tool.press(event(100, 50))
    tool.move(event(100, 20))
    tool.release(event(100, 20))
    animation = window.session.document.animations[0]
    assert [k.frame for k in animation.mesh_tracks[api.node("box").id]] == [3]


def test_the_timeline_shows_a_mesh_row(qtbot, window, api):
    api.create_animation("wobble", length=10)
    api.key_mesh("wobble", 2, "box", [TOP])
    window.session.rig.set_animation(window.session.document.animations[0].id)
    rows = window.timeline_panel.view.rows()
    assert any(r.kind == "mesh" and r.track == api.node("box").id for r in rows)


def test_apply_from_the_tool_keeps_the_same_object(window, api):
    window.set_tool("mesh")
    node_id = api.node("box").id
    window.session.selection.set([node_id])
    tool = window.view.tool
    tool.press(event(100, 50))
    tool.move(event(100, 20))
    tool.release(event(100, 20))
    tool.apply()
    assert isinstance(window.session.document.get(node_id), Path)
