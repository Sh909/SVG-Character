import math

import pytest

from chareditor.core.commands.history import History
from chareditor.core.commands.skeleton_cmds import (
    add_bone,
    add_skeleton,
    bind_nodes,
    remove_bones,
    remove_skeleton,
    reparent_bone,
    reset_pose,
    set_bone,
    set_pose_bone,
    unbind_nodes,
)
from chareditor.core.document import Document, Group
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.project import serializer
from chareditor.core.rig import binding_of, display_world, find_bone, node_deltas
from chareditor.core.skeleton import Bone, BoneTransform, Pose, Skeleton, SkeletonError


def approx_point(p, x, y):
    return p.x == pytest.approx(x, abs=1e-9) and p.y == pytest.approx(y, abs=1e-9)


def arm() -> Skeleton:
    """Shoulder at (100, 100) pointing right, elbow at its tip, hand at the elbow's tip."""
    return Skeleton(
        id="sk",
        bones=(
            Bone(id="shoulder", length=40, bind=BoneTransform(100, 100)),
            Bone(id="elbow", parent="shoulder", length=30, bind=BoneTransform(40, 0)),
            Bone(id="hand", parent="elbow", length=10, bind=BoneTransform(30, 0)),
        ),
    )


def test_forward_kinematics_three_levels():
    sk = arm()
    world = sk.world_transforms(posed=False)
    assert approx_point(world["hand"].map((0, 0)), 170, 100)
    posed = sk.with_pose(Pose({"shoulder": BoneTransform(0, 0, 90)}))  # offset from the bind
    world = posed.world_transforms()
    # Rotating the shoulder 90° (clockwise on screen) points the arm down.
    assert approx_point(world["elbow"].map((0, 0)), 100, 140)
    assert approx_point(world["hand"].map((0, 0)), 100, 170)
    bent = posed.with_pose(posed.pose.with_offset("elbow", BoneTransform(0, 0, -90)))
    world = bent.world_transforms()
    assert approx_point(world["hand"].map((0, 0)), 130, 140)
    assert approx_point(bent.get_bone("hand").tip(world["hand"]), 140, 140)
    # The bind pose is untouched.
    assert approx_point(bent.world_transforms(False)["hand"].map((0, 0)), 170, 100)


def test_scale_and_missing_parent_make_roots():
    sk = Skeleton(bones=(
        Bone(id="a", bind=BoneTransform(0, 0, 0, 2, 2)),
        Bone(id="b", parent="a", bind=BoneTransform(10, 0)),
        Bone(id="orphan", parent="gone", bind=BoneTransform(5, 5)),
    ))  # fmt: skip
    world = sk.world_transforms()
    assert approx_point(world["b"].map((0, 0)), 20, 0)
    assert approx_point(world["orphan"].map((0, 0)), 5, 5)
    assert [b.id for b in sk.children(None)] == ["a", "orphan"]


def test_edits_cycles_removal_and_reparent():
    sk = arm()
    with pytest.raises(SkeletonError):
        sk.with_bone(Bone(id="shoulder", parent="hand"))
    with pytest.raises(SkeletonError):
        sk.with_bone(Bone(id="x", parent="nope"))
    sk = sk.with_binding("rect", "hand").with_pose(Pose({"hand": BoneTransform(0, 0, 45)}))
    trimmed = sk.without_bones(["elbow"])
    assert [b.id for b in trimmed.bones] == ["shoulder"]
    assert trimmed.bindings == () and trimmed.pose.is_rest()
    # Reparenting keeps the bone where it is, at rest and posed.
    before = sk.world_transforms(False)["hand"], sk.world_transforms(True)["hand"]
    moved = sk.reparented("hand", "shoulder")
    assert moved.get_bone("hand").parent == "shoulder"
    assert moved.world_transforms(False)["hand"].almost_equal(before[0], 1e-6)
    assert moved.world_transforms(True)["hand"].almost_equal(before[1], 1e-6)
    root = moved.reparented("hand", None)
    assert root.get_bone("hand").parent is None
    assert approx_point(root.get_bone("hand").bind.matrix().map((0, 0)), 170, 100)


@pytest.fixture
def doc():
    doc = Document.new(300, 300)
    layer = doc.layers()[0]
    layer.append(Rect(id="upper", x=100, y=90, width=40, height=20))
    layer.append(Group(id="forearm", children=[Rect(id="lower", x=140, y=90, width=30, height=20)]))
    History(doc).execute(add_skeleton(doc, arm()))
    return doc


def run(doc, cmd):
    history = History(doc)
    history.execute(cmd)
    return history


def test_bound_nodes_follow_their_bones_without_changing_the_art(doc):
    run(doc, bind_nodes(doc, ["upper"], "shoulder"))
    run(doc, bind_nodes(doc, ["forearm"], "elbow"))
    assert binding_of(doc, "forearm")[1] == "elbow"
    assert node_deltas(doc) == {}  # rest pose: nothing moves
    run(doc, set_pose_bone(doc, "shoulder", BoneTransform(100, 100, 90)))
    deltas = node_deltas(doc)
    upper, lower = doc.get("upper"), doc.get("lower")
    # The upper arm (100..140 along x) now hangs down from the shoulder.
    corner = display_world(upper, deltas).map((140, 100))
    assert approx_point(corner, 100, 140)
    # The forearm group follows the elbow, and its child with it.
    assert approx_point(display_world(lower, deltas).map((170, 100)), 100, 170)
    assert upper.x == 100 and upper.transform.is_identity()  # art unchanged
    run(doc, reset_pose(doc))
    assert node_deltas(doc) == {}


def test_bind_rules_and_unbind(doc):
    with pytest.raises(SkeletonError):
        bind_nodes(doc, ["forearm", "lower"], "elbow")  # group and its child
    run(doc, bind_nodes(doc, ["forearm"], "elbow"))
    with pytest.raises(SkeletonError):
        bind_nodes(doc, ["lower"], "hand")  # inside a bound group
    # Rebinding moves the binding (one per node, also across skeletons).
    other = Skeleton(id="other", bones=(Bone(id="tail"),))
    run(doc, add_skeleton(doc, other))
    run(doc, bind_nodes(doc, ["forearm"], "tail"))
    assert binding_of(doc, "forearm")[0].id == "other"
    assert doc.skeletons[0].bindings == ()
    run(doc, unbind_nodes(doc, ["forearm"]))
    assert binding_of(doc, "forearm") is None
    with pytest.raises(SkeletonError):
        bind_nodes(doc, ["upper"], "nope")


def test_commands_undo_and_bone_edits(doc):
    history = run(doc, add_bone(doc, "sk", Bone(id="finger", parent="hand", length=5)))
    assert find_bone(doc, "finger") is not None
    history.undo()
    assert find_bone(doc, "finger") is None
    _, shoulder = find_bone(doc, "shoulder")
    run(doc, set_bone(doc, Bone(id="shoulder", name="Shoulder", length=45,
                                bind=shoulder.bind)))  # fmt: skip
    assert find_bone(doc, "shoulder")[1].name == "Shoulder"
    run(doc, reparent_bone(doc, "hand", "shoulder"))
    assert find_bone(doc, "hand")[1].parent == "shoulder"
    run(doc, remove_bones(doc, ["elbow"]))
    assert find_bone(doc, "elbow") is None and find_bone(doc, "hand") is not None
    run(doc, remove_skeleton(doc, "sk"))
    assert doc.skeletons == []


def test_project_round_trip(doc):
    run(doc, bind_nodes(doc, ["forearm"], "elbow"))
    run(doc, set_pose_bone(doc, "elbow", BoneTransform(40, 0, -30, 1, 1)))
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    (sk,) = loaded.skeletons
    assert sk == doc.skeletons[0]
    assert sk.pose.get(sk.get_bone("elbow")).rotation == -30
    # Old files without skeletons still load.
    data = serializer.document_to_dict(Document.new())
    del data["document"]["skeletons"]
    assert serializer.document_from_dict(data).skeletons == []


def test_bone_transform_matrix_round_trip():
    t = BoneTransform(3, 4, 30, 2, 0.5)
    back = BoneTransform.from_matrix(t.matrix())
    assert back.rotation == pytest.approx(30)
    assert (back.scale_x, back.scale_y) == (pytest.approx(2), pytest.approx(0.5))
    assert t.matrix().map((1, 0)) == pytest.approx(
        Point(3 + 2 * math.cos(math.radians(30)), 4 + 2 * math.sin(math.radians(30)))
    )
    assert Transform.translate(3, 4).almost_equal(BoneTransform(3, 4).matrix())
