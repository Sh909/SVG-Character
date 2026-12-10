"""Motion generators and closed loops: worked-out keys must loop and land where they say."""

import math
from dataclasses import replace

import pytest

from chareditor.core.animation import Animation, BoneKey, Interpolation, MeshKey, PropertyKey
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.commands.history import History
from chareditor.core.commands.mesh_cmds import MeshError, contour_mesh, create_mesh
from chareditor.core.commands.motion_cmds import generate_bone_motion, generate_mesh_motion
from chareditor.core.commands.skeleton_cmds import add_skeleton
from chareditor.core.document import Document
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.motion import Motion, MotionError, bone_move, mesh_moves
from chareditor.core.project import serializer
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton

LEFT, RIGHT = Point(0, 50), Point(100, 50)
TOP, BOTTOM = Point(50, 0), Point(50, 100)
QUARTER = 0.25  # of a cycle: where a sine peaks


def near(a: Point, b: tuple[float, float]) -> bool:
    return a.x == pytest.approx(b[0], abs=1e-6) and a.y == pytest.approx(b[1], abs=1e-6)


# --- what each motion does --------------------------------------------------------------


@pytest.mark.parametrize("kind", ["wave", "float", "pulse", "sway"])
@pytest.mark.parametrize("cycles", [1, 3])
def test_every_motion_comes_back_to_where_it_started(kind, cycles):
    motion = Motion(kind=kind, cycles=cycles, waves=1.5)
    points = [LEFT, RIGHT, TOP, BOTTOM]
    for a, b in zip(mesh_moves(motion, points, 0.0), mesh_moves(motion, points, 1.0), strict=True):
        assert near(a, (b.x, b.y))


def test_float_moves_everything_alike_in_its_direction():
    moves = mesh_moves(Motion(kind="float", amplitude=7, angle=90), [LEFT, RIGHT], QUARTER)
    assert near(moves[0], (0, 7)) and near(moves[1], (0, 7))
    moves = mesh_moves(Motion(kind="float", amplitude=7, angle=0), [LEFT], QUARTER)
    assert near(moves[0], (7, 0))


def test_wave_differs_across_the_points_and_its_crest_travels():
    motion = Motion(kind="wave", amplitude=10, waves=0.5, angle=90)  # moves down, across x
    points = [LEFT, RIGHT]
    at_start = mesh_moves(motion, points, QUARTER)
    assert near(at_start[0], (0, 10))  # the crest is at the left
    later = mesh_moves(motion, points, QUARTER + 0.5)
    assert near(later[1], (0, 10))  # half a cycle later, half a wave on: at the right


def test_wave_pinned_keeps_one_side_still():
    motion = Motion(kind="wave", amplitude=10, waves=1, angle=90, pinned=True)
    for phase in (0.1, 0.3, 0.77):
        left, right = mesh_moves(motion, [LEFT, RIGHT], phase)
        assert near(left, (0, 0))
        assert right.y != pytest.approx(0)


@pytest.mark.parametrize(
    ("angle", "still", "moving"),
    [(0, BOTTOM, TOP), (90, LEFT, RIGHT), (180, TOP, BOTTOM), (270, RIGHT, LEFT)],
    ids=["moving right", "moving down", "moving left", "moving up"],
)
def test_sway_keeps_the_documented_side_still(angle, still, moving):
    motion = Motion(kind="sway", amplitude=10, angle=angle)
    a, b = mesh_moves(motion, [still, moving], QUARTER)
    assert near(a, (0, 0))
    assert math.hypot(*b) == pytest.approx(10)


def test_sway_curves_instead_of_leaning_like_a_plank():
    middle = Point(50, 50)
    moves = mesh_moves(Motion(kind="sway", amplitude=8, angle=0), [BOTTOM, middle, TOP], QUARTER)
    assert near(moves[1], (2, 0))  # half way up, a quarter of the way over
    assert near(moves[2], (8, 0))


def test_pulse_moves_away_from_the_centre():
    points = [LEFT, RIGHT, TOP, BOTTOM]
    moves = mesh_moves(Motion(kind="pulse", amplitude=5), points, QUARTER)
    assert near(moves[0], (-5, 0)) and near(moves[1], (5, 0))
    assert near(moves[2], (0, -5)) and near(moves[3], (0, 5))


def test_points_in_one_place_do_not_divide_by_zero():
    for kind in ("wave", "pulse", "sway"):
        assert mesh_moves(Motion(kind=kind), [LEFT, LEFT], QUARTER) is not None
    assert mesh_moves(Motion(), [], 0.5) == []


def test_bad_motions_are_refused():
    with pytest.raises(MotionError, match="wave"):
        Motion(kind="bounce")
    with pytest.raises(MotionError, match="cycles"):
        Motion(cycles=0)
    with pytest.raises(MotionError, match="bone"):
        bone_move(Motion(kind="wave"), 0.0)


# --- keying it on a mesh ----------------------------------------------------------------


@pytest.fixture
def scene():
    doc = Document.new(300, 300)
    doc.layers()[0].append(Rect(id="r", x=100, y=100, width=100, height=100))
    history = History(doc)
    history.execute(contour_mesh(doc, "r", 8))
    history.execute(add_animation(doc, Animation(id="a", name="a", length=12, fps=12.0)))
    return doc, history


def shown(doc, frame):
    return doc.animations[0].mesh_at(frame)["r"]


def test_keys_are_spaced_as_asked_and_are_one_undo_step(scene):
    doc, history = scene
    label = history.undo_label()
    history.execute(generate_mesh_motion(doc, "a", "r", Motion(kind="float"), every=3))
    assert [k.frame for k in doc.animations[0].mesh_tracks["r"]] == [0, 3, 6, 9]
    history.undo()
    assert not doc.animations[0].mesh_tracks
    assert history.undo_label() == label


def test_it_loops_with_no_jump_also_between_spaced_keys(scene):
    doc, history = scene
    history.execute(
        generate_mesh_motion(doc, "a", "r", Motion(kind="float", amplitude=10), every=3)
    )
    assert doc.animations[0].close_loop
    # From the last key (frame 9) the shape goes on to the first, instead of holding.
    y = [shown(doc, f)[0].y for f in range(12)]
    steps = [abs(y[(i + 1) % 12] - y[i]) for i in range(12)]
    assert max(steps) < 5.5  # a sine of 10 over 12 frames moves about 5.2 at most
    assert y[10] != y[9]


def test_each_key_holds_the_motion_at_its_frame(scene):
    doc, history = scene
    motion = Motion(kind="float", amplitude=10, angle=90)
    history.execute(generate_mesh_motion(doc, "a", "r", motion, every=3))
    assert shown(doc, 3)[0].y == pytest.approx(10)  # a quarter of 12 frames
    assert shown(doc, 9)[0].y == pytest.approx(-10)
    assert shown(doc, 6)[0].y == pytest.approx(0)


def test_it_works_on_a_grid_mesh_too():
    doc = Document.new(300, 300)
    doc.layers()[0].append(Rect(id="r", x=0, y=0, width=100, height=100))
    history = History(doc)
    history.execute(create_mesh(doc, "r", 2, 2))
    history.execute(add_animation(doc, Animation(id="a", name="a", length=4)))
    motion = Motion(kind="wave", amplitude=10, pinned=True)
    history.execute(generate_mesh_motion(doc, "a", "r", motion, every=1))
    key = doc.animations[0].mesh_tracks["r"][1]
    assert len(key.offsets) == 9
    assert near(key.offsets[0], (0, 0))  # top left: on the still side


def test_replacing_clears_only_the_range(scene):
    doc, history = scene
    history.execute(generate_mesh_motion(doc, "a", "r", Motion(kind="float"), every=1))
    history.execute(
        generate_mesh_motion(doc, "a", "r", Motion(kind="sway"), every=2, first=4, last=7)
    )
    frames = [k.frame for k in doc.animations[0].mesh_tracks["r"]]
    assert frames == [0, 1, 2, 3, 4, 6, 8, 9, 10, 11]


def test_a_range_is_one_whole_motion_and_does_not_close_the_loop(scene):
    doc, history = scene
    motion = Motion(kind="float", amplitude=10)
    history.execute(generate_mesh_motion(doc, "a", "r", motion, every=1, first=4, last=7))
    assert not doc.animations[0].close_loop
    assert shown(doc, 4)[0].y == pytest.approx(0)
    assert shown(doc, 5)[0].y == pytest.approx(10)  # a quarter of 4 frames


def test_adding_layers_on_the_keys_there(scene):
    doc, history = scene
    history.execute(
        generate_mesh_motion(doc, "a", "r", Motion(kind="float", amplitude=10), every=3)
    )
    before = shown(doc, 3)
    side = Motion(kind="float", amplitude=4, angle=0)
    history.execute(generate_mesh_motion(doc, "a", "r", side, every=3, add=True))
    after = shown(doc, 3)
    assert after[0].y == pytest.approx(before[0].y)  # still floats
    assert after[0].x == pytest.approx(before[0].x + 4)  # and now also sideways


def test_adding_also_moves_the_keys_it_does_not_space_on(scene):
    doc, history = scene
    keys = (MeshKey(1, (Point(0, 0),) * 8, Interpolation.LINEAR),)
    history.execute(
        generate_mesh_motion(
            doc, "a", "r", Motion(kind="float", amplitude=10), every=1, first=5, last=5
        )
    )
    assert keys  # the track exists from here
    motion = Motion(kind="float", amplitude=10, angle=0)
    history.execute(generate_mesh_motion(doc, "a", "r", motion, every=6, add=True))
    frames = [k.frame for k in doc.animations[0].mesh_tracks["r"]]
    assert frames == [0, 5, 6]  # 5 stays, on top of the new motion


def test_it_starts_from_a_lasting_deformation(scene):
    doc, history = scene
    node = doc.get("r")
    node.mesh = replace(node.mesh, offsets=(Point(3, 0),) * 8)
    history.execute(
        generate_mesh_motion(doc, "a", "r", Motion(kind="float", amplitude=10), every=3)
    )
    assert shown(doc, 0)[0].x == pytest.approx(3)
    assert shown(doc, 3)[0].y == pytest.approx(10)


def test_moves_are_on_the_page_under_a_transform(scene):
    doc, history = scene
    node = doc.get("r")
    node.transform = Transform.scale(2.0)
    history.execute(
        generate_mesh_motion(doc, "a", "r", Motion(kind="float", amplitude=10), every=3)
    )
    assert shown(doc, 3)[0].y == pytest.approx(5)  # 5 local units are 10 on the page


def test_needs_a_mesh_and_good_frames(scene):
    doc, _history = scene
    doc.layers()[0].append(Rect(id="plain", x=0, y=0, width=10, height=10))
    with pytest.raises(MeshError, match="no mesh"):
        generate_mesh_motion(doc, "a", "plain", Motion())
    with pytest.raises(MotionError, match="every"):
        generate_mesh_motion(doc, "a", "r", Motion(), every=0)
    with pytest.raises(MotionError, match="No frames"):
        generate_mesh_motion(doc, "a", "r", Motion(), first=50)


# --- keying it on a bone ----------------------------------------------------------------


@pytest.fixture
def rigged():
    doc = Document.new(300, 300)
    history = History(doc)
    bones = (
        Bone(id="root", bind=BoneTransform(rotation=90.0), length=10.0),
        Bone(id="child", parent="root", length=10.0),
    )
    history.execute(add_skeleton(doc, Skeleton(id="s", bones=bones)))
    history.execute(add_animation(doc, Animation(id="a", name="a", length=12)))
    return doc, history


def test_a_bone_floats_on_the_page_whatever_its_parent(rigged):
    doc, history = rigged
    motion = Motion(kind="float", amplitude=10, angle=90)
    history.execute(generate_bone_motion(doc, "a", "child", motion, every=3))
    offset = doc.animations[0].bone_offset_at("child", 3)
    # The parent turns its space a quarter: down on the page is along its own x.
    assert offset.x == pytest.approx(10) and offset.y == pytest.approx(0, abs=1e-6)


def test_a_bone_sways_in_degrees_and_pulses_in_percent(rigged):
    doc, history = rigged
    history.execute(
        generate_bone_motion(doc, "a", "root", Motion(kind="sway", amplitude=20), every=3)
    )
    assert doc.animations[0].bone_offset_at("root", 3).rotation == pytest.approx(20)
    history.execute(
        generate_bone_motion(doc, "a", "child", Motion(kind="pulse", amplitude=50), every=3)
    )
    assert doc.animations[0].bone_offset_at("child", 3).scale_x == pytest.approx(1.5)
    assert doc.animations[0].bone_offset_at("child", 9).scale_x == pytest.approx(0.5)


def test_a_bone_motion_can_be_added(rigged):
    doc, history = rigged
    history.execute(
        generate_bone_motion(doc, "a", "root", Motion(kind="sway", amplitude=20), every=3)
    )
    history.execute(
        generate_bone_motion(doc, "a", "root", Motion(kind="sway", amplitude=5), every=3, add=True)
    )
    assert doc.animations[0].bone_offset_at("root", 3).rotation == pytest.approx(25)


def test_a_bone_cannot_wave(rigged):
    doc, _history = rigged
    with pytest.raises(MotionError, match="bone"):
        generate_bone_motion(doc, "a", "root", Motion(kind="wave"))


# --- closed loops -----------------------------------------------------------------------


def bone_animation(**changes) -> Animation:
    keys = (
        BoneKey(2, BoneTransform(x=0.0), Interpolation.LINEAR),
        BoneKey(6, BoneTransform(x=40.0), Interpolation.LINEAR),
    )
    return Animation(id="a", name="a", length=10, bone_tracks={"b": keys}, **changes)


def test_open_loop_holds_after_its_last_key_as_always():
    animation = bone_animation()
    assert animation.bone_offset_at("b", 9).x == 40
    assert animation.bone_offset_at("b", 0).x == 0


def test_closed_loop_goes_on_from_the_last_key_to_the_first():
    animation = bone_animation(close_loop=True)
    # 6 frames from frame 6 to frame 12, which is frame 2 of the next time round.
    assert animation.bone_offset_at("b", 9).x == pytest.approx(20)
    assert animation.bone_offset_at("b", 0).x == pytest.approx(40 * 2 / 6)  # still on its way
    assert animation.bone_offset_at("b", 4).x == pytest.approx(20)  # inside, as ever


def test_it_only_closes_a_loop():
    animation = bone_animation(close_loop=True, loop=False)
    assert animation.bone_offset_at("b", 9).x == 40


def test_closing_works_on_meshes_and_properties():
    mesh_keys = (
        MeshKey(0, (Point(0, 0),), Interpolation.LINEAR),
        MeshKey(5, (Point(10, 0),), Interpolation.LINEAR),
    )
    opacity = (
        PropertyKey(0, 0.0, Interpolation.LINEAR),
        PropertyKey(5, 1.0, Interpolation.LINEAR),
    )
    animation = Animation(
        id="a",
        name="a",
        length=10,
        close_loop=True,
        mesh_tracks={"n": mesh_keys},
        opacity_tracks={"n": opacity},
    )
    assert animation.mesh_at(7.5)["n"][0].x == pytest.approx(5)
    assert animation.property_at("opacity", 7.5)["n"] == pytest.approx(0.5)


def test_a_smooth_curve_runs_through_the_join():
    keys = tuple(
        BoneKey(f, BoneTransform(x=math.sin(2 * math.pi * f / 8)), Interpolation.CLAMPED)
        for f in (0, 2, 4, 6)
    )
    animation = Animation(id="a", name="a", length=8, close_loop=True, bone_tracks={"b": keys})
    values = [animation.bone_offset_at("b", f / 2).x for f in range(17)]
    assert values[0] == pytest.approx(values[16], abs=1e-9)
    # At the first key the curve keeps going: the slope is the same on each side of the join.
    just_after = animation.bone_offset_at("b", 0.01).x
    just_before = animation.bone_offset_at("b", 7.99).x
    assert just_after - values[0] == pytest.approx(values[0] - just_before, abs=1e-3)


def test_two_keys_closed_go_back_and_forth():
    keys = (
        BoneKey(0, BoneTransform(x=0.0), Interpolation.CLAMPED),
        BoneKey(4, BoneTransform(x=10.0), Interpolation.CLAMPED),
    )
    animation = Animation(id="a", name="a", length=8, close_loop=True, bone_tracks={"b": keys})
    assert animation.bone_offset_at("b", 6).x == pytest.approx(5)
    assert animation.bone_offset_at("b", 2).x == pytest.approx(5)


def test_one_key_closed_holds():
    keys = (BoneKey(3, BoneTransform(x=9.0), Interpolation.LINEAR),)
    animation = Animation(id="a", name="a", length=8, close_loop=True, bone_tracks={"b": keys})
    assert animation.bone_offset_at("b", 0).x == 9
    assert animation.bone_offset_at("b", 7).x == 9


def test_sampling_a_key_sees_the_closed_curve():
    animation = bone_animation(close_loop=True)
    assert animation.sampled_key("bone", "b", 9).offset.x == pytest.approx(20)


def test_close_loop_is_saved_only_when_on_and_old_files_stay_open():
    assert "close_loop" not in bone_animation().to_dict()
    data = bone_animation(close_loop=True).to_dict()
    assert data["close_loop"] is True
    assert Animation.from_dict(data).close_loop
    assert not Animation.from_dict(bone_animation().to_dict()).close_loop


def test_motion_survives_saving(scene):
    doc, history = scene
    history.execute(generate_mesh_motion(doc, "a", "r", Motion(kind="wave"), every=3))
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    assert loaded.animations[0].close_loop
    assert loaded.animations[0].mesh_at(5)["r"] == doc.animations[0].mesh_at(5)["r"]
