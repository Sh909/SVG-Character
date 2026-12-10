"""Bugs found by manual and random testing of the running app (2026-11-06)."""

import json

import anyio
import pytest
from mcp.client import Client
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QTabBar

from chareditor.api import ApiError, EditorApi
from chareditor.cli.main import main as cli_main
from chareditor.core.commands.path_cmds import bucket_region, stroke_to_path_nodes
from chareditor.core.elements import node_bbox
from chareditor.core.geometry.transform import Point
from chareditor.core.project import serializer
from chareditor.core.project.serializer import FORMAT_NAME, FORMAT_VERSION
from chareditor.export.sprites import ExportOptions, export_animations
from chareditor.mcp_server.server import build_server
from chareditor.render.offscreen import ImageTooBigError
from chareditor.ui.main_window import MainWindow
from chareditor.ui.panels.timeline_panel import MIN_VISIBLE_ROWS, ROW_HEIGHT


@pytest.fixture
def api() -> EditorApi:
    editor = EditorApi()
    editor.new_project(300, 300)
    return editor


@pytest.fixture
def rigged(api) -> EditorApi:
    api.create_skeleton("S")
    api.add_bone("b", start=[0, 0], end=[9, 0])
    api.create_animation("a", length=5)
    return api


@pytest.fixture
def window(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    return win


@pytest.fixture
def critical(monkeypatch) -> list[str]:
    """The texts of the error boxes shown."""
    shown: list[str] = []
    monkeypatch.setattr(QMessageBox, "critical", lambda _w, _t, text: shown.append(text))
    return shown


# --- circles from skia ----------------------------------------------------------------


def test_paint_bucket_works_with_a_circle_elsewhere(api):
    api.create_rect(50, 50, 100, 100, name="box", style={"fill": "none"})
    api.create_ellipse(250, 250, 25, 25, name="circle")
    box = bucket_region(api.doc, Point(100, 100)).bbox()
    assert box.x == pytest.approx(50, abs=1)
    assert box.width == pytest.approx(100, abs=2)


def test_paint_bucket_fills_a_circle(api):
    api.create_ellipse(100, 100, 25, 25, name="circle")
    box = bucket_region(api.doc, Point(100, 100)).bbox()
    assert box.width == pytest.approx(50, abs=2)
    assert box.height == pytest.approx(50, abs=2)


def test_stroke_to_path_of_a_circle_keeps_its_shape(api):
    api.create_ellipse(100, 100, 25, 25, name="circle", style={"stroke_width": 2})
    cmd, ids = stroke_to_path_nodes(api.doc, api.node_ids(["circle"]))
    api.execute(cmd)
    group = api.doc.get(ids[-1])  # the fill and, on top, the outlined stroke
    outline = group.children[-1]
    box = node_bbox(outline)
    assert box.x == pytest.approx(74, abs=0.2)
    assert box.width == pytest.approx(52, abs=0.4)
    assert all(s.closed for s in outline.data.subpaths)
    assert len(outline.data.subpaths) == 2  # outer and inner edge
    api.undo()
    assert api.get_node("circle")


# --- files that are not projects --------------------------------------------------------


def _project(document: dict) -> str:
    return json.dumps({"format": FORMAT_NAME, "format_version": FORMAT_VERSION,
                       "document": document})  # fmt: skip


def _with_rect(**fields) -> str:
    rect = {"type": "rect", "id": "r", "width": 10, "height": 10} | fields
    layer = {"type": "layer", "id": "l", "children": [rect]}
    return _project({"type": "document", "id": "document", "children": [layer]})


@pytest.mark.parametrize(
    "content",
    [
        bytes(range(256)),
        b"[1, 2, 3]",
        b'"text"',
        b"",
        _project({"children": [{}]}).encode(),
        _project([1]).encode(),
        _with_rect(x="wide").encode(),
        _with_rect(x=float("nan")).encode(),
        _with_rect(transform="identity").encode(),
    ],
    ids=[
        "binary",
        "list",
        "string",
        "empty",
        "no type",
        "list doc",
        "text x",
        "nan x",
        "transform",
    ],
)
class TestBadProjects:
    def test_the_app_shows_a_message_and_keeps_its_document(
        self, window, critical, tmp_path, content
    ):
        path = tmp_path / "bad.chrproj"
        path.write_bytes(content)
        before = window.session.document
        window.open_path(path)
        assert len(critical) == 1 and path.name in critical[0]
        assert window.session.document is before

    def test_the_api_gives_a_clean_error(self, api, tmp_path, content):
        path = tmp_path / "bad.chrproj"
        path.write_bytes(content)
        with pytest.raises(ApiError, match="Cannot open"):
            api.open_project(str(path))

    def test_the_cli_exits_with_a_message(self, tmp_path, capsys, content):
        path = tmp_path / "bad.chrproj"
        path.write_bytes(content)
        assert cli_main(["info", str(path)]) == 1
        assert capsys.readouterr().err.startswith("chareditor-cli: ")


def test_a_numeric_name_in_a_file_opens_as_text(window, critical, tmp_path):
    path = tmp_path / "numeric.chrproj"
    path.write_text(_with_rect(name=123))
    window.open_path(path)
    assert not critical
    assert window.session.document.get("r").name == "123"


def test_good_projects_still_round_trip(api, tmp_path):
    api.create_text("Hola", 1.5, 2.5, name="t")
    api.create_ellipse(5, 5, 2, 2, name="e")
    path = tmp_path / "ok.chrproj"
    api.save_project(str(path))
    before = serializer.document_to_dict(api.doc)
    assert serializer.document_to_dict(serializer.load(path)) == before


# --- pose tool and pose mode ------------------------------------------------------------


def test_opening_a_file_leaves_no_pose_tool_in_edit_mode(window, tmp_path):
    source = EditorApi()
    source.new_project(100, 100)
    path = tmp_path / "scene.chrproj"
    source.save_project(str(path))
    window.set_tool("pose")
    window.open_path(path)
    assert not window.session.rig.pose_mode
    assert window.view.tool.name == "select"
    assert window.toolbox.actions_by_name["select"].isChecked()


def test_new_document_leaves_no_pose_tool(window):
    window.set_tool("pose")
    window.session.new_document()
    assert window.view.tool.name == "select"


def test_leaving_pose_mode_from_outside_changes_the_tool(window):
    window.set_tool("pose")
    window.session.rig.set_pose_mode(False)
    assert window.view.tool.name == "select"


def test_changing_from_the_pose_tool_goes_where_it_was_asked(window):
    window.set_tool("pose")
    window.set_tool("rect")
    assert window.view.tool.name == "rect"
    assert window.toolbox.actions_by_name["rect"].isChecked()
    assert not window.session.rig.pose_mode


def test_pose_mode_tools_stay_when_entering_and_leaving(window):
    window.set_tool("pose")
    assert window.session.rig.pose_mode
    window.set_tool("zoom")
    assert window.view.tool.name == "zoom" and window.session.rig.pose_mode
    window.session.rig.set_pose_mode(False)
    assert window.view.tool.name == "zoom"
    window.session.rig.set_pose_mode(True)
    assert window.view.tool.name == "zoom"


def test_the_pose_menu_still_works_both_ways(window):
    window.acts.pose_mode.setChecked(True)
    assert window.view.tool.name == "pose" and window.session.rig.pose_mode
    window.acts.pose_mode.setChecked(False)
    assert window.view.tool.name == "select" and not window.session.rig.pose_mode


# --- window layout ----------------------------------------------------------------------


def test_the_window_fits_a_laptop_screen(window):
    assert window.minimumSizeHint().width() <= 1280
    assert window.minimumSizeHint().height() <= 720


def test_the_timeline_shows_several_rows(window):
    assert window.timeline_panel.scroll.minimumHeight() >= MIN_VISIBLE_ROWS * ROW_HEIGHT


def test_opening_every_panel_from_the_menu_keeps_the_canvas(qtbot, window):
    window.resize(1280, 800)
    window.show()
    qtbot.waitExposed(window)
    before = window.view.width()
    for show in (window.show_objects, window.show_align, window.show_transform,
                 window.show_document, window.show_bones_panel, window.show_preferences,
                 window.show_text_font, window.show_fill_stroke):  # fmt: skip
        show()
        qtbot.wait(20)
    # The Text and Font panel asks for a little more than the others.
    assert window.view.width() >= before - 120
    assert window.fill_stroke_dock.width() < window.width() / 2
    assert window.minimumSizeHint().height() <= 720  # the panels scroll instead


@pytest.mark.parametrize("height", [800, 720, 640, 500])
def test_every_tool_stays_reachable_in_a_short_window(qtbot, window, height):
    window.resize(1000, height)
    window.show()
    qtbot.waitExposed(window)
    qtbot.wait(30)
    box = window.toolbox
    for _group, button in box._buttons:
        assert button.geometry().bottom() < box.height()
        assert button.geometry().right() < box.width()


def test_tool_box_uses_one_column_when_it_fits(qtbot):
    from chareditor.ui.toolbar import TOOL_BUTTON_SIZE

    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1000, 1400)
    win.show()
    qtbot.waitExposed(win)
    qtbot.wait(30)
    assert win.toolbox.height() < 1400
    columns = {button.x() for _g, button in win.toolbox._buttons}
    needed = win.toolbox._positions(1)[1]
    assert (len(columns) == 1) == (needed <= win.toolbox.height())
    assert win.toolbox.width() >= len(columns) * TOOL_BUTTON_SIZE


def test_dock_tabs_keep_their_titles(qtbot, window):
    window.resize(1000, 700)
    window.show()
    qtbot.waitExposed(window)
    for show in (window.show_objects, window.show_align, window.show_preferences):
        show()
    bars = window.findChildren(QTabBar)
    assert bars
    assert all(bar.elideMode() == Qt.TextElideMode.ElideNone for bar in bars)


def test_frames_is_singular_for_one(window):
    panel = window.timeline_panel
    panel.length.setValue(1)
    assert panel.length.text() == "1 frame"
    panel.length.setValue(2)
    assert panel.length.text() == "2 frames"
    panel.length.setValue(1)
    assert panel.length.text() == "1 frame"


def test_the_title_gives_no_qt_warning_and_marks_changes(window, qtlog):
    EditorApi(window.session).create_rect(0, 0, 5, 5)
    assert "*" in window.windowTitle()
    assert not [r for r in qtlog.records if "setWindowModified" in r.message]


# --- AI tools: values -------------------------------------------------------------------


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
class TestNonFiniteNumbers:
    def test_shapes(self, api, value):
        with pytest.raises(ApiError, match="finite"):
            api.create_rect(value, 0, 10, 10)
        assert api.get_summary()["nodes"][0]["children"] == []

    def test_page_size(self, api, value):
        with pytest.raises(ApiError, match="finite"):
            api.new_project(value, 100)

    def test_nested_in_keys_and_styles(self, rigged, value):
        with pytest.raises(ApiError, match="finite"):
            rigged.key_bones("a", 1, {"b": {"rotation": value}})
        with pytest.raises(ApiError, match="finite"):
            rigged.set_pose({"b": {"x": value}})
        with pytest.raises(ApiError, match="finite"):
            rigged.create_polygon([[0, 0], [value, 0], [0, 1]])

    def test_inside_a_batch(self, api, value):
        call = {"tool": "create_rect", "args": {"x": value, "y": 0, "width": 1, "height": 1}}
        with pytest.raises(ApiError, match="finite"):
            api.batch([call])


@pytest.mark.parametrize(
    "scale", [1000.0, 1e9, 1e300], ids=["too many pixels", "huge", "beyond any integer"]
)
def test_export_png_explains_a_scale_that_is_too_big(api, tmp_path, scale):
    with pytest.raises(ApiError, match="too big"):
        api.export_png(str(tmp_path / "a.png"), scale=scale)
    assert cli_main(["render", _saved(api, tmp_path), "-o", str(tmp_path / "a.png"),
                     "--scale", str(scale)]) == 1  # fmt: skip


def _saved(api, tmp_path) -> str:
    path = tmp_path / "s.chrproj"
    api.save_project(str(path), overwrite=True)
    return str(path)


def test_export_sprites_explains_a_scale_that_is_too_big(rigged, tmp_path):
    rigged.create_rect(0, 0, 100, 100)
    options = ExportOptions(format="png", scale=1000.0, fit_content=False)
    with pytest.raises(ImageTooBigError):
        export_animations(rigged.doc, list(rigged.doc.animations), tmp_path, "x", options)


# --- AI tools: types inside a batch ----------------------------------------------------


@pytest.mark.parametrize(
    ("tool", "args", "where"),
    [
        ("key_bones", {"animation": "a", "frame": 2.5, "bones": {"b": {}}}, "frame"),
        ("create_rect", {"x": 0, "y": 0, "width": 5, "height": 5, "name": 123}, "name"),
        ("set_pose", {"bones": {"b": {"rotaton": 30}}}, "rotaton"),
        ("create_rect", {"x": 0, "y": 0, "width": 5, "height": 5, "style": {"glow": 1}}, "glow"),
        ("delete", {"refs": [1]}, "refs"),
    ],
)
def test_batch_checks_argument_types(rigged, tool, args, where):
    with pytest.raises(ApiError, match=where):
        rigged.batch([{"tool": tool, "args": args}])
    assert rigged.get_summary()["nodes"][0]["children"] == []
    assert rigged.get_animation("a")["tracks"] == {}


def test_batch_still_accepts_whole_numbers_as_floats(api):
    api.batch([{"tool": "create_rect", "args": {"x": 1, "y": 2, "width": 3, "height": 4}}])
    assert api.get_summary()["nodes"][0]["children"][0]["bbox"] == [1, 2, 3, 4]


def test_a_misspelt_field_is_an_error_for_mcp_clients_too(rigged):
    """Without this a typo in a key would silently key the rest pose."""
    errors = []

    async def run() -> None:
        async with Client(build_server(rigged)) as client:
            for tool, args in (
                ("key_bones", {"animation": "a", "frame": 1, "bones": {"b": {"rotaton": 30}}}),
                ("set_style", {"refs": ["b"], "style": {"glow": 1}}),
            ):
                result = await client.call_tool(tool, args)
                errors.append((result.is_error, result.content[0].text))

    anyio.run(run)
    assert errors[0][0] and "rotaton" in errors[0][1]
    assert errors[1][0] and "glow" in errors[1][1]
    assert rigged.get_animation("a")["tracks"] == {}
