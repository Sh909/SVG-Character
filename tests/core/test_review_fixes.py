"""Regression tests for bugs found in the code review of 2026-10-26."""

import pytest
from PySide6.QtCore import QRect

from chareditor.core.animation import Animation, BoneKey
from chareditor.core.clipping import all_nodes
from chareditor.core.commands.document_cmds import objects_to_paths
from chareditor.core.commands.history import History
from chareditor.core.commands.path_cmds import division_nodes, stroke_to_path_nodes
from chareditor.core.commands.skeleton_cmds import add_skeleton, reparent_bone
from chareditor.core.document import Document, Group
from chareditor.core.elements import Ellipse, Path, Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.core.style import Color, Style
from chareditor.export.sprites import godot_sprite_frames


def run(doc, cmd):
    History(doc).execute(cmd)


def clipped_doc():
    doc = Document.new(200, 200)
    style = Style(fill=Color(255, 0, 0), stroke=Color(0, 0, 0), stroke_width=2)
    rect = Rect(id="r", x=0, y=0, width=100, height=100, pivot=Point(10, 10), style=style)
    rect.clip = Ellipse(cx=50, cy=50, rx=40, ry=40)
    rect.mask = Rect(width=50, height=50)
    doc.layers()[0].append(rect)
    return doc


def test_object_to_path_keeps_clip_mask_and_pivot():
    doc = clipped_doc()
    clip = doc.get("r").clip
    run(doc, objects_to_paths(doc, ["r"]))
    path = doc.get("r")
    assert isinstance(path, Path)
    assert path.clip is clip and path.mask is not None and path.pivot == Point(10, 10)


def test_split_pieces_get_their_own_clip_copies():
    doc = clipped_doc()
    doc.layers()[0].append(Rect(id="cutter", x=40, y=-10, width=20, height=120))
    run(doc, division_nodes(doc, ["r", "cutter"])[0])
    pieces = [n for n in doc.layers()[0].children if isinstance(n, Path)]
    assert len(pieces) == 3 and all(p.clip is not None for p in pieces)  # left, right, middle
    ids = [n.id for p in pieces for n in all_nodes(p.clip)]
    assert len(ids) == len(set(ids))  # no shared ids between the copies


def test_stroke_to_path_group_keeps_clip():
    doc = clipped_doc()
    run(doc, stroke_to_path_nodes(doc, ["r"])[0])
    group = doc.get("r")
    assert isinstance(group, Group) and group.clip is not None and group.pivot == Point(10, 10)


def test_key_drag_from_the_press_state_keeps_keys_passed_over():
    origin = (
        Animation()
        .with_bone_key("b", BoneKey(0, BoneTransform(0, 0, 0)))
        .with_bone_key("b", BoneKey(5, BoneTransform(0, 0, 50)))
    )
    # Dragging the key at 0 over frame 5 and on to 8 leaves the key at 5.
    over = origin.with_key_moved("bone", "b", 0, 5)
    assert [k.frame for k in over.bone_tracks["b"]] == [5]
    final = origin.with_key_moved("bone", "b", 0, 8)
    assert [k.frame for k in final.bone_tracks["b"]] == [5, 8]


def test_reparent_keeps_animated_bones_in_place():
    doc = Document.new(200, 200)
    skeleton = Skeleton(id="sk", bones=(
        Bone(id="a", length=50, bind=BoneTransform(100, 100)),
        Bone(id="b", parent="a", length=30, bind=BoneTransform(50, 0)),
        Bone(id="c", parent="b", length=10, bind=BoneTransform(30, 0)),
    ))  # fmt: skip
    walk = (
        Animation(id="w")
        .with_bone_key("b", BoneKey(0, BoneTransform(0, 0, 0)))
        .with_bone_key("b", BoneKey(6, BoneTransform(0, 0, 90)))
        .with_bone_key("c", BoneKey(6, BoneTransform(0, 0, -45)))
    )
    run(doc, add_skeleton(doc, skeleton))
    doc.animations = [walk]

    def world(bone_id, frame):
        sk = doc.skeletons[0]
        posed = sk.with_pose(doc.animations[0].pose_for(sk, frame))
        return posed.world_transforms(True)[bone_id]

    # At its own keys the bone stays put; between them it now follows "a".
    before = world("c", 6)
    run(doc, reparent_bone(doc, "c", "a"))
    assert doc.skeletons[0].get_bone("c").parent == "a"
    assert world("c", 6).almost_equal(before, 1e-6)


def test_godot_names_are_escaped():
    text = godot_sprite_frames([(Animation(name='Say "hi" \\o/'), "s.png", [QRect(0, 0, 4, 4)])])
    assert '"name": &"Say \\"hi\\" \\\\o/"' in text


@pytest.mark.parametrize("attr", ["x_box", "y_box", "w_box", "h_box"])
def test_controls_do_not_hide_qt_methods(qtbot, attr):
    from chareditor.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    for widget in (window.tool_controls, window.properties):
        assert hasattr(widget, attr)
        assert callable(widget.x) and callable(widget.y) and callable(widget.size)
    assert callable(window.text_panel.size)


# --- keys relative to the bind pose, format 2, ungroup bindings -----------------------


def rigged_doc():
    doc = Document.new(200, 200)
    layer = doc.layers()[0]
    group = Group(id="g", children=[Rect(id="a", x=100, y=95, width=20, height=10),
                                    Rect(id="b", x=120, y=95, width=20, height=10)])  # fmt: skip
    layer.append(group)
    run(doc, add_skeleton(doc, Skeleton(id="sk", bones=(
        Bone(id="arm", length=50, bind=BoneTransform(100, 100)),
    ))))  # fmt: skip
    doc.animations = [Animation(id="w").with_bone_key("arm", BoneKey(4, BoneTransform(0, 0, 90)))]
    return doc


def test_moving_a_bone_at_rest_carries_over_to_its_keys():
    from chareditor.core.commands.skeleton_cmds import set_bone

    doc = rigged_doc()
    bone = doc.skeletons[0].get_bone("arm")
    run(doc, set_bone(doc, Bone(id="arm", length=50, bind=BoneTransform(120, 90))))
    sk = doc.skeletons[0]
    posed = sk.with_pose(doc.animations[0].pose_for(sk, 4)).world_transforms(True)["arm"]
    assert posed.map((0, 0)) == pytest.approx(Point(120, 90))  # the new rest position
    assert bone.tip(posed) == pytest.approx(Point(120, 140))  # still turned 90°


def test_format_1_projects_are_migrated_to_offsets():
    from chareditor.core.project import serializer

    doc = rigged_doc()
    data = serializer.document_to_dict(doc)
    data["format_version"] = 1
    skeleton = data["document"]["skeletons"][0]
    skeleton["pose"] = {"arm": [110, 100, 30, 1, 1]}  # absolute, as format 1 wrote them
    data["document"]["animations"][0]["bones"]["arm"] = [
        {"frame": 4, "local": [100, 100, 90, 1, 1], "interp": "linear"}
    ]
    loaded = serializer.document_from_dict(data)
    sk = loaded.skeletons[0]
    assert sk.pose.offset("arm") == BoneTransform(10, 0, 30)
    assert sk.pose.get(sk.get_bone("arm")) == BoneTransform(110, 100, 30)
    key = loaded.animations[0].bone_tracks["arm"][0]
    assert key.offset == BoneTransform(0, 0, 90)
    assert serializer.document_to_dict(loaded)["format_version"] == 2


def test_ungroup_passes_the_binding_to_the_children():
    from chareditor.core.commands.skeleton_cmds import bind_nodes
    from chareditor.core.commands.structure_cmds import ungroup_nodes
    from chareditor.core.rig import RigState, binding_of

    doc = rigged_doc()
    run(doc, bind_nodes(doc, ["g"], "arm"))
    rig = RigState()
    rig.set_pose_mode(True)
    rig.set_animation("w")
    rig.set_frame(4, doc)
    before = rig.display(doc).world(doc.get("b")).map((140, 100))
    history = History(doc)
    cmd, _ids = ungroup_nodes(doc, ["g"])
    history.execute(cmd)
    assert binding_of(doc, "g") is None
    assert binding_of(doc, "a")[1] == "arm" and binding_of(doc, "b")[1] == "arm"
    assert rig.display(doc).world(doc.get("b")).map((140, 100)) == pytest.approx(before)
    history.undo()
    assert binding_of(doc, "g")[1] == "arm" and binding_of(doc, "a") is None
