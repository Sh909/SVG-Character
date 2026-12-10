import pytest

from chareditor.core.animation import (
    Animation,
    BoneKey,
    Interpolation,
    VisibilityKey,
    interpolate,
)
from chareditor.core.commands.animation_cmds import (
    AnimationError,
    add_animation,
    key_bones,
    pose_bone,
    remove_animation,
    set_visibility_key,
)
from chareditor.core.commands.history import History
from chareditor.core.commands.skeleton_cmds import (
    add_skeleton,
    bind_nodes,
    remove_bones,
    remove_skeleton,
)
from chareditor.core.document import Document
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.project import serializer
from chareditor.core.rig import RigState
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton

T0 = BoneTransform(0, 0, 0)
T90 = BoneTransform(10, 0, 90)


def walk() -> Animation:
    return (
        Animation(id="walk", name="Walk", length=12)
        .with_bone_key("arm", BoneKey(0, T0))
        .with_bone_key("arm", BoneKey(10, T90))
    )


def test_linear_interpolation_holds_ends_and_missing_tracks():
    a = walk()
    assert a.bone_offset_at("arm", 5) == BoneTransform(5, 0, 45)
    assert a.bone_offset_at("arm", -3) == T0 and a.bone_offset_at("arm", 11) == T90
    assert a.bone_offset_at("leg", 5) is None


def test_step_ease_and_shortest_rotation():
    step = (
        Animation()
        .with_bone_key("b", BoneKey(0, T0, Interpolation.STEP))
        .with_bone_key("b", BoneKey(10, T90))
    )
    assert step.bone_offset_at("b", 9) == T0 and step.bone_offset_at("b", 10) == T90
    ease = (
        Animation()
        .with_bone_key("b", BoneKey(0, T0, Interpolation.EASE))
        .with_bone_key("b", BoneKey(10, T90))
    )
    assert ease.bone_offset_at("b", 5).rotation == pytest.approx(45)
    assert ease.bone_offset_at("b", 2).rotation < 0.2 * 90  # slow start
    # 350° → 10° goes forward 20°, not back 340°.
    mid = interpolate(BoneTransform(0, 0, 350), BoneTransform(0, 0, 10), 0.5)
    assert mid.rotation % 360 == pytest.approx(0)


def test_visibility_keys_are_steps():
    a = (
        Animation()
        .with_visibility_key("mouth_a", VisibilityKey(4, False))
        .with_visibility_key("mouth_a", VisibilityKey(8, True))
    )
    assert a.visibility_at(0) == {}  # before the first key: as the art stores it
    assert a.visibility_at(3.9) == {}
    assert a.visibility_at(4) == {"mouth_a": False}
    assert a.visibility_at(5) == {"mouth_a": False}
    assert a.visibility_at(8) == {"mouth_a": True}


def test_key_edits():
    a = walk().with_bone_key("arm", BoneKey(10, T0))  # replaces the key at 10
    assert [k.frame for k in a.bone_tracks["arm"]] == [0, 10]
    assert a.bone_offset_at("arm", 10) == T0
    assert a.key_frames() == [0, 10]
    moved = a.with_keys_moved(10, 6)
    assert [k.frame for k in moved.bone_tracks["arm"]] == [0, 6]
    assert "arm" not in a.without_bone_key("arm", 0).without_bone_key("arm", 10).bone_tracks
    assert a.without_frame_keys(0).key_frames() == [10]
    assert a.duration == pytest.approx(1.0)


@pytest.fixture
def doc():
    doc = Document.new(200, 200)
    doc.layers()[0].append(Rect(id="hand", x=100, y=95, width=50, height=10))
    history = History(doc)
    history.execute(add_skeleton(doc, Skeleton(id="sk", bones=(
        Bone(id="arm", length=50, bind=BoneTransform(100, 100)),
        Bone(id="finger", parent="arm", length=10, bind=BoneTransform(50, 0)),
    ))))  # fmt: skip
    history.execute(bind_nodes(doc, ["hand"], "arm"))
    history.execute(add_animation(doc, walk()))
    return doc


def run(doc, cmd):
    History(doc).execute(cmd)


def test_display_follows_the_active_animation_frame(doc):
    rig = RigState()
    rig.set_pose_mode(True)
    assert "hand" not in rig.display(doc).deltas  # free pose at rest: nothing moves
    rig.set_animation("walk")
    rig.set_frame(10, doc)
    hand = doc.get("hand")
    corner = rig.display(doc).world(hand).map((150, 100))
    # Frame 10: the arm moved by (10, 0) from its rest position and turned 90°.
    assert corner == pytest.approx(Point(110, 150), abs=1e-6)
    rig.set_frame(99, doc)
    assert rig.frame == 11  # clamped to the length
    rig.set_pose_mode(False)
    assert rig.display(doc).is_rest()


def test_pose_bone_auto_key_pending_and_key(doc):
    rig = RigState()
    rig.set_pose_mode(True)
    # No animation: the free pose is edited.
    run(doc, pose_bone(doc, rig, "finger", BoneTransform(50, 0, 30)))
    assert doc.skeletons[0].pose.get(doc.skeletons[0].get_bone("finger")).rotation == 30
    rig.set_animation("walk")
    rig.set_frame(4, doc)
    run(doc, pose_bone(doc, rig, "finger", BoneTransform(50, 0, 20)))  # auto-key
    animation = doc.animations[0]
    assert animation.has_bone_key("finger", 4)
    rig.set_auto_key(False)
    assert pose_bone(doc, rig, "arm", BoneTransform(0, 0, 45)) is None
    assert rig.pending == {"arm": BoneTransform(-100, -100, 45)}  # offset from the bind
    assert rig.displayed_pose(doc, doc.skeletons[0]).get(doc.skeletons[0].get_bone("arm")) == (
        BoneTransform(0, 0, 45)
    )
    run(doc, key_bones(doc, rig, []))  # K keys the pending bone
    assert doc.animations[0].has_bone_key("arm", 4)
    rig.set_pending("arm", BoneTransform(1, 1, 1))
    rig.set_frame(5, doc)
    assert rig.pending == {}  # unkeyed changes are dropped on frame change
    with pytest.raises(AnimationError):
        key_bones(doc, rig, [])


def test_visibility_keys_command_and_display(doc):
    rig = RigState()
    rig.set_pose_mode(True)
    rig.set_animation("walk")
    run(doc, set_visibility_key(doc, "walk", ["hand"], 3, False))
    rig.set_frame(5, doc)
    assert not rig.display(doc).visible(doc.get("hand"))
    with pytest.raises(AnimationError):
        set_visibility_key(doc, "walk", [], 3, False)


def test_removing_bones_or_skeletons_cleans_tracks(doc):
    run(doc, remove_bones(doc, ["finger"]))
    assert "arm" in doc.animations[0].bone_tracks
    run(doc, remove_skeleton(doc, "sk"))
    assert doc.animations[0].bone_tracks == {}
    run(doc, remove_animation(doc, "walk"))
    assert doc.animations == []


def test_project_round_trip(doc):
    run(doc, set_visibility_key(doc, "walk", ["hand"], 3, False))
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    assert loaded.animations == doc.animations
    data = serializer.document_to_dict(Document.new())
    del data["document"]["animations"]
    assert serializer.document_from_dict(data).animations == []


def smooth_track(interp: Interpolation, values: list[float], **tcb: float) -> Animation:
    """Keys every 10 frames rotating the bone through ``values``."""
    a = Animation(length=10 * len(values))
    for i, v in enumerate(values):
        a = a.with_bone_key("b", BoneKey(10 * i, BoneTransform(0, 0, v), interp, **tcb))
    return a


def rotations(a: Animation, frames: range) -> list[float]:
    return [a.bone_offset_at("b", f).rotation for f in frames]


def test_clamped_is_smooth_and_never_overshoots():
    a = smooth_track(Interpolation.CLAMPED, [0, 40, 50, 0])
    values = rotations(a, range(0, 31))
    assert values[0] == 0 and values[10] == pytest.approx(40) and values[20] == pytest.approx(50)
    assert max(values) == pytest.approx(50)  # flat at the peak, no overshoot
    assert all(0 <= v <= 50 for v in values)
    # Monotone between monotone keys, and smoother than linear at key 1.
    assert values[0:21] == sorted(values[0:21])
    linear = smooth_track(Interpolation.LINEAR, [0, 40, 50, 0])
    jump = lambda vs: abs((vs[11] - vs[10]) - (vs[10] - vs[9]))  # noqa: E731
    assert jump(values) < jump(rotations(linear, range(0, 31)))
    # Ends start and stop slowly (the pose holds outside the keys).
    assert values[1] < 40 / 10


def test_tcb_overshoots_and_follows_its_parameters():
    catmull = smooth_track(Interpolation.TCB, [0, 40, 50, 0])
    assert max(rotations(catmull, range(0, 31))) > 50  # TCB with zeros overshoots the peak
    tight = smooth_track(Interpolation.TCB, [0, 40, 50, 0], tension=1.0)
    # Tension 1 gives flat slopes at every key: no overshoot.
    assert max(rotations(tight, range(0, 31))) == pytest.approx(50)
    # Rotation unwraps the shortest way: 350° → 10° → 30° moves forward.
    wrap = smooth_track(Interpolation.CLAMPED, [350, 10, 30])
    forward = rotations(wrap, range(0, 20))
    assert forward == sorted(forward) and 380 < forward[-1] < 390


def test_new_keys_are_clamped_and_tcb_command(doc):
    from chareditor.core.commands.animation_cmds import set_bone_key, set_key_tcb

    rig = RigState()
    rig.set_pose_mode(True)
    rig.set_animation("walk")
    run(doc, set_bone_key(doc, "walk", "arm", 3, BoneTransform(0, 0, 10)))
    (key,) = [k for k in doc.animations[0].bone_tracks["arm"] if k.frame == 3]
    assert key.interpolation == Interpolation.CLAMPED
    run(doc, set_key_tcb(doc, "walk", "arm", 3, 0.5, -2.0, 0.25))
    (key,) = [k for k in doc.animations[0].bone_tracks["arm"] if k.frame == 3]
    assert (key.interpolation, key.tension, key.continuity, key.bias) == (
        Interpolation.TCB,
        0.5,
        -1.0,
        0.25,
    )
    # Rekeying keeps the interpolation and TCB values; they round-trip.
    run(doc, set_bone_key(doc, "walk", "arm", 3, BoneTransform(0, 0, 20)))
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    (again,) = [k for k in loaded.animations[0].bone_tracks["arm"] if k.frame == 3]
    assert again.interpolation == Interpolation.TCB and again.tension == 0.5
