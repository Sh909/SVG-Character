"""Smooth bindings: weights, subdivision and the blend, with no Qt in the way."""

import itertools

import pytest

from chareditor.core.animation import Animation, BoneKey, Interpolation
from chareditor.core.commands.base import CompoundCommand
from chareditor.core.commands.document_cmds import delete_nodes
from chareditor.core.commands.history import History
from chareditor.core.commands.skeleton_cmds import (
    add_skeleton,
    bind_nodes,
    bind_nodes_smooth,
    remove_bones,
    unbind_nodes,
)
from chareditor.core.commands.structure_cmds import group_nodes, ungroup_nodes
from chareditor.core.document import Document
from chareditor.core.elements import Ellipse, Rect
from chareditor.core.geometry.path import PathData, polyline
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.project import serializer
from chareditor.core.rig import animation_display, posed_display, skinned_outlines
from chareditor.core.skeleton import (
    RIGID,
    SMOOTH,
    Binding,
    Bone,
    BoneTransform,
    Pose,
    Skeleton,
    SkeletonError,
)
from chareditor.core.skeleton.skinning import MAX_INFLUENCES, deform, rest_skin, weights_at

ARM = (Point(0, 0), Point(50, 0))
FOREARM = (Point(50, 0), Point(100, 0))


def arm_skeleton() -> Skeleton:
    return (
        Skeleton(id="s")
        .with_bone(Bone(id="upper", length=50.0))
        .with_bone(Bone(id="fore", parent="upper", length=50.0, bind=BoneTransform(x=50.0)))
    )


def scene() -> tuple[Document, History, Rect]:
    """A bar along both bones (y from -5 to 5), bound smoothly."""
    doc = Document.new()
    bar = Rect(id="bar", x=0, y=-5, width=100, height=10)
    doc.layers()[0].append(bar)
    history = History(doc)
    history.execute(add_skeleton(doc, arm_skeleton()))
    history.execute(bind_nodes_smooth(doc, ["bar"], "s"))
    return doc, history, bar


def bend(doc: Document, degrees: float) -> Skeleton:
    """The skeleton with the forearm turned, not stored in the document."""
    skeleton = doc.skeletons[0]
    return skeleton.with_pose(Pose({"fore": BoneTransform(rotation=degrees)}))


# --- weights ---------------------------------------------------------------------------


def test_a_point_on_a_bone_follows_that_bone():
    weights = dict(weights_at(Point(10, 0), (ARM, FOREARM)))
    assert weights[0] > 0.99
    weights = dict(weights_at(Point(90, 0), (ARM, FOREARM)))
    assert weights[1] > 0.99


def test_weights_add_up_to_one():
    for point in (Point(0, 0), Point(50, 3), Point(70, -40), Point(-500, 900)):
        assert sum(w for _i, w in weights_at(point, (ARM, FOREARM))) == pytest.approx(1)


def test_a_point_at_the_joint_follows_both_equally():
    weights = dict(weights_at(Point(50, 5), (ARM, FOREARM)))
    assert weights[0] == pytest.approx(0.5)
    assert weights[1] == pytest.approx(0.5)


def test_weights_change_gradually_across_the_joint():
    fore = [dict(weights_at(Point(x, 5), (ARM, FOREARM)))[1] for x in range(40, 61, 2)]
    assert fore == sorted(fore)
    assert fore[0] < 0.2
    assert fore[-1] > 0.8
    assert all(b - a < 0.25 for a, b in itertools.pairwise(fore))


def test_only_the_nearest_bones_count():
    capsules = tuple((Point(i * 10.0, 0), Point(i * 10.0, 5)) for i in range(10))
    weights = weights_at(Point(0, 0), capsules)
    assert len(weights) == MAX_INFLUENCES
    assert weights[0][0] == 0


def test_a_zero_length_bone_does_not_divide_by_zero():
    point = Point(1, 1)
    assert weights_at(point, ((point, point),))[0][1] == pytest.approx(1)


# --- deform ----------------------------------------------------------------------------


def square(size: float = 100.0) -> PathData:
    corners = [Point(0, 0), Point(size, 0), Point(size, size), Point(0, size)]
    return PathData((polyline(corners, closed=True),))


def test_identity_deltas_keep_the_shape():
    outline = square()
    bent = deform(rest_skin(outline, (ARM,)), [Transform()])
    assert bent.bbox() == outline.bbox()
    assert bent.subpaths[0].closed


def test_one_bone_moves_everything_rigidly():
    bent = deform(rest_skin(square(), (ARM,)), [Transform.translate(7, 9)])
    box = bent.bbox()
    assert (box.x, box.y, box.width, box.height) == (7, 9, 100, 100)


def test_long_segments_get_subdivided_so_they_can_bend():
    skin = rest_skin(square(), (ARM, FOREARM))
    cubics = sum(count for count, _closed in skin.shape)
    assert cubics >= 4 * 8  # a piece of a quarter of a bone, 12.5 long


def test_segments_shorter_than_a_piece_stay_whole():
    tiny = PathData((polyline([Point(0, 0), Point(1, 0)]),))
    assert rest_skin(tiny, (ARM,)).shape == ((1, False),)


def test_subdivision_is_capped():
    huge = PathData((polyline([Point(0, 0), Point(1e6, 0)]),))
    assert rest_skin(huge, (ARM,)).shape[0][0] <= 32


def test_open_and_several_subpaths_keep_their_structure():
    two = PathData(
        (
            polyline([Point(0, 0), Point(60, 0)]),
            polyline([Point(0, 5), Point(60, 5), Point(60, 9)], closed=True),
        )
    )
    bent = deform(rest_skin(two, (ARM,)), [Transform.translate(1, 1)])
    assert [s.closed for s in bent.subpaths] == [False, True]


def test_rest_skin_is_cached_for_the_same_input():
    assert rest_skin(square(), (ARM,)) is rest_skin(square(), (ARM,))


# --- bending art -----------------------------------------------------------------------


def test_the_far_end_goes_with_its_bone_and_the_near_end_stays():
    doc, _h, _bar = scene()
    bent = skinned_outlines(doc, [bend(doc, 90)])["bar"].bbox()
    # Upper part still along x up to the joint; forearm now pointing down to y = 50.
    assert bent.x == pytest.approx(0, abs=0.5)
    assert bent.y == pytest.approx(-5, abs=1.5)
    assert bent.y + bent.height == pytest.approx(50, abs=1)
    assert bent.x + bent.width == pytest.approx(55, abs=3)


def test_a_long_shape_follows_every_joint_it_crosses():
    """One cubic has only two handles: without subdividing, a side of a shape over four
    bones could not go through all of the bones' posed joints."""
    bones = Skeleton(id="s").with_bone(Bone(id="b0", length=100.0))
    for k in range(1, 4):
        bones = bones.with_bone(
            Bone(id=f"b{k}", parent=f"b{k - 1}", length=100.0, bind=BoneTransform(x=100.0))
        )
    doc = Document.new(600, 600)
    doc.layers()[0].append(Rect(id="tube", x=0, y=-10, width=400, height=20))
    history = History(doc)
    history.execute(add_skeleton(doc, bones))
    history.execute(bind_nodes_smooth(doc, ["tube"], "s"))
    posed = doc.skeletons[0].with_pose(
        Pose({f"b{k}": BoneTransform(rotation=40.0) for k in range(1, 4)})
    )
    outline = skinned_outlines(doc, [posed])["tube"]
    samples = outline.subpaths[0].flatten(0.5)
    for k in range(1, 4):
        joint = posed.world_transforms(True)[f"b{k}"].map((0.0, 0.0))
        nearest = min(joint.distance_to(p) for p in samples)
        # Half the thickness of the tube; a single cubic strays to about 39.
        assert nearest < 11.0, f"the outline left joint {k}: {nearest:.1f} away"


def test_bending_keeps_one_closed_outline():
    doc, _h, _bar = scene()
    bent = skinned_outlines(doc, [bend(doc, 90)])["bar"]
    assert len(bent.subpaths) == 1
    assert bent.subpaths[0].closed


def test_the_art_itself_never_changes():
    doc, _h, bar = scene()
    skinned_outlines(doc, [bend(doc, 45)])
    assert (bar.x, bar.y, bar.width, bar.height) == (0, -5, 100, 10)
    assert bar.transform.is_identity()


def test_at_rest_nothing_is_bent():
    doc, _h, _bar = scene()
    assert skinned_outlines(doc, doc.skeletons) == {}
    assert posed_display(doc).is_rest()


def test_any_kind_of_element_bends():
    doc = Document.new()
    doc.layers()[0].append(Ellipse(id="e", cx=50, cy=0, rx=50, ry=5))
    history = History(doc)
    history.execute(add_skeleton(doc, arm_skeleton()))
    history.execute(bind_nodes_smooth(doc, ["e"], "s"))
    assert "e" in skinned_outlines(doc, [bend(doc, 30)])


def test_the_result_is_in_local_coordinates_of_a_transformed_element():
    """The same place on the page, whether the geometry or the transform puts it there."""
    doc, _h, bar = scene()
    plain = skinned_outlines(doc, [bend(doc, 90)])["bar"].bbox()
    bar.x, bar.y, bar.width, bar.height = 0.0, -2.5, 50.0, 5.0
    bar.transform = Transform.scale(2)
    local = skinned_outlines(doc, [bend(doc, 90)])["bar"].bbox()
    assert local.width * 2 == pytest.approx(plain.width)
    assert local.height * 2 == pytest.approx(plain.height)
    assert local.y * 2 == pytest.approx(plain.y)


def test_a_chosen_bone_list_limits_who_bends_it():
    doc, history, _bar = scene()
    history.execute(bind_nodes_smooth(doc, ["bar"], "s", ("upper",)))
    assert "bar" not in skinned_outlines(doc, doc.skeletons)
    box = skinned_outlines(doc, [bend(doc, 90)])["bar"].bbox()
    assert box.width == pytest.approx(100)  # the forearm does not count


def test_a_singular_element_is_left_alone():
    doc, _h, bar = scene()
    bar.transform = Transform(a=0, b=0, c=0, d=0, e=0, f=0)
    assert "bar" not in skinned_outlines(doc, [bend(doc, 90)])


def test_a_group_bends_all_that_is_inside():
    doc = Document.new()
    layer = doc.layers()[0]
    layer.append(Rect(id="a", x=0, y=-5, width=50, height=10))
    layer.append(Rect(id="b", x=50, y=-5, width=50, height=10))
    history = History(doc)
    cmd, group_id = group_nodes(doc, ["a", "b"])
    history.execute(cmd)
    history.execute(add_skeleton(doc, arm_skeleton()))
    history.execute(bind_nodes_smooth(doc, [group_id], "s"))
    assert set(skinned_outlines(doc, [bend(doc, 90)])) == {"a", "b"}


# --- display ---------------------------------------------------------------------------


def test_animations_bend_it_frame_by_frame():
    doc, _h, _bar = scene()
    keys = (
        BoneKey(0, BoneTransform(), Interpolation.LINEAR),
        BoneKey(10, BoneTransform(rotation=90), Interpolation.LINEAR),
    )
    animation = Animation(id="a", length=11, bone_tracks={"fore": keys})
    display = animation_display(doc, animation, 10)
    assert display.deformed["bar"].bbox().height > 40
    halfway = animation_display(doc, animation, 5).deformed["bar"].bbox()
    assert 10 < halfway.height < display.deformed["bar"].bbox().height


def test_rigid_and_smooth_mix():
    doc, history, _bar = scene()
    hand = Rect(id="hand", x=95, y=-3, width=10, height=6)
    doc.layers()[0].append(hand)
    history.execute(bind_nodes(doc, ["hand"], "fore"))
    display = posed_display(doc, [bend(doc, 90)])
    assert "bar" in display.deformed
    assert "hand" not in display.deformed
    assert "hand" in display.deltas
    assert "bar" not in display.deltas


# --- the binding -----------------------------------------------------------------------


def test_binding_round_trip_and_defaults():
    smooth = Binding("n", "b", SMOOTH, ("b", "c"))
    assert Binding.from_dict(smooth.to_dict()) == smooth
    rigid = Binding("n", "b")
    assert "bones" not in rigid.to_dict()
    # A file from before smooth bindings.
    assert Binding.from_dict({"node": "n", "bone": "b"}) == Binding("n", "b", RIGID, ())


def test_the_project_file_keeps_it_and_opens_old_ones():
    doc, _h, _bar = scene()
    data = serializer.document_to_dict(doc)
    again = serializer.document_from_dict(data)
    assert again.skeletons[0].binding_for("bar").kind == SMOOTH
    assert "bar" in skinned_outlines(again, [bend(again, 90)])


def test_binding_again_replaces_the_kind():
    doc, history, _bar = scene()
    history.execute(bind_nodes(doc, ["bar"], "fore"))
    assert doc.skeletons[0].binding_for("bar").kind == RIGID
    assert skinned_outlines(doc, [bend(doc, 90)]) == {}
    history.undo()
    assert doc.skeletons[0].binding_for("bar").kind == SMOOTH


def test_unbind_and_undo():
    doc, history, _bar = scene()
    history.execute(unbind_nodes(doc, ["bar"]))
    assert skinned_outlines(doc, [bend(doc, 90)]) == {}
    history.undo()
    assert "bar" in skinned_outlines(doc, [bend(doc, 90)])


def test_refused_inside_a_bound_object():
    doc = Document.new()
    layer = doc.layers()[0]
    layer.append(Rect(id="a", width=5, height=5))
    history = History(doc)
    cmd, group_id = group_nodes(doc, ["a"])
    history.execute(cmd)
    history.execute(add_skeleton(doc, arm_skeleton()))
    history.execute(bind_nodes_smooth(doc, [group_id], "s"))
    with pytest.raises(SkeletonError, match="inside a bound"):
        bind_nodes_smooth(doc, ["a"], "s")
    with pytest.raises(SkeletonError, match="inside a bound"):
        bind_nodes(doc, ["a"], "upper")


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ((["bar"], "ghost"), "No skeleton"),
        ((["bar"], "s", ("ghost",)), "not a bone"),
        (([], "s"), "Select objects"),
    ],
)
def test_bad_smooth_binds(args, message):
    doc, _h, _bar = scene()
    with pytest.raises(SkeletonError, match=message):
        bind_nodes_smooth(doc, *args)


def test_a_skeleton_with_no_bones_cannot_bind():
    doc = Document.new()
    doc.layers()[0].append(Rect(id="a", width=5, height=5))
    History(doc).execute(add_skeleton(doc, Skeleton(id="empty")))
    with pytest.raises(SkeletonError, match="no bones"):
        bind_nodes_smooth(doc, ["a"], "empty")


def test_removing_a_bone_keeps_the_binding_while_bones_are_left():
    doc, history, _bar = scene()
    history.execute(remove_bones(doc, ["fore"]))
    binding = doc.skeletons[0].binding_for("bar")
    assert binding is not None and binding.kind == SMOOTH


def test_removing_the_bone_it_is_listed_under_moves_it_to_another():
    doc = Document.new()
    doc.layers()[0].append(Rect(id="a", width=5, height=5))
    two = (
        Skeleton(id="s")
        .with_bone(Bone(id="x", length=10.0))
        .with_bone(Bone(id="y", length=10.0, bind=BoneTransform(y=30.0)))
    )
    history = History(doc)
    history.execute(add_skeleton(doc, two))
    history.execute(bind_nodes_smooth(doc, ["a"], "s"))
    assert doc.skeletons[0].binding_for("a").bone_id == "x"
    history.execute(remove_bones(doc, ["x"]))
    assert doc.skeletons[0].binding_for("a").bone_id == "y"


def test_removing_every_bone_drops_the_binding():
    doc, history, _bar = scene()
    history.execute(remove_bones(doc, ["upper"]))  # with its child
    assert doc.skeletons[0].binding_for("bar") is None


def test_removing_all_its_chosen_bones_drops_the_binding():
    doc, history, _bar = scene()
    history.execute(bind_nodes_smooth(doc, ["bar"], "s", ("fore",)))
    history.execute(remove_bones(doc, ["fore"]))
    assert doc.skeletons[0].binding_for("bar") is None


def test_ungrouping_passes_the_smooth_binding_to_the_children():
    doc = Document.new()
    layer = doc.layers()[0]
    layer.append(Rect(id="a", width=5, height=5))
    layer.append(Rect(id="b", x=9, width=5, height=5))
    history = History(doc)
    cmd, group_id = group_nodes(doc, ["a", "b"])
    history.execute(cmd)
    history.execute(add_skeleton(doc, arm_skeleton()))
    history.execute(bind_nodes_smooth(doc, [group_id], "s", ("fore",)))
    cmd, _released = ungroup_nodes(doc, [group_id])
    history.execute(cmd)
    for node_id in ("a", "b"):
        binding = doc.skeletons[0].binding_for(node_id)
        assert binding.kind == SMOOTH and binding.bones == ("fore",)


def test_a_deleted_object_is_skipped():
    doc, history, _bar = scene()
    cmd: CompoundCommand = delete_nodes(doc, ["bar"])
    history.execute(cmd)
    assert skinned_outlines(doc, [bend(doc, 90)]) == {}
