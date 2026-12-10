"""Generate Motion and Close in the window; the AI tools; inspecting exports; a smaller SVG."""

import pytest
from PIL import Image
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QDialog

from chareditor.api import ApiError, EditorApi
from chareditor.cli.main import main as cli_main
from chareditor.core.animation import Animation
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.commands.history import History
from chareditor.core.commands.mesh_cmds import create_mesh, set_mesh_offsets
from chareditor.core.commands.skeleton_cmds import add_skeleton
from chareditor.core.document import Document
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.gradient_bands import bent_bands
from chareditor.core.mesh import PointMesh
from chareditor.core.skeleton import Bone, Skeleton
from chareditor.core.style import Color, GradientStop, LinearGradient, RadialGradient, Style
from chareditor.core.svg.exporter import SVG_COLOR_STEP, _Exporter, export_svg_bytes
from chareditor.core.svg.importer import import_svg_bytes
from chareditor.export.sprites import ExportOptions, export_animations
from chareditor.render.offscreen import render_to_image
from chareditor.ui import main_window as main_window_module
from chareditor.ui.main_window import MainWindow
from chareditor.ui.motion_dialog import MotionDialog


@pytest.fixture
def window(qtbot) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1200, 800)
    win.show()
    layer = win.session.document.layers()[0]
    rect = Rect(id="r", x=100, y=100, width=200, height=100, style=Style(fill=Color(255, 0, 0)))
    win.session.execute(InsertNode(layer.id, 0, rect, "add"))
    return win


@pytest.fixture
def animated(window) -> MainWindow:
    session = window.session
    session.execute(add_animation(session.document, Animation(id="a", name="walk", length=12)))
    session.rig.set_animation("a")
    return window


def answering(monkeypatch, set_up=lambda _dialog: None, accept=True) -> None:
    """The dialog answers by itself, after ``set_up`` chooses in its real controls."""

    def run(dialog: MotionDialog) -> int:
        set_up(dialog)
        return QDialog.DialogCode.Accepted if accept else QDialog.DialogCode.Rejected

    monkeypatch.setattr(MotionDialog, "exec", run)
    assert main_window_module.MotionDialog is MotionDialog


def test_it_needs_an_animation_and_a_target(window, animated, monkeypatch):
    answering(monkeypatch)
    animated.session.rig.set_animation(None)
    animated.acts.generate_motion.trigger()
    assert "animation" in animated.statusBar().currentMessage()
    animated.session.rig.set_animation("a")
    animated.acts.generate_motion.trigger()
    assert "Select" in animated.statusBar().currentMessage()
    assert not animated.session.document.animations[0].mesh_tracks


def test_it_gives_an_object_a_mesh_and_keys_it_as_one_undo_step(animated, monkeypatch):
    def choose(dialog):
        dialog.kind.setCurrentIndex(dialog.kind.findData("wave"))
        dialog.amplitude.setValue(15)
        dialog.pinned.setChecked(True)
        dialog.every.setValue(3)

    answering(monkeypatch, choose)
    session = animated.session
    session.selection.set(["r"])
    animated.acts.generate_motion.trigger()
    doc = session.document
    assert isinstance(doc.get("r").mesh, PointMesh)
    assert [k.frame for k in doc.animations[0].mesh_tracks["r"]] == [0, 3, 6, 9]
    assert session.rig.pose_mode  # so it shows
    assert session.selection.ids == ["r"]  # ready for another on top
    session.history.undo()
    assert doc.get("r").mesh is None
    assert not doc.animations[0].mesh_tracks


def test_cancelling_changes_nothing(animated, monkeypatch):
    answering(monkeypatch, accept=False)
    animated.session.selection.set(["r"])
    animated.acts.generate_motion.trigger()
    assert animated.session.document.get("r").mesh is None


def test_a_grid_mesh_is_kept_and_used(animated, monkeypatch):
    answering(monkeypatch)
    session = animated.session
    session.execute(create_mesh(session.document, "r", 2, 2))
    mesh = session.document.get("r").mesh
    session.selection.set(["r"])
    animated.acts.generate_motion.trigger()
    assert session.document.get("r").mesh is mesh
    assert len(session.document.animations[0].mesh_tracks["r"][0].offsets) == 9


def test_with_a_bone_selected_it_keys_the_bone_and_offers_what_a_bone_can_do(animated, monkeypatch):
    seen = []

    def choose(dialog):
        seen.extend(dialog.kind.itemData(i) for i in range(dialog.kind.count()))
        dialog.kind.setCurrentIndex(dialog.kind.findData("sway"))
        dialog.amplitude.setValue(30)
        dialog.every.setValue(3)
        seen.append(dialog.amplitude.suffix())

    answering(monkeypatch, choose)
    session = animated.session
    session.execute(add_skeleton(session.document, Skeleton(id="s", bones=(Bone(id="b"),))))
    session.selection.clear()
    session.rig.select_bone("b")
    animated.acts.generate_motion.trigger()
    assert seen == ["float", "pulse", "sway", "°"]
    assert session.document.animations[0].bone_offset_at("b", 3).rotation == pytest.approx(30)


def test_the_dialog_shows_only_what_the_motion_uses(qtbot):
    dialog = MotionDialog("box", 12)
    qtbot.addWidget(dialog)
    dialog.show()
    assert dialog.waves.isVisible() and dialog.pinned.isVisible() and dialog.angle.isVisible()
    dialog.kind.setCurrentIndex(dialog.kind.findData("float"))
    assert not dialog.waves.isVisible() and not dialog.pinned.isVisible()
    dialog.kind.setCurrentIndex(dialog.kind.findData("pulse"))
    assert not dialog.angle.isVisible()
    dialog.kind.setCurrentIndex(dialog.kind.findData("sway"))
    assert dialog.angle.isVisible()
    assert dialog.angle.value() == 0  # grass swings sideways
    assert dialog.last.value() == 11
    assert dialog.motion().kind == "sway"


def test_close_checkbox(animated):
    panel = animated.timeline_panel
    panel.close_loop.setChecked(True)
    assert animated.session.document.animations[0].close_loop
    animated.session.history.undo()
    assert not animated.session.document.animations[0].close_loop
    assert not panel.close_loop.isChecked()
    panel.loop.setChecked(False)
    assert not panel.close_loop.isEnabled()


# --- AI tools ---------------------------------------------------------------------------


@pytest.fixture
def api() -> EditorApi:
    editor = EditorApi()
    editor.new_project(200, 200)
    editor.create_rect(50, 50, 100, 100, name="box", style={"fill": "#ff0000", "stroke": "none"})
    editor.create_animation("wave", fps=10, length=8)
    return editor


def test_ai_generates_a_motion_on_an_object(api):
    result = api.generate_motion("wave", ["box"], "float", amount=20, every=2)
    assert result["keyed"]["box"] == [0, 2, 4, 6]
    assert api.get_node("box")["mesh"]["kind"] == "contour"
    assert api.doc.animations[0].close_loop
    assert api.undo() is not None
    assert api.doc.animations[0].mesh_tracks == {}
    assert api.get_node("box").get("mesh") is None


def test_ai_layers_motions_and_generates_on_bones(api):
    api.generate_motion("wave", ["box"], "float", amount=20, every=2)
    api.generate_motion("wave", ["box"], "wave", amount=5, every=2, add=True)
    key = api.doc.animations[0].mesh_tracks[api.node("box").id][1]
    assert len({o.y for o in key.offsets}) > 1
    api.create_skeleton("rig")
    api.add_bone("arm", start=[10, 10], end=[30, 10])
    result = api.generate_motion("wave", ["arm"], "sway", amount=15)
    assert result["keyed"]["arm"] == [0, 2, 4, 6]


def test_ai_is_told_what_is_wrong_with_a_motion(api):
    with pytest.raises(ValueError, match="wave"):
        api.generate_motion("wave", ["box"], "bounce")
    with pytest.raises(ApiError, match="every"):
        api.generate_motion("wave", ["box"], "float", every=0)
    api.create_skeleton("rig")
    api.add_bone("arm", start=[10, 10], end=[30, 10])
    with pytest.raises(ValueError, match="bone"):
        api.generate_motion("wave", ["arm"], "wave")


def test_ai_closes_a_loop(api):
    assert not api.doc.animations[0].close_loop
    api.edit_animation("wave", close_loop=True)
    assert api.doc.animations[0].close_loop
    api.create_animation("other", close_loop=True)
    assert api.doc.animations[1].close_loop


def test_ai_relative_keys_go_on_top_of_what_shows(api):
    api.generate_motion("wave", ["box"], "float", amount=20, every=1)
    node = api.node("box")
    before = api.doc.animations[0].mesh_at(2)[node.id]
    index = 3
    api.key_mesh("wave", 2, "box", [{"index": index, "x": 7, "y": 0}], relative=True)
    after = api.doc.animations[0].mesh_at(2)[node.id]
    assert after[index].x == pytest.approx(before[index].x + 7)
    assert after[index].y == pytest.approx(before[index].y)
    assert after[0] == before[0]  # the others stay as shown


def test_ai_plain_keys_still_send_points_left_out_home(api):
    api.create_contour_mesh("box", 4)
    api.key_mesh("wave", 2, "box", [{"index": 0, "x": 7, "y": 0}])
    offsets = api.doc.animations[0].mesh_at(2)[api.node("box").id]
    assert offsets[1] == Point(0, 0)


def test_generated_motion_shows_in_renders(api):
    api.generate_motion("wave", ["box"], "float", amount=30, every=2)
    display = api._export_display("wave", 2)
    moved = render_to_image(api.doc, 1.0, display)
    assert moved.pixelColor(100, 165).alpha() > 128  # moved down, past where it ended
    assert render_to_image(api.doc).pixelColor(100, 165).alpha() == 0  # the art did not


# --- inspecting exports -----------------------------------------------------------------


@pytest.fixture
def gif(api, tmp_path):
    api.generate_motion("wave", ["box"], "float", amount=20, every=1)
    written = api.export_sprites(
        str(tmp_path), "x", "gif", ["wave"], frame_count=4, fit_content=False
    )["written"]
    return written[0]


def test_inspect_says_what_a_gif_holds(api, gif):
    info = api.inspect_image(gif)
    assert info["format"] == "GIF"
    assert info["frames"] == 4
    assert info["loops"] is True
    assert info["has_transparency"] is True
    assert info["durations_ms"] == [200, 200, 200, 200]
    assert info["total_ms"] == 800  # the 8 frames at 10 fps it came from


@pytest.mark.parametrize(("name", "fmt"), [("webp", "WEBP"), ("apng", "PNG")])
def test_inspect_reads_the_other_animated_formats(api, tmp_path, name, fmt):
    api.generate_motion("wave", ["box"], "float", amount=20, every=1)
    path = api.export_sprites(str(tmp_path), "x", name, ["wave"])["written"][0]
    info = api.inspect_image(path)
    assert info["format"] == fmt
    assert info["frames"] == 8
    assert info["durations_ms"] == [100] * 8
    assert info["loops"] is True
    assert info["has_transparency"] is True


def test_inspect_knows_when_it_plays_once(api, tmp_path):
    api.edit_animation("wave", loop=False)
    api.generate_motion("wave", ["box"], "float", amount=20, every=1)
    for name in ("gif", "apng", "webp"):
        path = api.export_sprites(str(tmp_path), name, name, ["wave"])["written"][0]
        assert api.inspect_image(path)["loops"] is False, name


def test_inspect_a_still_image(api, tmp_path):
    path = api.export_png(str(tmp_path / "x.png"))["written"][0]
    info = api.inspect_image(path)
    assert info["frames"] == 1
    assert "loops" not in info


def test_view_shows_the_frames_on_grey(api, gif):
    image = api.view_image(gif, columns=4)
    picture = QImage.fromData(image.data)
    assert (picture.width(), picture.height()) == (image.width, image.height)
    assert image.width > image.height  # four in a row
    # A see-through corner shows the grey; the art shows red.
    assert picture.pixelColor(30, 30).red() == 216
    cell = (image.width - 6) // 4
    assert picture.pixelColor(cell // 2, image.height // 2).red() > 200
    assert picture.pixelColor(cell // 2, image.height // 2).green() < 60


def test_view_shows_each_frame_it_is_asked_for(api, gif):
    """Side by side, the second cell holds the second frame: the float took the art 20 lower."""
    strip = QImage.fromData(api.view_image(gif, frames=[0, 1], columns=2).data)
    assert strip.pixelColor(100, 160).red() == 216  # first cell: below the art, grey
    second = strip.pixelColor(202 + 100, 160)
    assert second.red() > 200 and second.green() < 60  # second cell: the art reaches here


def test_a_gif_keeps_the_duration_though_it_counts_in_hundredths(api, tmp_path):
    api.create_animation("two", fps=12, length=24)
    api.create_rect(0, 0, 9, 9, name="dot", style={"fill": "#000000", "stroke": "none"})
    api.generate_motion("two", ["dot"], "float", amount=40, every=1)
    path = api.export_sprites(str(tmp_path), "x", "gif", ["two"], frame_count=12)["written"][0]
    info = api.inspect_image(path)
    assert info["total_ms"] == 2000  # 12 x 166.7 ms, in delays of 160 and 170
    assert set(info["durations_ms"]) == {160, 170}


def test_get_animation_can_narrow_down(api):
    api.generate_motion("wave", ["box"], "float", amount=20, every=2)
    node_id = api.node("box").id
    whole = api.get_animation("wave")
    assert whole["close_loop"] is True
    assert [k["frame"] for k in whole["tracks"]["mesh"][node_id]["keys"]] == [0, 2, 4, 6]
    one = api.get_animation("wave", track="box", frame=2)
    assert [k["frame"] for k in one["tracks"]["mesh"][node_id]["keys"]] == [2]
    assert api.get_animation("wave", frame=3)["tracks"] == {}
    with pytest.raises(ApiError, match="nope"):
        api.get_animation("wave", track="nope")
    assert api.get_summary()["animations"][0]["close_loop"] is True


def test_a_mesh_key_can_be_deleted(api):
    api.generate_motion("wave", ["box"], "float", amount=20, every=2)
    api.delete_key("wave", "mesh", "box", 2)
    frames = [k.frame for k in api.doc.animations[0].mesh_tracks[api.node("box").id]]
    assert frames == [0, 4, 6]


def test_svg_of_some_objects_fits_them_as_a_png_does(api, tmp_path):
    api.create_rect(10, 10, 20, 30, name="small", style={"fill": "#000000", "stroke": "none"})
    api.export_svg(str(tmp_path / "x.svg"), only=["small"])
    text = (tmp_path / "x.svg").read_text(encoding="utf-8")
    assert 'viewBox="10 10 20 30"' in text
    api.export_svg(str(tmp_path / "y.svg"), only=["small"], region=[0, 0, 50, 50])
    assert 'viewBox="0 0 50 50"' in (tmp_path / "y.svg").read_text(encoding="utf-8")


def test_view_can_choose_frames_and_a_size(api, gif):
    assert api.view_image(gif, frames=[1], max_size=20).width <= 20
    with pytest.raises(ApiError, match="No frames"):
        api.view_image(gif, frames=[99])
    with pytest.raises(ApiError, match="at least one"):
        api.view_image(gif, frames=[])
    with pytest.raises(ApiError, match="max_size"):
        api.view_image(gif, max_size=0)


def test_view_samples_a_long_animation_with_both_ends(api, tmp_path):
    api.create_animation("long", fps=10, length=40)
    path = api.export_sprites(str(tmp_path), "l", "webp", ["long"], fit_content=False)["written"][0]
    assert api.inspect_image(path)["frames"] in (1, 40)  # still frames may merge
    Image.new("RGBA", (10, 10)).save(tmp_path / "a.gif")
    assert api.view_image(str(tmp_path / "a.gif")).width > 0


def test_a_file_that_is_no_image_is_explained(api, tmp_path):
    (tmp_path / "x.png").write_text("nope", encoding="utf-8")
    with pytest.raises(ApiError, match="Could not read"):
        api.inspect_image(str(tmp_path / "x.png"))
    with pytest.raises(ApiError, match="Could not read"):
        api.view_image(str(tmp_path / "missing.gif"))


def test_command_line_inspects(api, gif, capsys):
    assert cli_main(["inspect", gif]) == 0
    assert '"frames": 4' in capsys.readouterr().out
    assert cli_main(["inspect", gif + ".nope"]) != 0


# --- a smaller SVG ----------------------------------------------------------------------


def bent_scene() -> Document:
    doc = Document.new(300, 300)
    stops = (GradientStop(0, Color(255, 0, 0)), GradientStop(1, Color(0, 0, 255)))
    layer = doc.layers()[0]
    linear = LinearGradient(stops=stops, x1=0, y1=0, x2=140, y2=0)
    radial = RadialGradient(stops=stops, cx=220, cy=220, r=70, fx=220, fy=220)
    layer.append(
        Rect(id="a", x=0, y=0, width=140, height=140, style=Style(fill=linear, stroke=None))
    )
    layer.append(
        Rect(id="b", x=150, y=150, width=140, height=140, style=Style(fill=radial, stroke=None))
    )
    history = History(doc)
    for node_id in ("a", "b"):
        history.execute(create_mesh(doc, node_id, 3, 3))
        history.execute(set_mesh_offsets(doc, node_id, (Point(3, 2),) * 16))
    return doc


def test_a_bent_gradient_stays_small_in_svg():
    size = len(export_svg_bytes(bent_scene()))
    assert size < 2 * 120_000  # two shapes, one of them the radial kind that costs most


def test_the_smaller_svg_still_has_the_right_colours():
    doc = bent_scene()
    shown = render_to_image(doc)
    loaded = render_to_image(import_svg_bytes(export_svg_bytes(doc)).document)
    for x, y in ((20, 70), (70, 70), (130, 70), (223, 222), (260, 222), (180, 200)):
        a, b = shown.pixelColor(x, y), loaded.pixelColor(x, y)
        assert abs(a.red() - b.red()) <= 25 and abs(a.blue() - b.blue()) <= 25, (x, y)


def test_no_lines_show_between_bands_where_crisp_edges_are_not_honoured():
    """Our own importer ignores crispEdges, as other programs may. A hairline between bands
    would show the white behind them."""
    doc = bent_scene()
    loaded = render_to_image(import_svg_bytes(export_svg_bytes(doc)).document, 3.0)
    shown = render_to_image(doc, 3.0)
    worst = 0
    for y in range(30, 400, 2):
        for x in range(30, 400, 2):
            a, b = shown.pixelColor(x, y), loaded.pixelColor(x, y)
            if a.alpha() == 255:
                assert b.alpha() >= 250, (x, y)
                worst = max(worst, abs(a.green() - b.green()))
    assert worst <= 16


def test_bands_are_written_where_they_are():
    """Each point is written from the one before: added up, they must land on the real places,
    with no drift along the outline."""
    doc = bent_scene()
    bands = bent_bands(doc.get("a"), doc.get("a").style.fill, step=SVG_COLOR_STEP)
    polygon = bands.polygons(3)[0]
    d = _Exporter(doc, None, False)._polygon(polygon)
    start, rest = d[1:].split("l")
    x, y = (float(v) for v in start.split(","))
    places = [(x, y)]
    for step in rest.rstrip("z ").split():
        dx, dy = (float(v) for v in step.split(","))
        x, y = x + dx, y + dy
        places.append((x, y))
    assert len(places) == len(polygon)
    for (px, py), point in zip(places, polygon, strict=True):
        assert px == pytest.approx(point.x, abs=0.006)
        assert py == pytest.approx(point.y, abs=0.006)


def test_see_through_bands_do_not_overlap():
    doc = bent_scene()
    stops = (GradientStop(0, Color(255, 0, 0, 100)), GradientStop(1, Color(0, 0, 255, 100)))
    doc.get("a").style = Style(
        fill=LinearGradient(stops=stops, x1=0, y1=0, x2=140, y2=0), stroke=None
    )
    text = export_svg_bytes(doc).decode()
    part = text[text.index('<g clip-path="url(#a-fill)"') :].split("</g>")[0]
    assert "fill-opacity" in part and "stroke" not in part


def test_export_formats_unaffected_by_the_coarser_svg(tmp_path):
    doc = bent_scene()
    doc.animations = [Animation(id="a", name="A", length=2)]
    written = export_animations(
        doc, doc.animations, tmp_path, "x", ExportOptions(format="svg", fit_content=False)
    )
    assert len(written) == 2
