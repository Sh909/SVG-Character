import pytest

from chareditor.core.commands.skeleton_cmds import add_skeleton, bind_nodes
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.rig import find_bone
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.core.style import Color, Style
from chareditor.tools.base import NO_MODIFIERS, KeyEvent, Modifiers, PointerEvent, ToolContext
from chareditor.tools.pose_tool import PoseTool

SHIFT = Modifiers(shift=True)


@pytest.fixture
def tool(session):
    doc = session.document
    doc.layers()[0].append(
        Rect(id="fore", x=150, y=95, width=30, height=10, style=Style(fill=Color(0, 0, 0)))
    )
    session.execute(add_skeleton(doc, Skeleton(id="sk", bones=(
        Bone(id="upper", length=50, bind=BoneTransform(100, 100)),
        Bone(id="lower", parent="upper", length=30, bind=BoneTransform(50, 0)),
    ))))  # fmt: skip
    session.execute(bind_nodes(doc, ["fore"], "lower"))
    session.selection.set(["fore"])
    tool = PoseTool(ToolContext(session))
    tool.activate()
    return tool


def drag(tool, start, end, mods=NO_MODIFIERS):
    tool.press(PointerEvent(Point(*start), modifiers=mods))
    for t in (0.5, 1.0):
        p = (start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t)
        tool.move(PointerEvent(Point(*p), modifiers=mods))
    tool.release(PointerEvent(Point(*end), modifiers=mods))


def tip(session, bone_id):
    skeleton, bone = find_bone(session.document, bone_id)
    return bone.tip(skeleton.world_transforms(True)[bone_id])


def test_activate_enters_pose_mode_and_clears_art_selection(session, tool):
    assert session.rig.pose_mode and session.selection.is_empty()


def test_rotate_bone_children_and_art_follow(session, tool):
    drag(tool, (125, 100), (100, 125))  # drag the upper arm's body down
    assert tip(session, "upper") == pytest.approx(Point(100, 150), abs=1e-6)
    assert tip(session, "lower") == pytest.approx(Point(100, 180), abs=1e-6)
    fore = session.document.get("fore")
    corner = session.rig.display(session.document).world(fore).map((180, 100))
    assert corner == pytest.approx(Point(100, 180), abs=1e-6)
    assert fore.x == 150  # the art is unchanged
    # The bind pose is unchanged and the drag is one undo step.
    skeleton = session.document.skeletons[0]
    assert skeleton.get_bone("upper").bind.rotation == 0
    session.history.undo()
    assert session.document.skeletons[0].pose.is_rest()


def test_child_rotation_is_relative_to_parent_and_shift_snaps(session, tool):
    drag(tool, (125, 100), (100, 125))  # upper down (90°)
    drag(tool, (100, 165), (95, 178), SHIFT)
    skeleton = session.document.skeletons[0]
    lower = skeleton.pose.get(skeleton.get_bone("lower"))
    world = 90 + lower.rotation
    assert world % 15 == pytest.approx(0, abs=1e-6)


def test_move_root_origin_and_select_bone_from_art(session, tool):
    drag(tool, (100, 100), (120, 130))
    assert tip(session, "lower") == pytest.approx(Point(200, 130))
    # Click on the posed forearm selects its bone.
    session.rig.select_bone(None)
    tool.press(PointerEvent(Point(185, 130)))
    tool.release(PointerEvent(Point(185, 130)))
    assert session.rig.selected_bone_id == "lower"
    tool.press(PointerEvent(Point(10, 10)))
    tool.release(PointerEvent(Point(10, 10)))
    assert session.rig.selected_bone_id is None


def test_escape_cancels_a_drag(session, tool):
    tool.press(PointerEvent(Point(125, 100)))
    tool.move(PointerEvent(Point(100, 125)))
    tool.key_press(KeyEvent("Escape"))
    assert session.document.skeletons[0].pose.is_rest()
