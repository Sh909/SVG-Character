"""Blender-style keys in the bone and pose tools."""

import pytest

from chareditor.core.animation import Animation
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.commands.skeleton_cmds import add_skeleton
from chareditor.core.geometry.transform import Point
from chareditor.core.rig import find_bone
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.bone_tool import BoneTool
from chareditor.tools.modal_input import ModalInput
from chareditor.tools.pose_tool import PoseTool

SHIFT = Modifiers(shift=True)
ALT = Modifiers(alt=True)
CTRL = Modifiers(ctrl=True)


def key(tool, name, mods=NO_MODIFIERS, text=""):
    event = KeyEvent(name, mods, text)
    assert tool.wants_key(event), name
    return tool.key_press(event)


def typed(tool, text):
    for char in text:
        key(tool, char.upper() if char.isalpha() else char, text=char)


def at(x, y, mods=NO_MODIFIERS):
    return PointerEvent(Point(x, y), MouseButton.LEFT, mods)


def skeleton_of(session) -> Skeleton:
    return session.document.skeletons[0]


def world(session, bone_id, posed=False):
    skeleton = (
        session.rig.displayed(session.document, skeleton_of(session))
        if posed
        else skeleton_of(session)
    )
    return skeleton.world_transforms(posed)[bone_id]


def head(session, bone_id, posed=False):
    return world(session, bone_id, posed).map((0.0, 0.0))


def tip_of(session, bone_id, posed=False):
    bone = skeleton_of(session).get_bone(bone_id)
    return bone.tip(world(session, bone_id, posed))


@pytest.fixture
def rig(session):
    skeleton = (
        Skeleton(id="s")
        .with_bone(Bone(id="upper", name="upper", length=50.0, bind=BoneTransform(x=50.0, y=100.0)))
        .with_bone(
            Bone(id="fore", name="fore", parent="upper", length=40.0, bind=BoneTransform(x=50.0))
        )
    )
    session.execute(add_skeleton(session.document, skeleton))
    session.rig.select_bone("upper")
    return session


@pytest.fixture
def bone_tool(rig):
    menus = []
    tool = BoneTool(ToolContext(rig, show_menu=menus.append))
    tool.menus = menus
    tool.activate()
    return tool


@pytest.fixture
def pose_tool(rig):
    menus = []
    tool = PoseTool(ToolContext(rig, show_menu=menus.append))
    tool.menus = menus
    tool.activate()
    rig.rig.select_bone("upper")
    return tool


# --- the typed input -----------------------------------------------------------------


def test_modal_input_builds_a_number():
    field = ModalInput()
    for char in "12.5":
        assert field.key(KeyEvent(char, NO_MODIFIERS, char))
    assert field.value() == 12.5
    field.key(KeyEvent("Backspace"))
    assert field.value() == 12.0
    field.key(KeyEvent("-", NO_MODIFIERS, "-"))
    assert field.value() == -12.0
    field.key(KeyEvent("-", NO_MODIFIERS, "-"))
    assert field.value() == 12.0


def test_modal_input_ignores_a_second_point_and_starts_empty():
    field = ModalInput()
    assert field.value() is None
    field.key(KeyEvent(".", NO_MODIFIERS, "."))
    field.key(KeyEvent("5", NO_MODIFIERS, "5"))
    field.key(KeyEvent(".", NO_MODIFIERS, "."))
    field.key(KeyEvent("5", NO_MODIFIERS, "5"))
    assert field.value() == 0.55


def test_modal_input_leaves_shortcuts_alone():
    assert not ModalInput().wants(KeyEvent("Z", CTRL))
    assert not ModalInput().wants(KeyEvent("5", ALT, "5"))
    assert not ModalInput().wants(KeyEvent("A", NO_MODIFIERS, "a"))
    assert not ModalInput().wants(KeyEvent("Shift"))


def test_modal_input_axis_locks_and_frees():
    field = ModalInput()
    field.key(KeyEvent("X"))
    assert field.move(Point(3, 4)) == Point(3, 0)
    field.key(KeyEvent("Y"))
    assert field.move(Point(3, 4)) == Point(0, 4)
    field.key(KeyEvent("Y"))
    assert field.move(Point(3, 4)) == Point(3, 4)


def test_modal_input_typed_goes_along_the_axis():
    field = ModalInput()
    field.key(KeyEvent("Y"))
    field.key(KeyEvent("7", NO_MODIFIERS, "7"))
    assert field.move(Point(3, 4)) == Point(0, 7)


# --- bone tool: precision on G and R -------------------------------------------------


def test_g_with_a_typed_value_and_axis(rig, bone_tool):
    key(bone_tool, "G")
    key(bone_tool, "Y")
    typed(bone_tool, "25")
    key(bone_tool, "Enter")
    assert head(rig, "upper") == Point(50, 125)
    assert not bone_tool._modal


def test_g_locks_the_pointer_to_an_axis(rig, bone_tool):
    bone_tool.move(at(60, 100))
    key(bone_tool, "G")
    key(bone_tool, "X")
    bone_tool.move(at(90, 170))
    assert head(rig, "upper") == Point(80, 100)
    bone_tool.cancel()
    assert head(rig, "upper") == Point(50, 100)


def test_r_with_a_typed_angle(rig, bone_tool):
    bone_tool.start_rotate("upper", "origin")
    typed(bone_tool, "90")
    key(bone_tool, "Enter")
    tip = tip_of(rig, "upper")
    assert tip.x == pytest.approx(50)
    assert tip.y == pytest.approx(150)


def test_typing_is_undone_by_escape(rig, bone_tool):
    key(bone_tool, "G")
    typed(bone_tool, "25")
    key(bone_tool, "Escape")
    assert head(rig, "upper") == Point(50, 100)
    assert not rig.history.can_undo() or rig.history.undo_label() != "Move bone"


def test_keys_are_claimed_only_while_modal(bone_tool):
    assert not bone_tool.wants_key(KeyEvent("5", NO_MODIFIERS, "5"))
    assert not bone_tool.wants_key(KeyEvent("X"))
    key(bone_tool, "G")
    assert bone_tool.wants_key(KeyEvent("5", NO_MODIFIERS, "5"))
    assert bone_tool.wants_key(KeyEvent("X"))


# --- bone tool: S, E, Shift+D, Alt+F, menu -------------------------------------------


def test_s_scales_the_length_with_the_pointer(rig, bone_tool):
    bone_tool.move(at(100, 100))  # 50 from the head
    key(bone_tool, "S")
    bone_tool.move(at(150, 100))  # 100 from the head: twice
    assert skeleton_of(rig).get_bone("upper").length == pytest.approx(100)
    assert head(rig, "fore") == Point(150, 100)  # the child stays on the tip
    bone_tool.press(at(150, 100))
    bone_tool.release(at(150, 100))
    assert skeleton_of(rig).get_bone("upper").length == pytest.approx(100)


def test_s_with_a_typed_factor(rig, bone_tool):
    key(bone_tool, "S")
    typed(bone_tool, "1.5")
    key(bone_tool, "Enter")
    assert skeleton_of(rig).get_bone("upper").length == pytest.approx(75)


def test_s_can_be_cancelled_and_is_one_undo_step(rig, bone_tool):
    bone_tool.move(at(100, 100))
    key(bone_tool, "S")
    bone_tool.move(at(120, 100))
    bone_tool.move(at(150, 100))
    key(bone_tool, "Escape")
    assert skeleton_of(rig).get_bone("upper").length == 50
    key(bone_tool, "S")
    bone_tool.move(at(120, 100))
    bone_tool.move(at(150, 100))
    key(bone_tool, "Enter")
    rig.history.undo()
    assert skeleton_of(rig).get_bone("upper").length == 50


def test_e_extrudes_and_the_tip_follows_the_pointer(rig, bone_tool):
    rig.rig.select_bone("fore")
    key(bone_tool, "E")
    new_id = rig.rig.selected_bone_id
    assert new_id not in ("upper", "fore")
    bone_tool.move(at(140, 180))
    assert head(rig, new_id) == Point(140, 100)
    tip = tip_of(rig, new_id)
    assert tip.x == pytest.approx(140)
    assert tip.y == pytest.approx(180)
    key(bone_tool, "Enter")
    assert skeleton_of(rig).get_bone(new_id).parent == "fore"


def test_e_with_a_typed_length(rig, bone_tool):
    rig.rig.select_bone("fore")
    key(bone_tool, "E")
    new_id = rig.rig.selected_bone_id
    typed(bone_tool, "30")
    key(bone_tool, "Enter")
    assert skeleton_of(rig).get_bone(new_id).length == pytest.approx(30)
    assert tip_of(rig, new_id).x == pytest.approx(170)


def test_cancelling_e_removes_the_bone_and_selects_the_old_one(rig, bone_tool):
    key(bone_tool, "E")
    bone_tool.move(at(10, 10))
    key(bone_tool, "Escape")
    assert len(skeleton_of(rig).bones) == 2
    assert rig.rig.selected_bone_id == "upper"


def test_e_is_one_undo_step(rig, bone_tool):
    key(bone_tool, "E")
    bone_tool.move(at(10, 10))
    bone_tool.move(at(20, 10))
    key(bone_tool, "Enter")
    assert len(skeleton_of(rig).bones) == 3
    rig.history.undo()
    assert len(skeleton_of(rig).bones) == 2


def test_right_click_cancels_e(rig, bone_tool):
    key(bone_tool, "E")
    bone_tool.context_click(at(5, 5))
    assert len(skeleton_of(rig).bones) == 2


def test_shift_d_duplicates_and_grabs(rig, bone_tool):
    bone_tool.move(at(70, 100))
    key(bone_tool, "D", SHIFT)
    copy = rig.rig.selected_bone_id
    assert copy != "upper"
    assert len(skeleton_of(rig).bones) == 4
    bone_tool.move(at(70, 130))
    assert head(rig, copy) == Point(50, 130)
    assert head(rig, "upper") == Point(50, 100)
    key(bone_tool, "Enter")
    rig.history.undo()
    assert len(skeleton_of(rig).bones) == 2


def test_cancelling_shift_d_removes_the_copy(rig, bone_tool):
    key(bone_tool, "D", SHIFT)
    key(bone_tool, "Escape")
    assert len(skeleton_of(rig).bones) == 2
    assert rig.rig.selected_bone_id == "upper"


def test_plain_d_is_left_for_the_dropper(bone_tool):
    assert not bone_tool.wants_key(KeyEvent("D"))


def test_alt_f_switches_direction(rig, bone_tool):
    key(bone_tool, "F", ALT)
    assert head(rig, "upper") == Point(100, 100)
    assert tip_of(rig, "upper").x == pytest.approx(50)
    rig.history.undo()
    assert head(rig, "upper") == Point(50, 100)


def test_keys_need_a_selected_bone(rig, bone_tool):
    rig.rig.select_bone(None)
    for name, mods in (
        ("G", NO_MODIFIERS),
        ("S", NO_MODIFIERS),
        ("E", NO_MODIFIERS),
        ("D", SHIFT),
        ("F", ALT),
    ):
        assert not bone_tool.wants_key(KeyEvent(name, mods))


def labels(items):
    return [i.label for i in items if hasattr(i, "label") and i.label]


def test_the_bone_menu_has_the_new_commands(rig, bone_tool):
    bone_tool.context_click(at(70, 100))
    text = labels(bone_tool.menus[-1])
    for wanted in ("Length (S)", "Extrude (E)", "Duplicate (Shift+D)", "Subdivide",
                   "Switch Direction (Alt+F)", "Symmetrize (.L / .R)"):  # fmt: skip
        assert wanted in text


def test_subdivide_from_the_menu(rig, bone_tool):
    bone_tool.subdivide("upper")
    assert len(skeleton_of(rig).bones) == 3
    rig.history.undo()
    assert len(skeleton_of(rig).bones) == 2


def test_symmetrize_explains_a_missing_side(rig):
    statuses = []
    tool = BoneTool(ToolContext(rig, set_status=statuses.append))
    tool.symmetrize("upper")
    assert any(".L" in s for s in statuses)
    assert len(skeleton_of(rig).bones) == 2


# --- pose tool: G, R, S ---------------------------------------------------------------


def test_pose_r_turns_with_the_pointer(rig, pose_tool):
    pose_tool.move(at(100, 100))
    key(pose_tool, "R")
    pose_tool.move(at(50, 150))  # a quarter turn around the head (50, 100)
    assert skeleton_of(rig).pose.offset("upper").rotation == pytest.approx(90)
    pose_tool.press(at(50, 150))
    pose_tool.release(at(50, 150))
    assert skeleton_of(rig).pose.offset("upper").rotation == pytest.approx(90)
    assert not pose_tool._modal


def test_pose_r_with_a_typed_angle(rig, pose_tool):
    key(pose_tool, "R")
    typed(pose_tool, "-30")
    key(pose_tool, "Enter")
    assert skeleton_of(rig).pose.offset("upper").rotation == pytest.approx(-30)


def test_pose_g_moves_any_bone_in_page_directions(rig, pose_tool):
    rig.rig.set_pose_mode(True)
    rig.rig.select_bone("fore")
    pose_tool.move(at(120, 100))
    key(pose_tool, "G")
    pose_tool.move(at(120, 110))
    assert head(rig, "fore", posed=True) == Point(100, 110)


def test_pose_g_of_a_turned_parent_still_goes_with_the_pointer(rig, pose_tool):
    key(pose_tool, "R")
    typed(pose_tool, "90")
    key(pose_tool, "Enter")
    rig.rig.select_bone("fore")
    before = head(rig, "fore", posed=True)
    pose_tool.move(at(10, 10))
    key(pose_tool, "G")
    pose_tool.move(at(20, 10))  # 10 to the right on the page
    moved = head(rig, "fore", posed=True)
    assert moved.x == pytest.approx(before.x + 10)
    assert moved.y == pytest.approx(before.y)


def test_pose_g_with_a_typed_axis(rig, pose_tool):
    key(pose_tool, "G")
    key(pose_tool, "Y")
    typed(pose_tool, "15")
    key(pose_tool, "Enter")
    assert head(rig, "upper", posed=True) == Point(50, 115)


def test_pose_s_scales_on_both_axes_or_one(rig, pose_tool):
    pose_tool.move(at(100, 100))
    key(pose_tool, "S")
    pose_tool.move(at(150, 100))
    offset = skeleton_of(rig).pose.offset("upper")
    assert (offset.scale_x, offset.scale_y) == (pytest.approx(2), pytest.approx(2))
    key(pose_tool, "X")
    offset = skeleton_of(rig).pose.offset("upper")
    assert (offset.scale_x, offset.scale_y) == (pytest.approx(2), pytest.approx(1))
    key(pose_tool, "Escape")
    assert skeleton_of(rig).pose.is_rest()


def test_pose_s_with_a_typed_factor(rig, pose_tool):
    key(pose_tool, "S")
    typed(pose_tool, "0.5")
    key(pose_tool, "Enter")
    assert skeleton_of(rig).pose.offset("upper").scale_x == pytest.approx(0.5)


def test_a_modal_is_one_undo_step_and_cancels(rig, pose_tool):
    pose_tool.move(at(100, 100))
    key(pose_tool, "R")
    pose_tool.move(at(90, 120))
    pose_tool.move(at(50, 150))
    key(pose_tool, "Enter")
    rig.history.undo()
    assert skeleton_of(rig).pose.is_rest()
    key(pose_tool, "R")
    pose_tool.move(at(50, 150))
    pose_tool.context_click(at(50, 150))
    assert skeleton_of(rig).pose.is_rest()
    assert not pose_tool._modal


def test_pose_modal_keys_when_animating(rig, pose_tool):
    rig.execute(add_animation(rig.document, Animation(id="a", length=10)))
    rig.rig.set_animation("a")
    rig.rig.set_frame(4, rig.document)
    key(pose_tool, "R")
    typed(pose_tool, "45")
    key(pose_tool, "Enter")
    keys = rig.document.animations[0].bone_tracks["upper"]
    assert any(k.frame == 4 and k.offset.rotation == pytest.approx(45) for k in keys)
    assert skeleton_of(rig).pose.is_rest()  # the free pose is not touched


def test_pose_keys_need_a_selected_bone(rig, pose_tool):
    rig.rig.select_bone(None)
    assert not pose_tool.wants_key(KeyEvent("G"))
    assert not pose_tool.wants_key(KeyEvent("R"))
    assert not pose_tool.wants_key(KeyEvent("S"))


# --- pose tool: clear ------------------------------------------------------------------


def posed_up(rig, pose_tool):
    key(pose_tool, "G")
    typed(pose_tool, "10")
    key(pose_tool, "Enter")
    key(pose_tool, "R")
    typed(pose_tool, "20")
    key(pose_tool, "Enter")
    key(pose_tool, "S")
    typed(pose_tool, "2")
    key(pose_tool, "Enter")
    return skeleton_of(rig).pose.offset("upper")


def test_alt_clears_only_its_own_part(rig, pose_tool):
    offset = posed_up(rig, pose_tool)
    assert (offset.x, offset.rotation, offset.scale_x) == (10, 20, 2)
    key(pose_tool, "G", ALT)
    offset = skeleton_of(rig).pose.offset("upper")
    assert (offset.x, offset.rotation, offset.scale_x) == (0, 20, 2)
    key(pose_tool, "R", ALT)
    offset = skeleton_of(rig).pose.offset("upper")
    assert (offset.x, offset.rotation, offset.scale_x) == (0, 0, 2)
    key(pose_tool, "S", ALT)
    offset = skeleton_of(rig).pose.offset("upper")
    assert (offset.x, offset.rotation, offset.scale_x) == (0, 0, 1)
    rig.history.undo()
    assert skeleton_of(rig).pose.offset("upper").scale_x == 2


# --- pose tool: copy and paste -----------------------------------------------------------


@pytest.fixture
def sides(session):
    skeleton = (
        Skeleton(id="s")
        .with_bone(Bone(id="spine", name="spine", bind=BoneTransform(x=100.0, y=100.0)))
        .with_bone(
            Bone(id="l", name="arm.L", parent="spine", length=30.0, bind=BoneTransform(x=20.0))
        )
        .with_bone(
            Bone(
                id="r",
                name="arm.R",
                parent="spine",
                length=30.0,
                bind=BoneTransform(x=-20.0, rotation=180.0),
            )
        )
    )
    session.execute(add_skeleton(session.document, skeleton))
    tool = PoseTool(ToolContext(session))
    tool.activate()
    session.rig.select_bone("l")
    return session, tool


def test_copy_and_paste_a_pose(sides):
    session, tool = sides
    key(tool, "R")
    typed(tool, "30")
    key(tool, "Enter")
    key(tool, "C", CTRL)
    key(tool, "R", ALT)
    assert skeleton_of(session).pose.offset("l").rotation == 0
    key(tool, "V", CTRL)
    assert skeleton_of(session).pose.offset("l").rotation == pytest.approx(30)


def test_paste_mirrored_swaps_the_sides(sides):
    session, tool = sides
    key(tool, "R")
    typed(tool, "30")
    key(tool, "Enter")
    key(tool, "C", CTRL)
    key(tool, "V", Modifiers(ctrl=True, shift=True))
    pose = skeleton_of(session).pose
    assert pose.offset("r").rotation == pytest.approx(-30)
    assert pose.offset("l").rotation == pytest.approx(0)  # the right arm was at rest


def test_paste_is_one_undo_step(sides):
    session, tool = sides
    key(tool, "R")
    typed(tool, "30")
    key(tool, "Enter")
    key(tool, "C", CTRL)
    key(tool, "V", Modifiers(ctrl=True, shift=True))
    session.history.undo()
    pose = skeleton_of(session).pose
    assert pose.offset("l").rotation == pytest.approx(30)
    assert pose.offset("r").rotation == pytest.approx(0)


def test_paste_with_nothing_copied_explains(sides):
    session, _tool = sides
    statuses = []
    tool = PoseTool(ToolContext(session, set_status=statuses.append))
    tool.key_press(KeyEvent("V", CTRL))
    assert any("Copy" in s for s in statuses)


def test_paste_after_the_bones_are_gone_explains(sides):
    session, tool = sides
    statuses = []
    tool.ctx.set_status = statuses.append
    key(tool, "C", CTRL)
    from chareditor.core.commands.skeleton_cmds import remove_skeleton

    session.execute(add_skeleton(session.document, Skeleton(id="other")))
    session.execute(remove_skeleton(session.document, "s"))
    key(tool, "V", CTRL)
    assert any("no longer" in s for s in statuses)


def test_with_no_skeleton_ctrl_v_is_the_usual_paste(sides):
    session, tool = sides
    from chareditor.core.commands.skeleton_cmds import remove_skeleton

    session.execute(remove_skeleton(session.document, "s"))
    assert not tool.wants_key(KeyEvent("V", CTRL))
    assert not tool.wants_key(KeyEvent("C", CTRL))


def test_the_pose_menu(rig, pose_tool):
    pose_tool.context_click(at(70, 100))
    text = labels(pose_tool.menus[-1])
    for wanted in (
        "Move (G)",
        "Rotate (R)",
        "Scale (S)",
        "Clear Rotation (Alt+R)",
        "Copy Pose (Ctrl+C)",
    ):
        assert wanted in text
    assert find_bone(rig.document, "upper") is not None
    assert rig.rig.selected_bone_id == "upper"
