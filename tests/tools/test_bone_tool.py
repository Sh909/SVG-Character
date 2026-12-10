import pytest

from chareditor.core.geometry.transform import Point
from chareditor.core.rig import find_bone
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.bone_tool import BoneTool

SHIFT = Modifiers(shift=True)
ALT = Modifiers(alt=True)


@pytest.fixture
def tool(session):
    session.settings.snap.enabled = False
    tool = BoneTool(ToolContext(session))
    tool.activate()
    return tool


def drag(tool, start, end, mods=NO_MODIFIERS):
    tool.press(PointerEvent(Point(*start), modifiers=mods))
    for t in (0.5, 1.0):
        p = (start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t)
        tool.move(PointerEvent(Point(*p), modifiers=mods))
    tool.release(PointerEvent(Point(*end), modifiers=mods))


def world(session, bone_id, posed=False):
    skeleton, bone = find_bone(session.document, bone_id)
    w = skeleton.world_transforms(posed)[bone_id]
    return w.map((0, 0)), bone.tip(w)


def test_drag_creates_root_bone_in_new_skeleton_then_connected_child(session, tool):
    session.rig.set_pose_mode(True)
    tool.activate()
    assert not session.rig.pose_mode  # bones are built at rest
    drag(tool, (20, 100), (80, 100))
    (skeleton,) = session.document.skeletons
    (root,) = skeleton.bones
    assert session.rig.selected_bone_id == root.id
    assert root.length == pytest.approx(60) and root.parent is None
    # From the tip: connected child.
    drag(tool, (80, 100), (80, 140))
    child = session.document.skeletons[0].bones[1]
    assert child.parent == root.id
    assert (child.bind.x, child.bind.y) == pytest.approx((60, 0))
    origin, tip = world(session, child.id)
    assert origin == pytest.approx(Point(80, 100)) and tip == pytest.approx(Point(80, 140))
    # One undo step per drag.
    session.history.undo()
    assert len(session.document.skeletons[0].bones) == 1


def test_drag_elsewhere_makes_disconnected_child_or_new_skeleton(session, tool):
    drag(tool, (20, 20), (60, 20))
    root = session.rig.selected_bone_id
    drag(tool, (100, 100), (100, 150), SHIFT)  # child of the selected bone
    bones = session.document.skeletons[0].bones
    assert bones[1].parent == root
    assert world(session, bones[1].id)[0] == pytest.approx(Point(100, 100))
    # Click on empty canvas deselects; the next drag starts a new skeleton.
    tool.press(PointerEvent(Point(150, 180)))
    tool.release(PointerEvent(Point(150, 180)))
    assert session.rig.selected_bone_id is None
    drag(tool, (150, 180), (190, 180))
    assert len(session.document.skeletons) == 2


def test_shift_snaps_the_angle(session, tool):
    drag(tool, (20, 20), (70, 27), SHIFT)
    bone = session.document.skeletons[0].bones[0]
    assert bone.bind.rotation == pytest.approx(15)  # 7.97° rounds to the 15° step
    session.rig.select_bone(None)
    drag(tool, (20, 120), (70, 127))
    assert session.document.skeletons[1].bones[0].bind.rotation == pytest.approx(7.9696, abs=1e-3)


def test_move_and_aim_bones(session, tool):
    drag(tool, (20, 100), (80, 100))
    drag(tool, (80, 100), (120, 100))
    root, child = session.document.skeletons[0].bones
    # Drag the root's body: the whole chain moves.
    drag(tool, (50, 100), (50, 130))
    assert world(session, child.id)[1] == pytest.approx(Point(120, 130))
    # Alt+drag the root's tip aims it; the connected child stays on the tip.
    drag(tool, (80, 130), (20, 70), ALT)
    origin, tip = world(session, root.id)
    assert origin == pytest.approx(Point(20, 130)) and tip == pytest.approx(Point(20, 70))
    assert world(session, child.id)[0] == pytest.approx(Point(20, 70))


def test_delete_escape_and_hover(session, tool):
    drag(tool, (20, 100), (80, 100))
    drag(tool, (80, 100), (120, 100))
    root = session.document.skeletons[0].bones[0].id
    tool.move(PointerEvent(Point(50, 101), button=MouseButton.NONE))
    assert tool.hot_bone() == root
    session.rig.select_bone(root)
    assert tool.wants_key(KeyEvent("Delete"))
    tool.key_press(KeyEvent("Delete"))
    assert session.document.skeletons[0].bones == ()  # children go too
    assert session.rig.selected_bone_id is None
    # Esc during a drag cancels the new bone.
    tool.press(PointerEvent(Point(20, 20)))
    tool.move(PointerEvent(Point(60, 60)))
    tool.key_press(KeyEvent("Escape"))
    assert session.document.skeletons[0].bones == ()
