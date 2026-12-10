import pytest

from chareditor.api import ApiError
from chareditor.core.animation import Interpolation


def bones(api):
    return {b["name"]: b for s in api.get_summary()["skeletons"] for b in s["bones"]}


def test_add_bone_from_points(api):
    api.create_skeleton("Hero")
    root = api.add_bone("root", start=[10, 20], end=[10, 70])
    assert (root["start"], root["end"]) == ([10, 20], [10, 70])
    child = api.add_bone("tip_child", end=[60, 70], parent="root")
    assert child["start"] == [10, 70]
    free = api.add_bone("free", start=[100, 100], end=[100, 130], parent="root")
    assert free["start"] == [100, 100]
    assert free["end"] == [100, 130]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"name": "a", "end": [1, 1]}, "needs a start"),
        ({"name": "a", "start": [1, 1], "end": [1, 1]}, "same point"),
        ({"name": "root", "start": [0, 0], "end": [1, 1]}, "already has"),
        ({"name": "a", "end": [1, 1], "parent": "ghost"}, "No bone"),
    ],
)
def test_add_bone_errors(api, kwargs, message):
    api.create_skeleton("Hero")
    api.add_bone("root", start=[0, 0], end=[9, 0])
    with pytest.raises(ApiError, match=message):
        api.add_bone(**kwargs)


def test_add_bone_needs_to_know_the_skeleton(api):
    with pytest.raises(ApiError, match="0 skeletons"):
        api.add_bone("a", start=[0, 0], end=[1, 1])
    api.create_skeleton("A")
    api.create_skeleton("B")
    with pytest.raises(ApiError, match="2 skeletons"):
        api.add_bone("a", start=[0, 0], end=[1, 1])
    assert api.add_bone("a", start=[0, 0], end=[1, 1], skeleton="B")["name"] == "a"
    with pytest.raises(ApiError, match="not in skeleton"):
        api.add_bone("b", end=[2, 2], parent="a", skeleton="A")


def test_edit_bone_move_keeps_direction_and_children_follow(rigged):
    rigged.edit_bone("upper", start=[50, 150])
    placed = bones(rigged)
    assert placed["upper"]["end"] == [100, 150]
    assert placed["fore"]["start"] == [100, 150]
    assert placed["fore"]["end"] == [150, 150]


def test_edit_bone_aim_keeps_connected_child_on_the_tip(rigged):
    rigged.edit_bone("upper", end=[50, 200])
    placed = bones(rigged)
    assert placed["upper"]["end"] == [50, 200]
    assert placed["fore"]["start"] == [50, 200]


def test_edit_bone_parent_keeps_it_in_place(rigged):
    rigged.add_bone("other", start=[0, 0], end=[0, 50])
    rigged.edit_bone("fore", parent="other")
    placed = bones(rigged)
    assert placed["fore"]["parent"] == placed["other"]["id"]
    assert placed["fore"]["start"] == [100, 100]
    rigged.edit_bone("fore", parent="none")
    assert bones(rigged)["fore"]["parent"] is None


def test_edit_bone_is_one_undo_step(rigged):
    rigged.add_bone("other", start=[0, 0], end=[0, 50])
    rigged.edit_bone("fore", parent="other", name="renamed", color="#ff0000")
    assert "renamed" in bones(rigged)
    rigged.undo()
    placed = bones(rigged)
    assert placed["fore"]["parent"] == placed["upper"]["id"]


def test_edit_bone_rename_conflict(rigged):
    with pytest.raises(ApiError, match="already has"):
        rigged.edit_bone("fore", name="upper")
    assert "fore" in bones(rigged)


def test_bind_and_unbind(rigged):
    assert rigged.get_node("upper_art")["bone"] == "upper"
    rigged.unbind(["upper_art"])
    assert rigged.get_node("upper_art")["bone"] is None


def test_bind_refuses_a_layer(rigged):
    layer = rigged.get_summary()["nodes"][0]["id"]
    with pytest.raises(ValueError, match="objects or groups"):
        rigged.bind([layer], "upper")


def test_remove_bones_and_skeleton(rigged):
    rigged.create_animation("wave", length=5)
    rigged.key_bones("wave", 1, {"fore": {"rotation": 10}})
    rigged.remove_bones(["fore"])
    assert "fore" not in bones(rigged)
    assert rigged.get_animation("wave")["tracks"] == {}
    rigged.delete_skeleton("Hero")
    assert rigged.get_summary()["skeletons"] == []
    assert rigged.get_node("upper_art")  # the art stays


def test_pose_is_an_offset_from_rest_and_leaves_the_art(rigged):
    before = rigged.get_node("fore_art")["bbox"]
    rigged.set_pose({"upper": {"rotation": 90}, "fore": {"rotation": 10, "x": 1}})
    skeleton = rigged.get_summary()["skeletons"][0]
    pose = {b["name"]: b.get("pose") for b in skeleton["bones"]}
    assert pose["upper"] == {"rotation": 90}
    assert pose["fore"] == {"rotation": 10, "x": 1}
    assert rigged.get_node("fore_art")["bbox"] == before
    rigged.reset_pose()
    assert "pose" not in rigged.get_summary()["skeletons"][0]["bones"][0]


def test_pose_offset_is_added_to_a_rotated_bind(api):
    api.create_skeleton("Hero")
    api.add_bone("down", start=[0, 0], end=[0, 50])  # bind rotation 90
    api.set_pose({"down": {"rotation": 10}})
    bone = api.doc.skeletons[0].bones[0]
    assert api.doc.skeletons[0].pose.offset(bone.id).rotation == pytest.approx(10)
    assert api.doc.skeletons[0].pose.get(bone).rotation == pytest.approx(100)


@pytest.mark.parametrize("pose", [{}, {"ghost": {"rotation": 1}}, {"upper": {"spin": 1}}])
def test_bad_poses(rigged, pose):
    with pytest.raises(ApiError):
        rigged.set_pose(pose)


def test_pose_of_many_bones_is_one_undo_step_and_rolls_back(rigged):
    with pytest.raises(ApiError):
        rigged.set_pose({"upper": {"rotation": 5}, "ghost": {"rotation": 1}})
    assert rigged.doc.skeletons[0].pose.is_rest()
    rigged.set_pose({"upper": {"rotation": 5}, "fore": {"rotation": 1}})
    rigged.undo()
    assert rigged.doc.skeletons[0].pose.is_rest()


def test_create_edit_delete_animation(api):
    created = api.create_animation("walk", fps=24, length=8, loop=False)
    with pytest.raises(ApiError, match="already"):
        api.create_animation("walk")
    with pytest.raises(ApiError):
        api.create_animation("bad", fps=0)
    api.edit_animation("walk", name="run", fps=30, length=16, loop=True)
    data = api.get_animation(created["id"])
    assert (data["name"], data["fps"], data["length"], data["loop"]) == ("run", 30, 16, True)
    api.delete_animation("run")
    assert api.get_summary()["animations"] == []


def test_key_bones_stores_offsets(rigged):
    rigged.create_animation("wave", length=10)
    rigged.key_bones("wave", 0, {"upper": {}})
    rigged.key_bones("wave", 5, {"upper": {"rotation": 30}, "fore": {"y": 2}}, "linear")
    tracks = rigged.get_animation("wave")["tracks"]["bone"]
    upper = bones(rigged)["upper"]["id"]
    assert tracks[upper]["name"] == "upper"
    assert tracks[upper]["keys"][0]["offset"] == {}
    assert tracks[upper]["keys"][1] == {
        "frame": 5,
        "offset": {"rotation": 30},
        "interpolation": "linear",
    }
    summary = rigged.get_summary()["animations"][0]
    assert summary["tracks"] == {"bone": 2}


def test_key_bones_errors_roll_back(rigged):
    rigged.create_animation("wave", length=10)
    with pytest.raises(ApiError, match="outside"):
        rigged.key_bones("wave", 10, {"upper": {}})
    with pytest.raises(ApiError, match="interpolation"):
        rigged.key_bones("wave", 1, {"upper": {}}, "wobbly")
    with pytest.raises(ApiError):
        rigged.key_bones("wave", 1, {"upper": {}, "ghost": {}})
    assert rigged.get_animation("wave")["tracks"] == {}


def test_key_property(rigged):
    rigged.create_animation("fade", length=10)
    rigged.key_property("fade", 2, ["upper_art"], opacity=0.5, fill="#ff0000")
    tracks = rigged.get_animation("fade")["tracks"]
    node = rigged.get_node("upper_art")["id"]
    assert tracks["opacity"][node]["keys"][0]["value"] == 0.5
    assert tracks["fill"][node]["keys"][0]["value"] == "#ff0000"
    with pytest.raises(ApiError):
        rigged.key_property("fade", 2, ["upper_art"])
    with pytest.raises(ApiError):
        rigged.key_property("fade", 2, ["upper_art"], opacity=3)
    with pytest.raises(ApiError, match="flat colour"):
        rigged.key_property("fade", 2, ["upper_art"], fill="none")


def test_key_visibility(rigged):
    rigged.create_animation("blink", length=10)
    rigged.key_visibility("blink", 3, ["upper_art"], False)
    node = rigged.get_node("upper_art")["id"]
    keys = rigged.get_animation("blink")["tracks"]["visibility"][node]["keys"]
    assert keys == [{"frame": 3, "visible": False}]


def test_switch_groups(api):
    api.create_rect(0, 0, 9, 9, name="open")
    api.create_rect(0, 0, 9, 9, name="closed")
    api.group(["open", "closed"], name="mouth")
    with pytest.raises(ApiError, match="not a child"):
        api.show_switch_child("open")
    api.make_switch(["mouth"])
    api.show_switch_child("open")
    assert api.get_node("mouth")["active"] == api.get_node("open")["id"]
    api.create_animation("talk", length=10)
    api.key_switch("talk", 4, "closed")
    group = api.get_node("mouth")["id"]
    key = api.get_animation("talk")["tracks"]["switch"][group]["keys"][0]
    assert key == {"frame": 4, "child": api.get_node("closed")["id"]}
    api.delete_key("talk", "switch", "mouth", 4)
    assert api.get_animation("talk")["tracks"] == {}


def test_delete_and_move_key(rigged):
    rigged.create_animation("wave", length=10)
    rigged.key_bones("wave", 2, {"upper": {"rotation": 5}})
    rigged.move_key("wave", "bone", "upper", 2, 6)
    upper = bones(rigged)["upper"]["id"]
    keys = rigged.get_animation("wave")["tracks"]["bone"][upper]["keys"]
    assert [k["frame"] for k in keys] == [6]
    with pytest.raises(ApiError, match="No bone key"):
        rigged.delete_key("wave", "bone", "upper", 2)
    with pytest.raises(ApiError, match="kind"):
        rigged.delete_key("wave", "scale", "upper", 6)
    rigged.delete_key("wave", "bone", "upper", 6)
    assert rigged.get_animation("wave")["tracks"] == {}


def test_set_interpolation(rigged):
    rigged.create_animation("wave", length=10)
    rigged.key_bones("wave", 2, {"upper": {"rotation": 5}})
    upper = bones(rigged)["upper"]["id"]
    rigged.set_interpolation("wave", "bone", "upper", 2, "step")
    keys = rigged.animation("wave").bone_tracks[upper]
    assert keys[0].interpolation == Interpolation.STEP
    rigged.set_interpolation("wave", "bone", "upper", 2, "tcb", tension=0.5, bias=-2)
    key = rigged.animation("wave").bone_tracks[upper][0]
    assert key.interpolation == Interpolation.TCB
    assert (key.tension, key.bias) == (0.5, -1)
    with pytest.raises(ApiError, match="No bone key"):
        rigged.set_interpolation("wave", "bone", "upper", 3, "step")
    rigged.key_visibility("wave", 1, ["upper_art"], False)
    with pytest.raises(ApiError, match="hold their value"):
        rigged.set_interpolation("wave", "visibility", "upper_art", 1, "step")


def test_keyframes(rigged):
    rigged.create_animation("walk", length=20)
    rigged.key_bones("walk", 5, {"upper": {"rotation": 10}})
    rigged.set_keyframe("walk", 0, "start")
    rigged.set_keyframe("walk", 5, "contact", active=False)
    frames = rigged.get_animation("walk")["keyframes"]
    assert frames == [
        {"frame": 0, "name": "start", "active": True},
        {"frame": 5, "name": "contact", "active": False},
    ]
    rigged.set_keyframe("walk", 5, active=True)
    rigged.undo()
    rigged.redo()
    rigged.move_keyframe("walk", 5, 10)
    upper = bones(rigged)["upper"]["id"]
    assert rigged.animation("walk").bone_tracks[upper][0].frame == 10
    rigged.duplicate_keyframe("walk", 0, 19)
    assert [k["frame"] for k in rigged.get_animation("walk")["keyframes"]] == [0, 10, 19]
    rigged.remove_keyframe("walk", 10, with_keys=True)
    assert [k.frame for k in rigged.animation("walk").bone_tracks[upper]] == [19]
    with pytest.raises(ValueError, match="No keyframe"):
        rigged.remove_keyframe("walk", 11)


def test_import_lipsync(api, tmp_path):
    for name in ("A", "B", "X"):
        api.create_rect(0, 0, 9, 9, name=name)
    api.group(["A", "B", "X"], name="mouth")
    api.make_switch(["mouth"])
    api.create_animation("talk", fps=10, length=5)
    cues = tmp_path / "cues.tsv"
    cues.write_text("0.00\tX\n0.50\tA\n1.00\tB\n1.50\tC\n")
    result = api.import_lipsync("talk", "mouth", str(cues))
    assert result == {"keys": 3, "unmapped": ["C"]}
    group = api.get_node("mouth")["id"]
    keys = api.get_animation("talk")["tracks"]["switch"][group]["keys"]
    assert [k["frame"] for k in keys] == [0, 5, 10]
    assert api.animation("talk").length == 11  # grew to fit
    result = api.import_lipsync("talk", "mouth", str(cues), mapping={"C": "A"})
    assert result["unmapped"] == []
    with pytest.raises(ApiError, match="No file"):
        api.import_lipsync("talk", "mouth", str(tmp_path / "none.tsv"))


def test_a_whole_character_in_one_batch(api, tmp_path):
    """Build, rig, animate, export and reload through the tool names only."""
    calls = [
        ("create_rect", {"x": 90, "y": 60, "width": 20, "height": 60, "name": "torso"}),
        ("create_rect", {"x": 110, "y": 60, "width": 40, "height": 10, "name": "arm"}),
        ("create_ellipse", {"cx": 100, "cy": 40, "rx": 15, "ry": 15, "name": "head"}),
        ("create_skeleton", {"name": "Hero"}),
        ("add_bone", {"name": "spine", "start": [100, 120], "end": [100, 60]}),
        ("add_bone", {"name": "shoulder", "start": [110, 65], "end": [150, 65],
                      "parent": "spine"}),
        ("bind", {"refs": ["torso", "head"], "bone": "spine"}),
        ("bind", {"refs": ["arm"], "bone": "shoulder"}),
        ("set_node", {"ref": "arm", "pivot": [110, 65]}),
        ("create_animation", {"name": "wave", "fps": 12, "length": 13}),
        ("key_bones", {"animation": "wave", "frame": 0, "bones": {"shoulder": {}}}),
        ("key_bones", {"animation": "wave", "frame": 6, "bones": {"shoulder": {"rotation": -60}}}),
        ("key_bones", {"animation": "wave", "frame": 12, "bones": {"shoulder": {}}}),
    ]  # fmt: skip
    api.batch([{"tool": name, "args": args} for name, args in calls])
    assert api.session.history.undo_label() == "Batch"
    saved = tmp_path / "hero.chrproj"
    api.save_project(str(saved))
    written = api.export_sprites(str(tmp_path / "out"), "hero", "json", scale=2)["written"]
    assert len(written) == 2
    api.new_project(64, 64)
    api.open_project(str(saved))
    assert api.get_animation("wave")["length"] == 13
    assert api.get_node("arm")["bone"] == "shoulder"
    assert api.render_preview(animation="wave", frame=6, show_bones=True).data
