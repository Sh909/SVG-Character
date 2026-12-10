"""Smooth bindings drawn, hit, exported and used through the app and the AI tools."""

import pytest
from PySide6.QtGui import QImage

from chareditor.api import ApiError, EditorApi
from chareditor.core.geometry.transform import Point
from chareditor.core.rig import animation_display, posed_display
from chareditor.core.skeleton import SMOOTH
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.core.svg.importer import import_svg_bytes
from chareditor.export.sprites import ExportOptions, export_animations
from chareditor.render import geometry
from chareditor.render.offscreen import render_to_image
from chareditor.ui.main_window import MainWindow

FILL = {"fill": "#ff0000", "stroke": "none"}


@pytest.fixture
def api() -> EditorApi:
    editor = EditorApi()
    editor.new_project(200, 200)
    editor.create_rect(50, 50, 100, 10, name="arm", style=FILL)
    editor.create_skeleton("S")
    editor.add_bone("upper", start=[50, 55], end=[100, 55])
    editor.add_bone("fore", end=[150, 55], parent="upper")
    editor.bind_smooth(["arm"])
    return editor


def has_ink(image: QImage, x: int, y: int) -> bool:
    return image.pixelColor(x, y).alpha() > 128


def test_rendering_bends_the_shape(api):
    api.set_pose({"fore": {"rotation": 90}})
    image = render_to_image(api.doc, display=posed_display(api.doc))
    assert has_ink(image, 70, 55)  # the upper part stays
    assert has_ink(image, 100, 90)  # the forearm now goes down
    assert not has_ink(image, 140, 55)  # and no longer along x


def test_the_art_renders_straight_at_rest(api):
    image = render_to_image(api.doc)
    assert has_ink(image, 140, 55)
    assert not has_ink(image, 100, 90)


def test_hit_testing_follows_the_bent_shape(api):
    api.set_pose({"fore": {"rotation": 90}})
    display = posed_display(api.doc)
    assert geometry.hit_test(api.doc, Point(100, 90), 0.0, display) is not None
    assert geometry.hit_test(api.doc, Point(140, 55), 0.0, display) is None


def test_svg_export_writes_the_bent_shape_and_looks_the_same(api):
    api.set_pose({"fore": {"rotation": 90}})
    display = posed_display(api.doc)
    svg = export_svg_bytes(api.doc, display=display)
    assert b"<rect" not in svg
    result = import_svg_bytes(svg)
    original = render_to_image(api.doc, display=display)
    again = render_to_image(result.document)
    assert has_ink(again, 100, 90)
    assert not has_ink(again, 140, 55)
    assert original.size() == again.size()


def test_svg_export_at_rest_keeps_the_real_shape(api):
    assert b"<rect" in export_svg_bytes(api.doc)


def test_text_bends_as_a_path_when_exported(api):
    api.create_text("Hola", 60, 80, font_size=20, name="label")
    api.bind_smooth(["label"])
    api.set_pose({"fore": {"rotation": 90}})
    svg = export_svg_bytes(api.doc, display=posed_display(api.doc))
    assert b"<text" not in svg


def test_sprites_show_the_bend(api, tmp_path):
    api.create_animation("bend", length=2)
    api.key_bones("bend", 0, {"fore": {}})
    api.key_bones("bend", 1, {"fore": {"rotation": 90}})
    written = export_animations(
        api.doc,
        list(api.doc.animations),
        tmp_path,
        "x",
        ExportOptions(format="png", fit_content=False),
    )
    first, second = sorted(written)[:2]
    assert has_ink(QImage(str(first)), 140, 55)
    assert has_ink(QImage(str(second)), 100, 90)
    assert not has_ink(QImage(str(second)), 140, 55)


def test_animation_display_and_preview_agree(api):
    api.create_animation("bend", length=2)
    api.key_bones("bend", 0, {"fore": {}})
    api.key_bones("bend", 1, {"fore": {"rotation": 90}})
    arm_id = api.node("arm").id
    animation = api.doc.animations[0]
    assert arm_id in animation_display(api.doc, animation, 1).deformed
    png = api.render_preview(animation="bend", frame=1, max_size=200)
    image = QImage()
    assert image.loadFromData(png.data, "PNG")
    assert image.pixelColor(100, 90).red() > 200
    assert image.pixelColor(100, 90).green() < 50
    assert image.pixelColor(140, 55).red() < 230  # the background: the arm left it


# --- AI tool ------------------------------------------------------------------------


def test_the_tool_reports_the_kind(api):
    node = api.get_node("arm")
    assert node["smooth"] is True
    assert node["bone"] == "upper"
    child = api.get_summary()["nodes"][0]["children"][0]
    assert child["smooth"] is True


def test_a_rigid_binding_is_not_reported_as_smooth(api):
    api.bind(["arm"], "upper")
    assert api.get_node("arm")["smooth"] is False
    assert "smooth" not in api.get_summary()["nodes"][0]["children"][0]


def test_the_tool_can_limit_the_bones(api):
    result = api.bind_smooth(["arm"], bones=["fore"])
    assert result["bones"] == [api.bone("fore")[1].id]
    assert api.doc.skeletons[0].binding_for(api.node("arm").id).bones == (api.bone("fore")[1].id,)


def test_the_tool_is_one_undo_step_and_explains_errors(api):
    api.undo()
    assert api.get_node("arm")["bone"] is None
    with pytest.raises(ApiError):
        api.bind_smooth(["ghost"])
    with pytest.raises(ApiError):
        api.bind_smooth(["arm"], bones=["ghost"])
    with pytest.raises(ApiError, match="skeleton"):
        api.bind_smooth(["arm"], skeleton="ghost")


def test_a_saved_project_keeps_it(api, tmp_path):
    path = tmp_path / "bend.chrproj"
    api.save_project(str(path))
    other = EditorApi()
    other.open_project(str(path))
    assert other.get_node("arm")["smooth"] is True


# --- the app ------------------------------------------------------------------------


@pytest.fixture
def window(qtbot, api):
    win = MainWindow(api.session)
    qtbot.addWidget(win)
    win.show()
    qtbot.waitExposed(win)
    return win


def test_the_menu_binds_the_selection(window, api):
    api.unbind(["arm"])
    window.session.selection.set([api.node("arm").id])
    window.acts.bind_smooth.trigger()
    assert window.session.document.skeletons[0].binding_for(api.node("arm").id).kind == SMOOTH


def test_the_menu_explains_when_nothing_can_be_bound(window, api):
    window.session.selection.clear()
    window.acts.bind_smooth.trigger()
    assert "Select" in window.statusBar().currentMessage()


def test_with_several_skeletons_it_needs_a_bone(window, api):
    api.unbind(["arm"])
    api.create_skeleton("Other")
    api.add_bone("root", start=[0, 0], end=[9, 9], skeleton="Other")
    window.session.selection.set([api.node("arm").id])
    window.acts.bind_smooth.trigger()
    assert "bone" in window.statusBar().currentMessage()
    window.session.rig.select_bone(api.bone("root")[1].id)
    window.acts.bind_smooth.trigger()
    binding = api.skeleton("Other").binding_for(api.node("arm").id)
    assert binding is not None and binding.kind == SMOOTH


def test_the_canvas_draws_the_bend_in_pose_mode(qtbot, window, api):
    item = window.view.sync.item_for(api.node("arm").id)
    assert item.boundingRect().height() < 15
    window.acts.pose_mode.setChecked(True)
    api.set_pose({"fore": {"rotation": 90}})
    qtbot.wait(30)
    assert item.boundingRect().height() > 30
    window.acts.pose_mode.setChecked(False)
    qtbot.wait(30)
    assert item.boundingRect().height() < 15


def test_the_bones_panel_marks_smooth_pieces(window, api):
    window.show_bones_panel()
    piece = window.bones_panel.item("piece", api.node("arm").id)
    assert piece is not None
    assert "smooth" in piece.text(0)


def test_pose_does_not_change_the_stored_rest(api):
    before = api.get_node("arm")["geometry"]
    api.set_pose({"fore": {"rotation": 45}})
    assert api.get_node("arm")["geometry"] == before
