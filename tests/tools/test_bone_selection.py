import pytest

from chareditor.core.commands.skeleton_cmds import add_skeleton
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.rig import find_bone
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.core.style import Color, Style
from chareditor.tools.base import (
    NO_MODIFIERS,
    HandleKind,
    KeyEvent,
    Modifiers,
    OverlayBone,
    OverlayBoneLink,
    OverlayHandle,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.bones import bone_overlays
from chareditor.tools.pose_tool import PoseTool
from chareditor.tools.select_tool import SelectTool

SHIFT = Modifiers(shift=True)


@pytest.fixture
def rigged(session):
    doc = session.document
    doc.layers()[0].append(
        Rect(id="body", x=0, y=150, width=40, height=40, style=Style(fill=Color(0, 0, 0)))
    )
    session.execute(add_skeleton(doc, Skeleton(id="sk", bones=(
        Bone(id="spine", length=50, bind=BoneTransform(100, 100)),
        Bone(id="neck", parent="spine", length=20, bind=BoneTransform(50, 0)),
        # Starts 30 units below the spine's tip: not connected.
        Bone(id="arm", parent="spine", length=40, bind=BoneTransform(50, 30)),
    ))))  # fmt: skip
    return session


def click(tool, pos, mods=NO_MODIFIERS):
    tool.press(PointerEvent(Point(*pos), modifiers=mods))
    tool.release(PointerEvent(Point(*pos), modifiers=mods))


def test_unconnected_bones_get_a_link_to_their_parents_tip(rigged):
    items = bone_overlays(rigged)
    links = [i for i in items if isinstance(i, OverlayBoneLink)]
    assert links == [OverlayBoneLink(Point(150, 130), Point(150, 100))]
    assert len([i for i in items if isinstance(i, OverlayBone)]) == 3
    # The link follows the pose.
    rigged.rig.set_pose_mode(True)
    rigged.rig.set_show_bones(False)
    assert bone_overlays(rigged) == []


def test_selector_picks_bones_with_objects_for_binding(rigged):
    tool = SelectTool(ToolContext(rigged))
    selection, rig = rigged.selection, rigged.rig
    click(tool, (20, 170))
    assert selection.ids == ["body"] and rig.selected_bone_id is None
    click(tool, (125, 100), SHIFT)  # Shift+click a bone keeps the objects
    assert selection.ids == ["body"] and rig.selected_bone_id == "spine"
    click(tool, (125, 100), SHIFT)  # again: the bone is deselected
    assert rig.selected_bone_id is None
    click(tool, (125, 100), SHIFT)
    click(tool, (20, 170), SHIFT)  # Shift+click an object keeps the bone
    assert selection.ids == [] and rig.selected_bone_id == "spine"
    click(tool, (20, 170), SHIFT)
    assert selection.ids == ["body"] and rig.selected_bone_id == "spine"
    click(tool, (170, 130))  # a bone without Shift: only that bone
    assert selection.ids == [] and rig.selected_bone_id == "arm"
    click(tool, (20, 170))  # an object without Shift deselects the bone
    assert rig.selected_bone_id is None
    tool.move(PointerEvent(Point(125, 100)))
    assert tool.hot_bone() == "spine"
    click(tool, (125, 100), SHIFT)
    tool.key_press(KeyEvent("Escape"))
    assert selection.ids == [] and rig.selected_bone_id is None


def test_pose_tool_shows_and_drags_the_selected_bones_handles(rigged):
    tool = PoseTool(ToolContext(rigged))
    tool.activate()
    assert tool.overlays(1.0) == []
    rigged.rig.select_bone("spine")
    rotate, move = tool.overlays(1.0)
    assert rotate == OverlayHandle(Point(164, 100), HandleKind.ROTATE, 0.0)
    assert move == OverlayHandle(Point(100, 100), HandleKind.MOVE, 0.0)
    rigged.rig.select_bone("neck")
    (only,) = tool.overlays(1.0)  # not a root bone: no move handle
    assert only.kind == HandleKind.ROTATE and only.pos == Point(184, 100)
    tool.move(PointerEvent(Point(184, 100)))
    assert tool.overlays(1.0)[0].hot
    # Dragging the rotate arrow turns the bone around its origin.
    tool.press(PointerEvent(Point(184, 100)))
    tool.move(PointerEvent(Point(150, 134)))
    tool.release(PointerEvent(Point(150, 134)))
    skeleton, bone = find_bone(rigged.document, "neck")
    tip = bone.tip(skeleton.world_transforms(True)["neck"])
    assert tip == pytest.approx(Point(150, 120), abs=1e-6)
