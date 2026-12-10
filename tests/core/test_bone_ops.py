"""Armature edits at rest."""

import pytest

from chareditor.core.skeleton import Bone, BoneTransform, Skeleton, SkeletonError
from chareditor.core.skeleton.bone_ops import (
    duplicated,
    extruded,
    flipped,
    is_connected,
    mirror_name,
    mirrored_offsets,
    subdivided,
    symmetrized,
    unique_name,
    with_length,
)


def arm() -> Skeleton:
    """upper -> fore -> hand along +x from (100, 50), each 50 long."""
    return (
        Skeleton(id="s")
        .with_bone(Bone(id="upper", name="upper", length=50.0, bind=BoneTransform(x=100.0, y=50.0)))
        .with_bone(
            Bone(id="fore", name="fore", parent="upper", length=50.0, bind=BoneTransform(x=50.0))
        )
        .with_bone(
            Bone(id="hand", name="hand", parent="fore", length=50.0, bind=BoneTransform(x=50.0))
        )
    )


def head(skeleton, bone_id):
    return skeleton.world_transforms(False)[bone_id].map((0.0, 0.0))


def tip(skeleton, bone_id):
    return skeleton.get_bone(bone_id).tip(skeleton.world_transforms(False)[bone_id])


def close(a, b):
    return a.x == pytest.approx(b[0], abs=1e-6) and a.y == pytest.approx(b[1], abs=1e-6)


# --- names ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "other"),
    [("arm.L", "arm.R"), ("arm.R", "arm.L"), ("leg_l", "leg_r"), ("a-L", "a-R"), ("spine", None),
     ("L", None), ("arm.L.001", None)],
)  # fmt: skip
def test_mirror_name(name, other):
    assert mirror_name(name) == other


def test_unique_name_numbers_like_blender():
    skeleton = arm()
    assert unique_name(skeleton, "new") == "new"
    assert unique_name(skeleton, "upper") == "upper.001"
    named = skeleton.with_bone(Bone(id="x", name="upper.001"))
    assert unique_name(named, "upper") == "upper.002"
    assert unique_name(named, "upper.001") == "upper.002"


# --- length -----------------------------------------------------------------------------


def test_with_length_keeps_children_on_the_tip():
    edited = with_length(arm(), "upper", 80.0)
    assert close(tip(edited, "upper"), (180, 50))
    assert close(head(edited, "fore"), (180, 50))


def test_with_length_leaves_a_free_child_where_it_is():
    skeleton = arm().with_bone(Bone(id="free", parent="upper", bind=BoneTransform(x=10.0, y=20.0)))
    edited = with_length(skeleton, "upper", 80.0)
    assert close(head(edited, "free"), (110, 70))


def test_with_length_has_a_minimum():
    assert with_length(arm(), "upper", 0.0).get_bone("upper").length > 0


# --- extrude and duplicate ---------------------------------------------------------------


def test_extrude_goes_on_from_the_tip():
    edited, new = extruded(arm(), "hand")
    assert new.parent == "hand"
    assert is_connected(new, edited.get_bone("hand"))
    assert close(head(edited, new.id), (250, 50))
    assert close(tip(edited, new.id), (275, 50))
    assert new.name == "hand.001"


def test_duplicate_copies_the_children_on_the_same_parent():
    edited, new = duplicated(arm(), "fore")
    assert new.parent == "upper"
    assert new.id != "fore"
    assert len(edited.bones) == 5
    copies = edited.children(new.id)
    assert len(copies) == 1
    assert copies[0].name == "hand.001"
    assert close(head(edited, copies[0].id), (200, 50))


def test_duplicate_leaves_the_original_and_its_bindings():
    skeleton = arm().with_binding("art", "fore")
    edited, new = duplicated(skeleton, "fore")
    assert edited.bound_nodes("fore") == ["art"]
    assert edited.bound_nodes(new.id) == []


def test_duplicate_a_root():
    edited, new = duplicated(arm(), "upper")
    assert new.parent is None
    assert len(edited.children(None)) == 2


# --- subdivide --------------------------------------------------------------------------


def test_subdivide_covers_the_same_line():
    edited = subdivided(arm(), "fore")
    assert edited.get_bone("fore").length == 25
    piece = edited.children("fore")[0]
    assert close(head(edited, piece.id), (175, 50))
    assert close(tip(edited, piece.id), (200, 50))


def test_subdivide_moves_children_to_the_last_piece_in_place():
    edited = subdivided(arm(), "fore", 3)
    hand = edited.get_bone("hand")
    assert hand.parent not in ("fore", None)
    assert close(head(edited, "hand"), (200, 50))
    assert close(tip(edited, "hand"), (250, 50))
    assert len(edited.bones) == 5


def test_subdivide_keeps_a_free_child_in_place():
    skeleton = arm().with_bone(Bone(id="free", parent="fore", bind=BoneTransform(x=10.0, y=20.0)))
    edited = subdivided(skeleton, "fore")
    assert close(head(edited, "free"), (160, 70))


def test_subdivide_needs_two_parts():
    with pytest.raises(SkeletonError):
        subdivided(arm(), "fore", 1)


def test_subdivide_keeps_bindings_on_the_first_piece():
    skeleton = arm().with_binding("art", "fore")
    assert subdivided(skeleton, "fore").bound_nodes("fore") == ["art"]


# --- switch direction ---------------------------------------------------------------------


def test_flipped_swaps_head_and_tail():
    edited = flipped(arm(), "fore")
    assert close(head(edited, "fore"), (200, 50))
    assert close(tip(edited, "fore"), (150, 50))
    assert edited.get_bone("fore").length == 50


def test_flipped_keeps_its_children_in_place():
    edited = flipped(arm(), "fore")
    assert close(head(edited, "hand"), (200, 50))
    assert close(tip(edited, "hand"), (250, 50))


def test_flipped_a_root():
    edited = flipped(arm(), "upper")
    assert close(head(edited, "upper"), (150, 50))
    assert close(tip(edited, "upper"), (100, 50))
    assert close(head(edited, "fore"), (150, 50))


def test_flipping_twice_is_the_same():
    edited = flipped(flipped(arm(), "fore"), "fore")
    assert close(head(edited, "fore"), (150, 50))
    assert close(tip(edited, "hand"), (250, 50))


# --- symmetrize ---------------------------------------------------------------------------


def body() -> Skeleton:
    """A spine at x = 100, an arm to the right called .L with a forearm."""
    return (
        Skeleton(id="s")
        .with_bone(
            Bone(
                id="spine",
                name="spine",
                length=50.0,
                bind=BoneTransform(x=100.0, y=50.0, rotation=90.0),
            )
        )
        .with_bone(
            Bone(
                id="arm",
                name="arm.L",
                parent="spine",
                length=40.0,
                bind=BoneTransform(x=10.0, y=-20.0, rotation=-90.0),
            )
        )
        .with_bone(
            Bone(id="fore", name="fore.L", parent="arm", length=30.0, bind=BoneTransform(x=40.0))
        )
    )


def by_name(skeleton, name):
    return next(b for b in skeleton.bones if b.name == name)


def test_symmetrize_creates_the_other_side():
    edited = symmetrized(body(), "arm")
    right = by_name(edited, "arm.R")
    left_head, left_tip = head(edited, "arm"), tip(edited, "arm")
    assert close(head(edited, right.id), (200 - left_head.x, left_head.y))
    assert close(tip(edited, right.id), (200 - left_tip.x, left_tip.y))
    assert right.parent == "spine"  # in the middle of the body: the same parent


def test_symmetrize_takes_the_children_and_their_mirrored_parent():
    edited = symmetrized(body(), "arm")
    fore = by_name(edited, "fore.R")
    assert fore.parent == by_name(edited, "arm.R").id
    assert fore.length == 30


def test_symmetrize_again_moves_the_existing_bones():
    once = symmetrized(body(), "arm")
    moved = once.with_bone(replace_length(once.get_bone("arm"), 60.0))
    again = symmetrized(moved, "arm")
    assert len(again.bones) == len(once.bones)
    assert by_name(again, "arm.R").length == 60


def replace_length(bone, length):
    from dataclasses import replace

    return replace(bone, length=length)


def test_symmetrize_needs_a_side_in_the_name():
    with pytest.raises(SkeletonError, match=r"arm\.L"):
        symmetrized(arm(), "upper")


def test_symmetrize_from_a_middle_bone_mirrors_its_children_with_a_side():
    edited = symmetrized(body(), "spine")
    assert by_name(edited, "arm.R").parent == "spine"
    assert len(edited.bones) == 5


def test_symmetrize_works_from_the_right_too():
    skeleton = (
        Skeleton(id="s")
        .with_bone(Bone(id="spine", name="spine", bind=BoneTransform(x=100.0)))
        .with_bone(
            Bone(
                id="r",
                name="arm.R",
                parent="spine",
                length=20.0,
                bind=BoneTransform(x=-30.0, rotation=180.0),
            )
        )
    )
    edited = symmetrized(skeleton, "r")
    left = by_name(edited, "arm.L")
    assert head(edited, left.id).x == pytest.approx(200 - head(edited, "r").x)


# --- a mirrored pose ----------------------------------------------------------------------


def test_mirrored_offsets_swap_sides_and_turn_the_other_way():
    skeleton = symmetrized(body(), "arm")
    right = by_name(skeleton, "arm.R").id
    flipped_pose = mirrored_offsets(skeleton, {"arm": BoneTransform(rotation=30.0)})
    assert set(flipped_pose) == {right}
    assert flipped_pose[right].rotation == -30


def test_mirrored_offsets_of_a_middle_bone_stay_on_it():
    flipped_pose = mirrored_offsets(body(), {"spine": BoneTransform(x=5.0, y=2.0, rotation=10.0)})
    assert flipped_pose["spine"] == BoneTransform(x=-5.0, y=2.0, rotation=-10.0)


def test_mirrored_offsets_really_mirror_on_the_page():
    """The pasted pose must be the mirror image of the copied one on the page."""
    skeleton = symmetrized(body(), "arm")
    right = by_name(skeleton, "arm.R").id
    offsets = {
        "arm": BoneTransform(rotation=35.0),
        "fore": BoneTransform(rotation=-20.0, x=4.0, y=3.0),
    }
    from chareditor.core.skeleton import Pose

    posed = skeleton.with_pose(Pose(offsets))
    mirrored = skeleton.with_pose(Pose(mirrored_offsets(skeleton, offsets)))
    fore_r = by_name(skeleton, "fore.R").id
    for left_id, right_id in (("arm", right), ("fore", fore_r)):
        a = posed.world_transforms(True)[left_id].map((0.0, 0.0))
        b = mirrored.world_transforms(True)[right_id].map((0.0, 0.0))
        assert b.x == pytest.approx(200 - a.x, abs=1e-6)
        assert b.y == pytest.approx(a.y, abs=1e-6)
        tip_a = posed.get_bone(left_id).tip(posed.world_transforms(True)[left_id])
        tip_b = mirrored.get_bone(right_id).tip(mirrored.world_transforms(True)[right_id])
        assert tip_b.x == pytest.approx(200 - tip_a.x, abs=1e-6)
        assert tip_b.y == pytest.approx(tip_a.y, abs=1e-6)
