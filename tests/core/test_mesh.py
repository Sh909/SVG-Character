"""The mesh: its grid, its interpolation, what it does to outlines, and its commands."""

from dataclasses import replace

import pytest

from chareditor.core.animation import Animation, BoneKey, Interpolation, MeshKey
from chareditor.core.commands.animation_cmds import add_animation, set_key_interpolation
from chareditor.core.commands.document_cmds import transform_nodes
from chareditor.core.commands.history import History
from chareditor.core.commands.mesh_cmds import (
    MeshError,
    apply_mesh,
    create_mesh,
    key_mesh,
    remove_mesh,
    resize_mesh,
    set_mesh_offsets,
)
from chareditor.core.commands.skeleton_cmds import add_skeleton, bind_nodes, bind_nodes_smooth
from chareditor.core.commands.structure_cmds import StructureError, group_nodes, ungroup_nodes
from chareditor.core.document import Document
from chareditor.core.elements import Ellipse, Path, Rect
from chareditor.core.geometry.path import PathData, polyline
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.mesh import Mesh, deform_outline
from chareditor.core.project import serializer
from chareditor.core.rig import animation_display, posed_display
from chareditor.core.skeleton import Bone, BoneTransform, Pose, Skeleton

BOX = BBox(0.0, 0.0, 100.0, 100.0)


def moved(mesh: Mesh, row: int, col: int, x: float, y: float) -> Mesh:
    offsets = list(mesh.offsets)
    offsets[mesh.index(row, col)] = Point(x, y)
    return Mesh(mesh.rows, mesh.cols, mesh.box, tuple(offsets), mesh.transform)


def scene():
    doc = Document.new(300, 300)
    rect = Rect(id="r", x=0, y=0, width=100, height=100)
    doc.layers()[0].append(rect)
    return doc, History(doc), rect


def mesh_of(doc, node_id="r"):
    return doc.get(node_id).mesh


# --- the grid ---------------------------------------------------------------------------


def test_a_new_mesh_is_at_rest_with_a_point_per_corner():
    mesh = Mesh.create(BOX, 2, 3)
    assert mesh.is_rest()
    assert len(mesh.offsets) == 12
    assert mesh.rest_point(0, 0) == Point(0, 0)
    assert mesh.rest_point(2, 3) == Point(100, 100)
    assert mesh.rest_point(1, 1).x == pytest.approx(100 / 3)


def test_the_grid_is_kept_within_limits():
    assert Mesh.create(BOX, 0, -3).rows == 1
    assert Mesh.create(BOX, 999, 2).rows == 32


def test_a_flat_box_still_makes_a_mesh():
    assert Mesh.create(BBox(0, 0, 0, 10)).box.width > 0


def test_round_trip():
    mesh = moved(Mesh.create(BOX, 2, 2), 1, 1, 3, 4).transformed(Transform.translate(5, 6))
    assert Mesh.from_dict(mesh.to_dict()) == mesh


@pytest.mark.parametrize(
    "data",
    [
        {"rows": 1, "cols": 1, "box": [0, 0, 1, 1], "offsets": [[0, 0]]},
        {"rows": 0, "cols": 1, "box": [0, 0, 1, 1], "offsets": []},
    ],
)
def test_a_damaged_mesh_is_refused(data):
    with pytest.raises(ValueError, match="offset"):
        Mesh.from_dict(data)


# --- the interpolation ------------------------------------------------------------------


def test_the_deformation_goes_through_a_moved_point():
    mesh = moved(Mesh.create(BOX, 2, 2), 1, 1, 10, -5)
    assert mesh.offset_at(Point(50, 50)) == Point(10, -5)


def test_other_points_of_the_grid_do_not_move():
    mesh = moved(Mesh.create(BOX, 2, 2), 1, 1, 10, -5)
    for point in (Point(0, 0), Point(100, 0), Point(50, 0), Point(100, 50), Point(50, 100)):
        d = mesh.offset_at(point)
        assert d.x == pytest.approx(0, abs=1e-9)
        assert d.y == pytest.approx(0, abs=1e-9)


def test_it_falls_off_smoothly_with_no_crease_at_the_grid_lines():
    """At the next line of the grid the slope must be the same on both sides. A cell by cell
    (bilinear) mapping would turn sharply there, which is the crease this avoids."""
    mesh = moved(Mesh.create(BOX, 4, 4), 1, 1, 10, 0)
    y = mesh.rest_point(1, 1).y
    line = mesh.rest_point(1, 2).x
    step = 0.05
    before = mesh.offset_at(Point(line, y)).x - mesh.offset_at(Point(line - step, y)).x
    after = mesh.offset_at(Point(line + step, y)).x - mesh.offset_at(Point(line, y)).x
    assert before != pytest.approx(0, abs=1e-6)  # it really is falling off here
    assert after == pytest.approx(before, rel=0.05)


def test_outside_the_box_the_edge_holds():
    mesh = moved(Mesh.create(BOX, 2, 2), 0, 0, 7, 8)
    assert mesh.offset_at(Point(-50, -50)) == Point(7, 8)


def test_resampling_keeps_the_deformation():
    mesh = moved(Mesh.create(BOX, 2, 2), 1, 1, 10, -5)
    fine = mesh.resampled(4, 4)
    assert fine.rows == 4
    assert fine.offset_at(Point(50, 50)).x == pytest.approx(10)
    assert fine.offset_at(Point(25, 50)).x == pytest.approx(mesh.offset_at(Point(25, 50)).x)


# --- outlines ---------------------------------------------------------------------------


def square() -> PathData:
    corners = [Point(0, 0), Point(100, 0), Point(100, 100), Point(0, 100)]
    return PathData((polyline(corners, closed=True),))


def test_at_rest_the_outline_stays_in_place():
    box = deform_outline(square(), Mesh.create(BOX)).bbox()
    assert (box.x, box.y, box.width, box.height) == (0, 0, 100, 100)


def test_an_edge_bends_between_its_corners():
    """The middle of the top edge has no node, and still follows the point above it."""
    mesh = moved(Mesh.create(BOX, 2, 2), 0, 1, 0, -30)
    bent = deform_outline(square(), mesh)
    assert bent.bbox().y == pytest.approx(-30)
    assert bent.bbox().height == pytest.approx(130)


def test_the_outline_stays_closed_and_in_one_piece():
    mesh = moved(Mesh.create(BOX, 2, 2), 1, 1, 30, 30)
    bent = deform_outline(square(), mesh)
    assert len(bent.subpaths) == 1
    assert bent.subpaths[0].closed


def test_open_outlines_stay_open():
    line = PathData((polyline([Point(0, 50), Point(100, 50)]),))
    mesh = moved(Mesh.create(BOX, 2, 2), 1, 1, 0, 20)
    bent = deform_outline(line, mesh)
    assert not bent.subpaths[0].closed
    assert bent.bbox().y + bent.bbox().height == pytest.approx(70)


def test_results_are_cached():
    mesh = moved(Mesh.create(BOX, 2, 2), 1, 1, 3, 3)
    assert deform_outline(square(), mesh) is deform_outline(square(), mesh)


def test_a_transform_of_the_grid_is_honoured():
    mesh = moved(Mesh.create(BOX, 2, 2), 0, 1, 0, -30).transformed(Transform.scale(2))
    corners = [Point(0, 0), Point(200, 0), Point(200, 200), Point(0, 200)]
    bent = deform_outline(PathData((polyline(corners, closed=True),)), mesh)
    assert bent.bbox().y == pytest.approx(-60)


# --- in the document --------------------------------------------------------------------


def test_create_mesh_covers_the_object():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    assert mesh_of(doc).box == BBox(0, 0, 100, 100)
    history.undo()
    assert rect.mesh is None


def test_create_mesh_refuses_what_cannot_have_one():
    doc, _h, _r = scene()
    with pytest.raises(MeshError, match="objects and groups"):
        create_mesh(doc, doc.layers()[0].id)
    with pytest.raises(MeshError, match="objects and groups"):
        create_mesh(doc, "ghost")
    doc.layers()[0].append(Path(id="empty"))
    with pytest.raises(MeshError, match="empty"):
        create_mesh(doc, "empty")


def test_the_art_keeps_its_geometry_while_it_shows_bent():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets))
    assert (rect.x, rect.y, rect.width, rect.height) == (0, 0, 100, 100)
    assert rect.outline().bbox().y == 0
    assert rect.shown_outline().bbox().y == pytest.approx(-30)


def test_undo_takes_the_deformation_back():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets))
    history.undo()
    assert rect.shown_outline().bbox().y == 0


def test_the_mesh_follows_a_scale_folded_into_the_geometry():
    """A rectangle folds a scale into its size: the mesh must go with it."""
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets))
    history.execute(transform_nodes(doc, ["r"], Transform.scale(2)))
    assert rect.width == 200
    box = rect.shown_outline().transformed(rect.world_transform()).bbox()
    assert box.y == pytest.approx(-60)
    assert box.width == pytest.approx(200)


def test_the_mesh_goes_along_with_a_move_and_a_rotation():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets))
    history.execute(transform_nodes(doc, ["r"], Transform.translate(50, 70)))
    box = rect.shown_outline().transformed(rect.world_transform()).bbox()
    assert (box.x, box.y) == (pytest.approx(50), pytest.approx(40))
    history.execute(transform_nodes(doc, ["r"], Transform.rotate(90)))
    box = rect.shown_outline().transformed(rect.world_transform()).bbox()
    assert box.width == pytest.approx(130, abs=0.5)


def test_the_project_file_keeps_it_and_old_files_open():
    doc, history, _r = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets))
    data = serializer.document_to_dict(doc)
    again = serializer.document_from_dict(data)
    assert again.get("r").mesh == mesh_of(doc)
    assert again.get("r").shown_outline().bbox().y == pytest.approx(-30)
    del data["document"]["children"][0]["children"][0]["mesh"]
    assert serializer.document_from_dict(data).get("r").mesh is None


def test_a_copy_gets_the_mesh_too():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    assert serializer.clone_with_new_ids(rect).mesh == mesh_of(doc)


def test_changing_the_grid_keeps_the_shape():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 1, 1, 20, 0).offsets))
    before = rect.shown_outline().bbox()
    history.execute(resize_mesh(doc, "r", 4, 4))
    assert mesh_of(doc).rows == 4
    assert rect.shown_outline().bbox().width == pytest.approx(before.width, abs=1.0)
    history.undo()
    assert mesh_of(doc).rows == 2


def test_remove_mesh_brings_the_art_back_with_its_keys_gone():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(add_animation(doc, Animation(id="a", length=10)))
    history.execute(key_mesh(doc, "a", "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets, 2))
    history.execute(remove_mesh(doc, "r"))
    assert rect.mesh is None
    assert doc.animations[0].mesh_tracks == {}
    history.undo()
    assert "r" in doc.animations[0].mesh_tracks


def test_apply_folds_it_into_a_path_for_good():
    doc, history, _r = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets))
    history.execute(apply_mesh(doc, "r"))
    node = doc.get("r")
    assert isinstance(node, Path)
    assert node.mesh is None
    assert node.data.bbox().y == pytest.approx(-30)
    history.undo()
    assert isinstance(doc.get("r"), Rect)
    assert doc.get("r").mesh is not None


def test_apply_with_no_mesh_is_refused():
    doc, _h, _r = scene()
    with pytest.raises(MeshError, match="no mesh"):
        apply_mesh(doc, "r")


# --- groups -----------------------------------------------------------------------------


def group_scene():
    doc = Document.new(300, 300)
    layer = doc.layers()[0]
    layer.append(Rect(id="a", x=0, y=0, width=40, height=100))
    layer.append(Ellipse(id="b", cx=80, cy=50, rx=20, ry=50))
    history = History(doc)
    cmd, group_id = group_nodes(doc, ["a", "b"])
    history.execute(cmd)
    return doc, history, group_id


def test_a_group_mesh_bends_everything_inside_as_one():
    doc, history, group = group_scene()
    history.execute(create_mesh(doc, group, 2, 2))
    assert mesh_of(doc, group).box == BBox(0, 0, 100, 100)
    # The top middle of the grid is at x = 50: both children feel it near there.
    history.execute(set_mesh_offsets(doc, group, moved(mesh_of(doc, group), 0, 1, 0, -30).offsets))
    assert doc.get("a").shown_outline().bbox().y < -5
    assert doc.get("b").shown_outline().bbox().y < -5


def test_a_group_inside_a_moved_parent_stays_consistent():
    doc, history, group = group_scene()
    history.execute(create_mesh(doc, group, 2, 2))
    history.execute(set_mesh_offsets(doc, group, moved(mesh_of(doc, group), 0, 1, 0, -30).offsets))
    before = doc.get("a").shown_outline().transformed(doc.get("a").world_transform()).bbox()
    doc.get(group).transform = Transform.translate(10, 10)
    after = doc.get("a").shown_outline().transformed(doc.get("a").world_transform()).bbox()
    assert after.x == pytest.approx(before.x + 10)
    assert after.y == pytest.approx(before.y + 10)


def test_a_group_with_a_mesh_cannot_be_ungrouped_silently():
    doc, history, group = group_scene()
    history.execute(create_mesh(doc, group, 2, 2))
    with pytest.raises(StructureError, match="mesh"):
        ungroup_nodes(doc, [group])


def test_apply_on_a_group_folds_into_each_child():
    doc, history, group = group_scene()
    history.execute(create_mesh(doc, group, 2, 2))
    history.execute(set_mesh_offsets(doc, group, moved(mesh_of(doc, group), 0, 1, 0, -30).offsets))
    want = doc.get("a").shown_outline().bbox()
    history.execute(apply_mesh(doc, group))
    assert isinstance(doc.get("a"), Path)
    assert isinstance(doc.get("b"), Path)
    assert doc.get(group).mesh is None
    assert doc.get("a").data.bbox() == want
    history.undo()
    assert doc.get(group).mesh is not None
    assert isinstance(doc.get("a"), Rect)


# --- animation --------------------------------------------------------------------------


def animated():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(add_animation(doc, Animation(id="a", length=11)))
    rest = mesh_of(doc).offsets
    top = moved(mesh_of(doc), 0, 1, 0, -30).offsets
    history.execute(key_mesh(doc, "a", "r", rest, 0))
    history.execute(key_mesh(doc, "a", "r", top, 10))
    return doc, history, rect, doc.animations[0]


def test_keys_interpolate_between_frames():
    doc, _h, _r, animation = animated()
    assert animation_display(doc, animation, 0).deformed["r"].bbox().y == pytest.approx(0)
    assert animation_display(doc, animation, 10).deformed["r"].bbox().y == pytest.approx(-30)
    halfway = animation_display(doc, animation, 5).deformed["r"].bbox().y
    assert -25 < halfway < -5


def test_the_animation_does_not_touch_the_mesh_or_the_art():
    doc, _h, rect, animation = animated()
    animation_display(doc, animation, 10)
    assert mesh_of(doc).is_rest()
    assert rect.shown_outline().bbox().y == 0


def test_the_display_tells_the_mesh_as_shown():
    doc, _h, _r, animation = animated()
    mesh = animation_display(doc, animation, 10).meshes["r"]
    assert mesh.offsets[mesh.index(0, 1)] == Point(0, -30)


def test_keys_take_every_interpolation():
    doc, history, _r, _a = animated()
    history.execute(set_key_interpolation(doc, "a", "r", 0, Interpolation.STEP, "mesh"))
    assert animation_display(doc, doc.animations[0], 5).deformed["r"].bbox().y == pytest.approx(0)


def test_a_key_keeps_its_interpolation_when_keyed_again():
    doc, history, _r, _a = animated()
    history.execute(set_key_interpolation(doc, "a", "r", 0, Interpolation.STEP, "mesh"))
    history.execute(key_mesh(doc, "a", "r", moved(mesh_of(doc), 0, 0, 1, 1).offsets, 0))
    assert doc.animations[0].mesh_tracks["r"][0].interpolation == Interpolation.STEP


def test_keys_round_trip():
    key = MeshKey(3, (Point(1, 2), Point(3, 4)), Interpolation.EASE, 0.5, 0.0, -0.5)
    assert MeshKey.from_dict(key.to_dict()) == key


def test_the_project_file_keeps_the_keys():
    doc, _h, _r, _a = animated()
    again = serializer.document_from_dict(serializer.document_to_dict(doc))
    assert again.animations[0].mesh_tracks == doc.animations[0].mesh_tracks


def test_changing_the_grid_keeps_the_keys_usable():
    doc, history, _r, _a = animated()
    history.execute(resize_mesh(doc, "r", 4, 4))
    keys = doc.animations[0].mesh_tracks["r"]
    assert all(len(k.offsets) == 25 for k in keys)
    assert animation_display(doc, doc.animations[0], 10).deformed["r"].bbox().y == pytest.approx(
        -30
    )


def test_a_key_of_another_grid_is_ignored_rather_than_breaking():
    doc, _h, _r, animation = animated()
    doc.get("r").mesh = Mesh.create(BOX, 5, 5)
    assert "r" not in animation_display(doc, animation, 10).meshes


# --- with bones -------------------------------------------------------------------------


def arm():
    return (
        Skeleton(id="s")
        .with_bone(Bone(id="upper", length=50.0))
        .with_bone(Bone(id="fore", parent="upper", length=50.0, bind=BoneTransform(x=50.0)))
    )


def test_a_mesh_shapes_the_piece_and_a_rigid_bone_carries_it():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets))
    history.execute(add_skeleton(doc, arm()))
    history.execute(bind_nodes(doc, ["r"], "upper"))
    posed = doc.skeletons[0].with_pose(Pose({"upper": BoneTransform(x=20.0)}))
    display = posed_display(doc, [posed])
    box = rect.shown_outline().transformed(display.world(rect)).bbox()
    assert box.x == pytest.approx(20)
    assert box.y == pytest.approx(-30)


def test_a_mesh_shapes_the_piece_before_smooth_bones_bend_it():
    doc, history, rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(set_mesh_offsets(doc, "r", moved(mesh_of(doc), 0, 1, 0, -30).offsets))
    history.execute(add_skeleton(doc, arm()))
    history.execute(bind_nodes_smooth(doc, ["r"], "s"))
    posed = doc.skeletons[0].with_pose(Pose({"upper": BoneTransform(y=10.0)}))
    bent = posed_display(doc, [posed]).deformed["r"].bbox()
    assert bent.y == pytest.approx(-20)
    assert rect.y == 0


def test_animating_a_mesh_and_smooth_bones_together():
    """Both at one frame: the bones must carry the animated mesh, not the stored one."""
    doc, history, _r, _a = animated()
    history.execute(add_skeleton(doc, arm()))
    history.execute(bind_nodes_smooth(doc, ["r"], "s"))
    keys = (BoneKey(10, BoneTransform(y=10.0), Interpolation.LINEAR),)
    animation = replace(doc.animations[0], bone_tracks={"upper": keys})
    bent = animation_display(doc, animation, 10).deformed["r"].bbox()
    assert bent.y == pytest.approx(-20)  # -30 from the mesh, +10 from the bone
