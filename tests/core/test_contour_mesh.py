"""The mesh of points the user places: the shape must pass through them."""

import itertools
import math

import pytest

from chareditor.core.animation import Animation, Interpolation, MeshKey
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.commands.document_cmds import transform_nodes
from chareditor.core.commands.history import History
from chareditor.core.commands.mesh_cmds import (
    MeshError,
    add_mesh_point,
    apply_mesh,
    contour_mesh,
    create_mesh,
    remove_mesh,
    remove_mesh_points,
    resize_mesh,
    set_mesh_offsets,
)
from chareditor.core.commands.structure_cmds import group_nodes
from chareditor.core.document import Document
from chareditor.core.elements import Ellipse, Path, Rect
from chareditor.core.geometry.path import PathData, polyline
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.mesh import MAX_POINTS, Mesh, PointMesh, contour_samples, deform_outline
from chareditor.core.project import serializer
from chareditor.core.rig import animation_display
from chareditor.core.style import Style


def poly(points: list[Point], closed: bool) -> PathData:
    return PathData((polyline(points, closed=closed),))


CORNERS = (Point(0, 0), Point(100, 0), Point(100, 100), Point(0, 100))


def moved(mesh: PointMesh, index: int, x: float, y: float) -> PointMesh:
    offsets = list(mesh.offsets)
    offsets[index] = Point(x, y)
    return PointMesh(mesh.rest, tuple(offsets), mesh.transform)


def scene():
    doc = Document.new(300, 300)
    rect = Rect(id="r", x=0, y=0, width=100, height=100)
    doc.layers()[0].append(rect)
    return doc, History(doc), rect


def nearest(outline: PathData, point: Point) -> float:
    return min(
        segment.distance_to(point) for subpath in outline.subpaths for segment in subpath.segments
    )


# --- the deformation --------------------------------------------------------------------


def test_each_point_moves_exactly_by_its_offset():
    mesh = PointMesh.create((*CORNERS, Point(50, 0), Point(30, 70)))
    mesh = moved(moved(mesh, 4, 12, -25), 5, -8, 5)
    for rest, offset in zip(mesh.rest, mesh.offsets, strict=True):
        got = mesh.offset_at(rest)
        assert got.x == pytest.approx(offset.x, abs=1e-6)
        assert got.y == pytest.approx(offset.y, abs=1e-6)


def test_the_outline_passes_through_a_moved_point_on_it():
    outline = poly(list(CORNERS), closed=True)
    mesh = moved(PointMesh.create((*CORNERS, Point(50, 0))), 4, 0, -30)
    bent = deform_outline(outline, mesh)
    assert nearest(bent, Point(50, -30)) < 0.2
    assert nearest(bent, Point(0, 0)) < 0.2  # a point that did not move holds the shape


def test_nothing_creases_at_a_moved_point_in_the_flat_part():
    """Far from the moved point the outline is smooth, with no sudden turn."""
    outline = poly(list(CORNERS), closed=True)
    mesh = moved(PointMesh.create((*CORNERS, Point(50, 0))), 4, 0, -30)
    top = deform_outline(outline, mesh).subpaths[0].segments
    turns = []
    for a, b in itertools.pairwise(top):
        ta, tb = a.tangent_at(1.0), b.tangent_at(0.0)
        turns.append(abs(math.atan2(ta.x * tb.y - ta.y * tb.x, ta.x * tb.x + ta.y * tb.y)))
    # Only the rectangle's own corners may turn sharply.
    assert sum(1 for t in turns if t > math.radians(25)) <= 4


def test_a_point_added_where_the_shape_passes_changes_nothing():
    """The whole idea of placing points along a deformed contour."""
    outline = poly(list(CORNERS), closed=True)
    mesh = moved(PointMesh.create((*CORNERS, Point(50, 0))), 4, 10, -30)
    more = mesh.with_rest((*mesh.rest, Point(20, 40), Point(75, 100)))
    for inside in (Point(50, 50), Point(10, 90), Point(90, 10), Point(33, 3)):
        a, b = mesh.offset_at(inside), more.offset_at(inside)
        assert a.x == pytest.approx(b.x, abs=1e-6)
        assert a.y == pytest.approx(b.y, abs=1e-6)
    assert deform_outline(outline, more).bbox().y == pytest.approx(
        deform_outline(outline, mesh).bbox().y, abs=0.05
    )


def test_all_points_moved_alike_is_a_plain_move():
    mesh = PointMesh.create(CORNERS)
    mesh = PointMesh(mesh.rest, (Point(7, -3),) * 4)
    got = mesh.offset_at(Point(40, 60))
    assert got.x == pytest.approx(7) and got.y == pytest.approx(-3)


def test_rest_of_finds_where_a_shown_place_was():
    mesh = moved(PointMesh.create((*CORNERS, Point(50, 0))), 4, 20, -30)
    rest = Point(60, 30)
    shown = rest + mesh.offset_at(rest)
    found = mesh.rest_of(shown)
    assert found.x == pytest.approx(rest.x, abs=1e-3)
    assert found.y == pytest.approx(rest.y, abs=1e-3)


@pytest.mark.parametrize(
    "rest",
    [
        (Point(10, 10),),
        (Point(10, 10), Point(90, 10)),
        (Point(0, 0), Point(50, 50), Point(100, 100)),  # on a line: no spline exists
    ],
    ids=["one", "two", "on a line"],
)
def test_too_few_points_still_pass_exactly_through_them(rest):
    mesh = PointMesh(rest, tuple(Point(5.0 * i + 3, 1.0) for i in range(len(rest))))
    for point, offset in zip(mesh.rest, mesh.offsets, strict=True):
        got = mesh.offset_at(point)
        assert got.x == pytest.approx(offset.x, abs=1e-6)
        assert got.y == pytest.approx(offset.y, abs=1e-6)
    deform_outline(poly(list(CORNERS), closed=True), mesh)


def test_no_points_do_nothing():
    mesh = PointMesh.create()
    assert mesh.is_rest()
    assert mesh.offset_at(Point(1, 1)) == Point(0, 0)
    assert mesh.points() == []


def test_a_mesh_at_rest_is_not_bending_anything():
    doc, history, rect = scene()
    history.execute(contour_mesh(doc, "r", 8))
    assert rect.shown_outline() == rect.outline()
    assert not rect.has_active_mesh()


def test_offsets_and_points_must_match():
    with pytest.raises(ValueError):
        PointMesh((Point(0, 0),), ())


# --- storing and transforming -----------------------------------------------------------


def test_it_survives_saving_and_loading():
    doc, history, rect = scene()
    history.execute(contour_mesh(doc, "r", 6))
    offsets = list(rect.mesh.offsets)
    offsets[2] = Point(4, 9)
    history.execute(set_mesh_offsets(doc, "r", tuple(offsets)))
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc)).get("r")
    assert isinstance(loaded.mesh, PointMesh)
    assert loaded.mesh == rect.mesh


def test_a_grid_mesh_still_loads_as_a_grid():
    doc, history, _rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc)).get("r")
    assert isinstance(loaded.mesh, Mesh)


def test_scaling_the_object_keeps_the_points_on_it():
    doc, history, rect = scene()
    history.execute(contour_mesh(doc, "r", 8))
    before = rect.mesh.points()
    history.execute(transform_nodes(doc, ["r"], Transform.scale(2.0)))
    after = rect.mesh.points()
    world = rect.world_transform()
    for a, b in zip(before, after, strict=True):
        page = world.map(b)
        assert page.x == pytest.approx(a.x * 2.0)
        assert page.y == pytest.approx(a.y * 2.0)


# --- commands ---------------------------------------------------------------------------


def test_adding_the_first_point_makes_the_mesh_and_undo_takes_it_away():
    doc, history, rect = scene()
    history.execute(add_mesh_point(doc, "r", Point(50, 0)))
    assert isinstance(rect.mesh, PointMesh)
    assert rect.mesh.rest == (Point(50, 0),)
    history.undo()
    assert rect.mesh is None


def test_adding_a_point_keeps_the_shape_of_every_key():
    doc, history, _rect = scene()
    history.execute(contour_mesh(doc, "r", 4))
    offsets = tuple(Point(0, -20) if i == 1 else Point(0, 0) for i in range(4))
    key = MeshKey(10, offsets, Interpolation.LINEAR)
    history.execute(add_animation(doc, Animation(id="a", name="a", mesh_tracks={"r": (key,)})))
    before = animation_display(doc, doc.animations[0], 10).deformed["r"].bbox()
    history.execute(add_mesh_point(doc, "r", Point(50, 0)))
    new_key = doc.animations[0].mesh_tracks["r"][0]
    assert len(new_key.offsets) == 5
    assert new_key.interpolation == Interpolation.LINEAR
    after = animation_display(doc, doc.animations[0], 10).deformed["r"].bbox()
    assert after.y == pytest.approx(before.y, abs=0.1)
    assert after.height == pytest.approx(before.height, abs=0.1)
    history.undo()
    assert len(doc.animations[0].mesh_tracks["r"][0].offsets) == 4


def test_removing_a_point_shortens_the_keys_and_the_rest_keep_their_place():
    doc, history, rect = scene()
    history.execute(contour_mesh(doc, "r", 4))
    offsets = tuple(Point(0, -20) if i == 1 else Point(0, 0) for i in range(4))
    key = MeshKey(10, offsets, Interpolation.LINEAR)
    history.execute(add_animation(doc, Animation(id="a", name="a", mesh_tracks={"r": (key,)})))
    history.execute(set_mesh_offsets(doc, "r", offsets))
    history.execute(remove_mesh_points(doc, "r", {0}))
    assert len(rect.mesh.rest) == 3
    assert len(doc.animations[0].mesh_tracks["r"][0].offsets) == 3
    # The moved one was number 1, which is now number 0 and still moved.
    assert rect.mesh.offsets[0].y == pytest.approx(-20)


def test_the_number_of_points_has_a_limit():
    doc, history, rect = scene()
    history.execute(contour_mesh(doc, "r", MAX_POINTS))
    assert len(rect.mesh.rest) == MAX_POINTS
    with pytest.raises(MeshError, match=str(MAX_POINTS)):
        add_mesh_point(doc, "r", Point(33.3, 44.4))


def test_two_points_cannot_be_in_one_place():
    doc, history, _rect = scene()
    history.execute(add_mesh_point(doc, "r", Point(50, 0)))
    with pytest.raises(MeshError, match="already"):
        add_mesh_point(doc, "r", Point(50, 0))


def test_a_grid_and_points_do_not_mix():
    doc, history, _rect = scene()
    history.execute(create_mesh(doc, "r", 2, 2))
    with pytest.raises(MeshError, match="grid"):
        add_mesh_point(doc, "r", Point(50, 0))
    with pytest.raises(MeshError, match="grid"):
        contour_mesh(doc, "r", 8)
    history.execute(remove_mesh(doc, "r"))
    history.execute(contour_mesh(doc, "r", 8))
    with pytest.raises(MeshError, match="contour"):
        create_mesh(doc, "r", 2, 2)
    with pytest.raises(MeshError, match="grid"):
        resize_mesh(doc, "r", 3, 3)


def test_apply_folds_the_contour_mesh_into_a_path():
    doc, history, rect = scene()
    history.execute(contour_mesh(doc, "r", 8))
    index = next(i for i, p in enumerate(rect.mesh.rest) if p == Point(100, 0))
    offsets = [Point(0, 0)] * 8
    offsets[index] = Point(30, -30)
    history.execute(set_mesh_offsets(doc, "r", tuple(offsets)))
    shown = rect.shown_outline()
    history.execute(apply_mesh(doc, "r"))
    baked = doc.get("r")
    assert isinstance(baked, Path)
    assert baked.mesh is None
    assert baked.data == shown


# --- points along the contour -----------------------------------------------------------


def test_auto_points_take_the_corners_first():
    outline = Rect(id="x", x=0, y=0, width=100, height=50).outline()
    points = contour_samples(outline, 8)
    assert len(points) == 8
    for corner in (Point(0, 0), Point(100, 0), Point(100, 50), Point(0, 50)):
        assert min(p.distance_to(corner) for p in points) < 1e-6


def test_auto_points_spread_evenly_between_corners():
    outline = Rect(id="x", x=0, y=0, width=100, height=100).outline()
    points = contour_samples(outline, 8)
    # Four corners and four midpoints.
    for middle in (Point(50, 0), Point(100, 50), Point(50, 100), Point(0, 50)):
        assert min(p.distance_to(middle) for p in points) < 1e-6


def test_fewer_points_than_corners_are_spread_over_the_corners():
    outline = Rect(id="x", x=0, y=0, width=100, height=100).outline()
    points = contour_samples(outline, 2)
    assert len(points) == 2
    assert points[0].distance_to(points[1]) > 100


def test_a_smooth_shape_gets_points_evenly_around_it():
    outline = Ellipse(id="x", cx=50, cy=50, rx=50, ry=50).outline()
    points = contour_samples(outline, 8)
    assert len(points) == 8
    for point in points:
        assert math.hypot(point.x - 50, point.y - 50) == pytest.approx(50, abs=0.05)
    gaps = [points[i].distance_to(points[(i + 1) % 8]) for i in range(8)]
    assert max(gaps) - min(gaps) < 1.0


def test_an_open_path_gets_points_up_to_both_ends():
    outline = poly([Point(0, 0), Point(100, 0)], closed=False)
    points = contour_samples(outline, 3)
    assert Point(0, 0) in points
    assert any(p.distance_to(Point(100, 0)) < 1e-6 for p in points)
    assert any(p.distance_to(Point(50, 0)) < 1e-6 for p in points)


def test_holes_get_no_points():
    outer = poly(list(CORNERS), closed=True)
    hole = poly([Point(40, 40), Point(60, 40), Point(60, 60), Point(40, 60)], closed=True)
    points = contour_samples(PathData((*outer.subpaths, *hole.subpaths)), 8)
    assert all(not (39 < p.x < 61 and 39 < p.y < 61) for p in points)


def test_separate_pieces_share_the_points_by_length():
    big = poly(list(CORNERS), closed=True)
    small = poly([Point(200, 0), Point(250, 0), Point(250, 50), Point(200, 50)], closed=True)
    points = contour_samples(PathData((*big.subpaths, *small.subpaths)), 12)
    assert len(points) == 12
    assert sum(1 for p in points if p.x >= 200) == 4


def test_a_group_gets_points_on_its_joined_contour_not_inside():
    doc = Document.new(300, 300)
    layer = doc.layers()[0]
    layer.append(Rect(id="a", x=0, y=0, width=100, height=100, style=Style()))
    layer.append(Rect(id="b", x=50, y=50, width=100, height=100, style=Style()))
    history = History(doc)
    command, group = group_nodes(doc, ["a", "b"])
    history.execute(command)
    history.execute(contour_mesh(doc, group, 16))
    points = doc.get(group).mesh.rest
    assert len(points) == 16
    # The corners of each square that lie inside the other are not on the joined contour.
    for inner in (Point(100, 100), Point(50, 50)):
        assert min(p.distance_to(inner) for p in points) > 5.0
    assert any(p.distance_to(Point(150, 150)) < 1e-3 for p in points)
    assert any(p.distance_to(Point(0, 0)) < 1e-3 for p in points)


def test_auto_on_a_deformed_mesh_keeps_the_deformation():
    doc, history, rect = scene()
    history.execute(contour_mesh(doc, "r", 4))
    offsets = [Point(0, 0)] * 4
    offsets[0] = Point(-20, -20)
    history.execute(set_mesh_offsets(doc, "r", tuple(offsets)))
    box = rect.shown_outline().bbox()
    history.execute(contour_mesh(doc, "r", 12))
    assert len(rect.mesh.rest) == 12
    assert not rect.mesh.is_rest()
    after = rect.shown_outline().bbox()
    assert after.x == pytest.approx(box.x, abs=1.0)
    assert after.y == pytest.approx(box.y, abs=1.0)


def test_an_empty_object_cannot_have_contour_points():
    doc = Document.new(100, 100)
    doc.layers()[0].append(Path(id="p", data=PathData()))
    with pytest.raises(MeshError, match="empty"):
        contour_mesh(doc, "p", 8)


def test_a_group_mesh_bends_all_its_objects():
    doc = Document.new(300, 300)
    layer = doc.layers()[0]
    layer.append(Rect(id="a", x=0, y=0, width=50, height=100))
    layer.append(Rect(id="b", x=100, y=0, width=50, height=100))
    history = History(doc)
    command, group = group_nodes(doc, ["a", "b"])
    history.execute(command)
    history.execute(contour_mesh(doc, group, 8))
    offsets = (Point(10, 0),) * 8
    history.execute(set_mesh_offsets(doc, group, offsets))
    assert doc.get("a").shown_outline().bbox().x == pytest.approx(10)
    assert doc.get("b").shown_outline().bbox().x == pytest.approx(110)
