import pytest

from chareditor.core.animation import (
    Animation,
    BoneKey,
    Interpolation,
    Keyframe,
    KeyframeLocks,
    PropertyKey,
    SwitchKey,
    VisibilityKey,
)
from chareditor.core.commands.animation_cmds import (
    AnimationError,
    add_animation,
    add_keyframe,
    duplicate_keyframe,
    key_properties,
    move_keyframe,
    pose_bone,
    remove_keyframe,
    set_keyframe,
    set_visibility_key,
)
from chareditor.core.commands.history import History
from chareditor.core.commands.skeleton_cmds import add_skeleton
from chareditor.core.commands.switch_cmds import show_in_switch
from chareditor.core.document import Document, Group
from chareditor.core.elements import Rect
from chareditor.core.project import serializer
from chareditor.core.rig import RigState
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton

LOCKED = KeyframeLocks(past=True, future=True)


def bx(x: float) -> BoneTransform:
    return BoneTransform(x, 0, 0)


def frames(a: Animation, track: str = "arm", kind: str = "bone") -> list[int]:
    return [k.frame for k in a.tracks(kind)[track]]


def track(*keyed: int) -> Animation:
    """Bone ``arm`` keyed linearly at ``keyed`` frames with x = frame."""
    a = Animation(id="a", length=40)
    for f in keyed:
        a = a.with_bone_key("arm", BoneKey(f, bx(f), Interpolation.LINEAR))
    return a


def test_keyframes_are_sorted_marks_with_neighbours():
    a = track(0).with_keyframe(Keyframe(10, "pass")).with_keyframe(Keyframe(4))
    a = a.with_keyframe(Keyframe(20, active=False))
    assert [k.frame for k in a.keyframes] == [4, 10, 20]
    assert a.keyframe_at(10).name == "pass" and a.keyframe_at(5) is None
    assert a.neighbour_keyframes(12) == (10, None)  # the inactive one is ignored
    assert a.neighbour_keyframes(12, active_only=False) == (10, 20)
    assert a.neighbour_keyframes(4) == (None, 10)
    assert a.keyframe_range(10) == (5, 19) and a.keyframe_range(4) == (0, 9)
    assert a.without_keyframe(10).keyframe_at(10) is None


def test_sampled_key_keeps_the_value_and_interpolation_in_effect():
    a = track(0, 10)
    key = a.sampled_key("bone", "arm", 5)
    assert key == BoneKey(5, bx(5), Interpolation.LINEAR)
    assert a.sampled_key("bone", "arm", 10) == a.bone_tracks["arm"][1]
    assert a.sampled_key("bone", "leg", 5) is None
    v = Animation().with_visibility_key("x", VisibilityKey(2, False))
    assert v.sampled_key("visibility", "x", 7) == VisibilityKey(7, False)
    assert v.sampled_key("visibility", "x", 1) is None  # before it: the stored art
    p = Animation().with_key("opacity", "x", PropertyKey(0, 0.0, Interpolation.LINEAR))
    p = p.with_key("opacity", "x", PropertyKey(10, 1.0))
    assert p.sampled_key("opacity", "x", 5).value == pytest.approx(0.5)


def test_locks_key_the_neighbouring_keyframes_with_their_old_values():
    a = track(0, 20).with_keyframe(Keyframe(5)).with_keyframe(Keyframe(15))
    locked = a.with_locks("bone", "arm", 10, LOCKED)
    assert frames(locked) == [0, 5, 15, 20]
    assert locked.bone_offset_at("arm", 5) == bx(5) and locked.bone_offset_at("arm", 15) == bx(15)
    assert frames(a.with_locks("bone", "arm", 10, KeyframeLocks(past=True))) == [0, 5, 20]
    assert frames(a.with_locks("bone", "arm", 10, KeyframeLocks(future=True))) == [0, 15, 20]
    # On a keyframe itself, or with the keyframes off, nothing is added.
    assert frames(a.with_locks("bone", "arm", 5, KeyframeLocks(past=True))) == [0, 20]
    off = a.with_keyframe(Keyframe(5, active=False)).with_keyframe(Keyframe(15, active=False))
    assert frames(off.with_locks("bone", "arm", 10, LOCKED)) == [0, 20]
    # A track without keys gets ``rest`` at the keyframes.
    rest = BoneKey(0, BoneTransform())
    fresh = a.with_locks("bone", "leg", 10, LOCKED, rest)
    assert frames(fresh, "leg") == [5, 15] and fresh.bone_offset_at("leg", 5) == BoneTransform()


def test_moving_an_active_keyframe_retimes_the_keys_around_it():
    a = track(0, 4, 8, 12, 16, 20).with_keyframe(Keyframe(0)).with_keyframe(Keyframe(8))
    a = a.with_keyframe(Keyframe(16))
    moved = a.with_keyframe_moved(8, 12)
    # [0, 8] stretched to [0, 12], [8, 16] squeezed to [12, 16]; outside unchanged.
    assert frames(moved) == [0, 6, 12, 14, 16, 20]
    assert moved.bone_offset_at("arm", 12) == bx(8)  # the pose moved with its keyframe
    assert [k.frame for k in moved.keyframes] == [0, 12, 16]
    # Clamped between the neighbouring keyframes.
    assert [k.frame for k in a.with_keyframe_moved(8, 30).keyframes] == [0, 15, 16]


def test_moving_the_last_keyframe_shifts_the_keys_after_it():
    a = track(0, 10, 20, 30).with_keyframe(Keyframe(10))
    moved = a.with_keyframe_moved(10, 15)
    # No keyframe before: [0, 10] maps to [0, 15]; after: shifted by 5.
    assert frames(moved) == [0, 15, 25, 35]
    assert moved.length == 40
    assert a.with_keyframe_moved(10, 25).length == 46  # grows to fit


def test_squeezed_keys_keep_the_moved_and_unmoved_keys():
    a = track(0, 1, 2, 3, 10).with_keyframe(Keyframe(0)).with_keyframe(Keyframe(3))
    moved = a.with_keyframe_moved(3, 1)
    assert frames(moved) == [0, 1, 8]  # 1 and 2 collapsed; the keyframe's key won
    assert moved.bone_offset_at("arm", 1) == bx(3)


def test_inactive_keyframes_move_alone_and_ride_along():
    a = track(0, 10).with_keyframe(Keyframe(5, active=False))
    moved = a.with_keyframe_moved(5, 7)
    assert frames(moved) == [0, 10] and moved.keyframe_at(7) is not None
    b = track(0, 10).with_keyframe(Keyframe(4, active=False)).with_keyframe(Keyframe(8))
    assert [k.frame for k in b.with_keyframe_moved(8, 6).keyframes] == [3, 6]


def test_duplicating_a_keyframe_copies_what_it_shows():
    a = track(0, 10).with_keyframe(Keyframe(5, "mid"))
    a = a.with_visibility_key("hat", VisibilityKey(3, False))
    copy = a.with_keyframe_duplicated(5, 30)
    assert copy.bone_offset_at("arm", 30) == bx(5)
    assert copy.visibility_at(30) == {"hat": False}
    assert copy.keyframe_at(30) == Keyframe(30, "mid") and copy.length == 40
    assert track(0).with_keyframe_duplicated(5, 6) == track(0)  # no keyframe there


def test_keyframes_round_trip_and_old_files_load():
    a = track(0).with_keyframe(Keyframe(3, "contact")).with_keyframe(Keyframe(9, active=False))
    data = a.to_dict()
    assert data["keyframes"] == [{"frame": 3, "name": "contact"}, {"frame": 9, "active": False}]
    assert Animation.from_dict(data) == a
    assert "keyframes" not in track(0).to_dict()


@pytest.fixture
def doc():
    doc = Document.new(200, 200)
    layer = doc.layers()[0]
    layer.append(Rect(id="hand", x=0, y=0, width=10, height=10))
    mouth = Group(id="mouth", switch=True, active="a")
    mouth.append(Rect(id="a", width=5, height=5))
    mouth.append(Rect(id="b", width=5, height=5))
    layer.append(mouth)
    history = History(doc)
    history.execute(add_skeleton(doc, Skeleton(id="sk", bones=(
        Bone(id="arm", length=50, bind=BoneTransform(100, 100)),
    ))))  # fmt: skip
    animation = track(0, 20).with_keyframe(Keyframe(5)).with_keyframe(Keyframe(15))
    history.execute(add_animation(doc, animation))
    return doc


def run(doc, cmd):
    History(doc).execute(cmd)


def posing(doc, frame: int) -> RigState:
    rig = RigState()
    rig.set_pose_mode(True)
    rig.set_animation("a")
    rig.set_frame(frame, doc)
    return rig


def test_posing_between_keyframes_keeps_them_by_default(doc):
    rig = posing(doc, 10)
    assert rig.keyframe_locks == LOCKED
    run(doc, pose_bone(doc, rig, "arm", BoneTransform(100, 100, 45)))
    assert frames(doc.animations[0]) == [0, 5, 10, 15, 20]
    rig.set_keyframe_locks(KeyframeLocks())
    rig.set_frame(12, doc)
    run(doc, pose_bone(doc, rig, "arm", BoneTransform(100, 100, 45)))
    assert frames(doc.animations[0]) == [0, 5, 10, 12, 15, 20]


def test_other_keyed_tracks_use_the_locks(doc):
    run(doc, set_visibility_key(doc, "a", ["hand"], 10, False, LOCKED))
    a = doc.animations[0]
    assert frames(a, "hand", "visibility") == [5, 10, 15]
    assert a.visibility_at(5) == {"hand": True}  # the stored visibility
    run(doc, key_properties(doc, "a", {"opacity": {"hand": 0.5}}, 10, locks=LOCKED))
    a = doc.animations[0]
    assert [k.value for k in a.opacity_tracks["hand"]] == [1.0, 0.5, 1.0]
    rig = posing(doc, 10)
    run(doc, show_in_switch(doc, rig, ["b"]))
    assert doc.animations[0].switch_tracks["mouth"] == (
        SwitchKey(5, "a"), SwitchKey(10, "b"), SwitchKey(15, "a")
    )  # fmt: skip


def test_keyframe_commands(doc):
    run(doc, add_keyframe(doc, "a", 8, "contact"))
    assert doc.animations[0].keyframe_at(8).name == "contact"
    with pytest.raises(AnimationError):
        add_keyframe(doc, "a", 8)
    run(doc, set_keyframe(doc, "a", 8, name="down"))
    run(doc, set_keyframe(doc, "a", 8, active=False))
    assert doc.animations[0].keyframe_at(8) == Keyframe(8, "down", active=False)
    run(doc, move_keyframe(doc, "a", 5, 2))
    assert frames(doc.animations[0]) == [0, 20]  # frame 0 stays, 20 is past keyframe 15
    # The inactive keyframe between 5 and 15 is retimed into [2, 15].
    assert [k.frame for k in doc.animations[0].keyframes] == [2, 6, 15]
    run(doc, duplicate_keyframe(doc, "a", 15, 30))
    assert doc.animations[0].bone_offset_at("arm", 30) == bx(15)
    with pytest.raises(AnimationError):
        duplicate_keyframe(doc, "a", 15, 6)
    run(doc, remove_keyframe(doc, "a", 30, with_keys=True))
    assert frames(doc.animations[0]) == [0, 20] and doc.animations[0].keyframe_at(30) is None
    run(doc, remove_keyframe(doc, "a", 15))
    assert doc.animations[0].keyframe_at(15) is None
    with pytest.raises(AnimationError):
        remove_keyframe(doc, "a", 15)


def test_project_round_trip_keeps_keyframes(doc):
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    assert loaded.animations == doc.animations
