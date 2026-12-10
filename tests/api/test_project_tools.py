import pytest
from PySide6.QtGui import QImage

from chareditor.api import ApiError, EditorApi
from chareditor.api.editor import _NOT_IN_BATCH
from chareditor.core.project import serializer


def image(png) -> QImage:
    result = QImage()
    assert result.loadFromData(png.data, "PNG")
    return result


def test_refs_take_ids_or_unique_names(api):
    rect = api.create_rect(0, 0, 10, 10, name="box")
    assert api.get_node("box")["id"] == rect["id"]
    assert api.get_node(rect["id"])["name"] == "box"


def test_ambiguous_name_lists_the_ids(api):
    first = api.create_rect(0, 0, 10, 10, name="box")
    second = api.create_rect(0, 0, 10, 10, name="box")
    with pytest.raises(ApiError) as error:
        api.get_node("box")
    assert first["id"] in str(error.value) and second["id"] in str(error.value)


def test_unknown_ref_is_an_error(api):
    with pytest.raises(ApiError, match="No object"):
        api.get_node("ghost")


def test_every_tool_is_documented():
    for name in EditorApi.tool_names():
        assert getattr(EditorApi, name).__doc__, name
    assert set(EditorApi.tool_names()) >= _NOT_IN_BATCH


def test_save_and_reopen(api, tmp_path):
    api.create_rect(1, 2, 3, 4, name="box")
    target = tmp_path / "sub" / "hero.chrproj"
    assert api.save_project(str(target))["modified"] is False
    assert target.is_file()
    other = EditorApi()
    other.open_project(str(target))
    assert other.get_node("box")["geometry"]["width"] == 3


def test_save_needs_a_path_and_the_extension(api, tmp_path):
    with pytest.raises(ApiError, match="no file yet"):
        api.save_project()
    with pytest.raises(ApiError, match="chrproj"):
        api.save_project(str(tmp_path / "hero.svg"))


def test_save_does_not_replace_other_files_unless_told(api, tmp_path):
    other = tmp_path / "other.chrproj"
    other.write_text("precious")
    with pytest.raises(ApiError, match="overwrite"):
        api.save_project(str(other))
    assert other.read_text() == "precious"
    api.save_project(str(other), overwrite=True)
    assert other.read_text() != "precious"
    api.save_project()  # its own file needs no permission


@pytest.mark.parametrize("drop", ["new", "open"])
def test_unsaved_changes_are_not_dropped_unless_told(api, tmp_path, drop):
    path = tmp_path / "a.chrproj"
    serializer.save(api.doc, path)
    api.create_rect(0, 0, 10, 10, name="box")

    def call(**kwargs):
        return api.new_project(**kwargs) if drop == "new" else api.open_project(str(path), **kwargs)

    with pytest.raises(ApiError, match="unsaved"):
        call()
    assert api.get_node("box")
    call(discard_changes=True)
    with pytest.raises(ApiError):
        api.get_node("box")


def test_open_reports_missing_and_bad_files(api, tmp_path):
    with pytest.raises(ApiError, match="No file"):
        api.open_project(str(tmp_path / "nope.chrproj"))
    bad = tmp_path / "bad.chrproj"
    bad.write_text("{not json")
    with pytest.raises(ApiError, match="Cannot open"):
        api.open_project(str(bad))


def test_open_svg_returns_warnings(api, tmp_path):
    svg = tmp_path / "a.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
        '<rect id="r" width="5" height="5"/><image href="x.png"/></svg>'
    )
    result = api.open_project(str(svg))
    assert result["warnings"]
    assert result["path"] is None


def test_undo_redo(api):
    api.create_rect(0, 0, 10, 10, name="box")
    assert api.undo()["can_redo"]
    with pytest.raises(ApiError):
        api.get_node("box")
    api.redo()
    assert api.get_node("box")
    api.undo()
    with pytest.raises(ApiError, match="Nothing to undo"):
        api.undo()


def test_summary_tree(rigged):
    summary = rigged.get_summary()
    layer = summary["nodes"][0]
    assert layer["type"] == "layer"
    art = {c["name"]: c for c in layer["children"]}
    assert art["upper_art"]["bbox"] == [50, 95, 50, 10]
    assert art["upper_art"]["bone"] == "upper"
    assert art["upper_art"]["fill"].startswith("#")
    bones = {b["name"]: b for b in summary["skeletons"][0]["bones"]}
    assert bones["fore"]["start"] == [100, 100]
    assert bones["fore"]["end"] == [150, 100]
    assert bones["fore"]["parent"] == bones["upper"]["id"]
    assert bones["fore"]["bound"] == [art["fore_art"]["id"]]


def test_summary_outline_is_smaller(rigged):
    outline = rigged.get_summary("outline")
    assert "fill" not in outline["nodes"][0]["children"][0]
    assert "start" not in outline["skeletons"][0]["bones"][0]
    with pytest.raises(ApiError):
        rigged.get_summary("everything")


def test_summary_forgets_deleted_objects_bound(rigged):
    rigged.delete(["fore_art"])
    bones = {b["name"]: b for b in rigged.get_summary()["skeletons"][0]["bones"]}
    assert bones["fore"]["bound"] == []


def test_preview_size_and_background(api):
    api.create_rect(0, 0, 100, 100, style={"fill": "#ff0000", "stroke": "none"})
    png = api.render_preview(max_size=400)
    assert (png.width, png.height) == (400, 400)
    picture = image(png)
    assert picture.pixelColor(100, 100).red() == 255
    assert picture.pixelColor(300, 300).alpha() == 255  # background, not transparent
    with pytest.raises(ApiError):
        api.render_preview(max_size=5000)


def test_preview_region_keeps_its_aspect(api):
    png = api.render_preview(region=[0, 0, 100, 50], max_size=200)
    assert (png.width, png.height) == (200, 100)


def test_preview_shows_the_pose_and_the_animation(rigged):
    rigged.set_node("upper_art", visible=True)
    at_rest = image(rigged.render_preview(max_size=200))
    rigged.set_pose({"upper": {"rotation": 90}})
    posed = image(rigged.render_preview(max_size=200))
    assert posed != at_rest
    rigged.reset_pose()
    rigged.create_animation("wave", length=10)
    rigged.key_bones("wave", 5, {"upper": {"rotation": 90}})
    animated = image(rigged.render_preview(animation="wave", frame=5, max_size=200))
    assert animated == posed
    assert image(rigged.render_preview(max_size=200)) == at_rest
    with pytest.raises(ApiError, match="outside"):
        rigged.render_preview(animation="wave", frame=10)


def test_preview_draws_bones_only_when_asked(rigged):
    plain = image(rigged.render_preview(max_size=200))
    with_bones = image(rigged.render_preview(max_size=200, show_bones=True))
    assert plain != with_bones


def test_preview_bones_follow_the_animation(rigged):
    rigged.create_animation("wave", length=10)
    rigged.key_bones("wave", 0, {"upper": {}})
    rigged.key_bones("wave", 5, {"upper": {"rotation": 90}})
    posed = image(rigged.render_preview(animation="wave", frame=5, show_bones=True, max_size=200))
    rest = image(rigged.render_preview(animation="wave", frame=0, show_bones=True, max_size=200))
    assert posed != rest


def test_export_png_is_transparent(api, tmp_path):
    api.create_rect(0, 0, 10, 10)
    target = tmp_path / "out" / "a.png"
    result = api.export_png(str(target), scale=2)
    assert result["size"] == [400, 400]
    assert QImage(str(target)).pixelColor(300, 300).alpha() == 0


def test_export_uses_the_rest_pose_or_the_animation(rigged, tmp_path):
    rest = tmp_path / "rest.png"
    posed = tmp_path / "posed.png"
    rigged.create_animation("wave", length=10)
    rigged.key_bones("wave", 5, {"upper": {"rotation": 90}})
    rigged.set_pose({"upper": {"rotation": 45}})
    rigged.export_png(str(rest))
    rigged.export_png(str(posed), animation="wave", frame=5)
    assert QImage(str(rest)).pixelColor(90, 100).alpha() == 255
    assert QImage(str(posed)).pixelColor(90, 100).alpha() == 0


def test_export_svg(rigged, tmp_path):
    target = tmp_path / "a.svg"
    assert rigged.export_svg(str(target))["written"] == [str(target)]
    assert "<svg" in target.read_text()


def test_export_sprites(rigged, tmp_path):
    rigged.create_animation("wave", length=2)
    rigged.key_bones("wave", 1, {"upper": {"rotation": 45}})
    written = rigged.export_sprites(str(tmp_path), "hero", "godot")["written"]
    assert any(p.endswith(".tres") for p in written)
    assert any(p.endswith(".png") for p in written)


def test_export_sprites_errors(rigged, tmp_path):
    with pytest.raises(ApiError, match="format"):
        rigged.export_sprites(str(tmp_path), "hero", "flash")
    with pytest.raises(ValueError, match="at least one"):
        rigged.export_sprites(str(tmp_path), "hero")
    with pytest.raises(ApiError, match="No animation"):
        rigged.export_sprites(str(tmp_path), "hero", animations=["ghost"])


def test_batch_is_one_undo_step(api):
    calls = [
        {"tool": "create_rect", "args": {"x": 0, "y": 0, "width": 9, "height": 9, "name": "a"}},
        {"tool": "create_ellipse", "args": {"cx": 5, "cy": 5, "rx": 2, "ry": 2, "name": "b"}},
        {"tool": "group", "args": {"refs": ["a", "b"], "name": "pair"}},
    ]
    results = api.batch(calls)["results"]
    assert results[2]["name"] == "pair"
    assert api.get_node("pair")["children"]
    api.undo()
    assert api.get_summary()["nodes"][0]["children"] == []
    assert api.session.is_modified() is False
    api.redo()
    assert api.get_node("pair")


def test_failed_batch_changes_nothing(api):
    api.create_rect(0, 0, 9, 9, name="keep")
    with pytest.raises(ApiError, match=r"Call 1 \(delete\) failed, nothing was changed"):
        api.batch(
            [
                {"tool": "create_rect", "args": {"x": 0, "y": 0, "width": 9, "height": 9}},
                {"tool": "delete", "args": {"refs": ["ghost"]}},
            ]
        )
    assert len(api.get_summary()["nodes"][0]["children"]) == 1
    assert api.session.history.undo_label() == "Create rect"


@pytest.mark.parametrize(
    "call",
    [
        {"tool": "nonsense"},
        {"tool": "save_project", "args": {}},
        {"tool": "batch", "args": {"calls": []}},
        {"tool": "create_rect", "args": {"x": 0}},
        {"tool": "create_rect", "args": {"x": 0, "y": 0, "width": 1, "height": 1, "w": 1}},
        {"tool": "create_rect", "args": {"x": 0, "y": 0, "width": "wide", "height": 1}},
    ],
)
def test_batch_rejects_bad_calls(api, call):
    with pytest.raises(ApiError):
        api.batch([call])
    assert api.get_summary()["nodes"][0]["children"] == []


def test_render_animation_shows_the_first_and_last_frames(rigged):
    rigged.create_animation("wave", length=40)
    png = rigged.render_animation("wave", max_size=400)
    picture = image(png)
    assert max(picture.width(), picture.height()) <= 408  # the gaps between cells
    default = rigged.render_animation("wave", frames=[0, 39], max_size=200)
    assert image(default).width() > image(default).height()
    with pytest.raises(ApiError, match="outside"):
        rigged.render_animation("wave", frames=[40])
    with pytest.raises(ApiError, match="at least one"):
        rigged.render_animation("wave", frames=[])


def test_render_animation_draws_each_frame_as_it_is(rigged):
    rigged.create_animation("wave", length=2)
    rigged.key_bones("wave", 0, {"upper": {}})
    rigged.key_bones("wave", 1, {"upper": {"rotation": 90}})
    picture = image(rigged.render_animation("wave", columns=2, max_size=402))
    arm = picture.pixelColor(90, 100)  # at frame 0 the arm crosses this point
    moved = picture.pixelColor(90 + 202, 100)  # at frame 1 it has turned away
    assert arm != moved


def test_render_animation_of_a_one_frame_animation(rigged):
    rigged.create_animation("still", length=1)
    assert image(rigged.render_animation("still")).width() > 0
