import pytest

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
from chareditor.tools.bones import bone_overlays

SHIFT = Modifiers(shift=True)


@pytest.fixture
def menus():
    return []


@pytest.fixture
def tool(session, menus):
    session.execute(add_skeleton(session.document, Skeleton(id="sk", bones=(
        Bone(id="spine", name="Spine", length=50, bind=BoneTransform(100, 100)),
        Bone(id="neck", name="Neck", parent="spine", length=20, bind=BoneTransform(50, 0)),
        Bone(id="arm", name="Arm", length=30, bind=BoneTransform(20, 40)),  # a root
    ))))  # fmt: skip
    ctx = ToolContext(session, show_menu=menus.append, ask_text=lambda _t, _l, _d: " Head ")
    tool = BoneTool(ctx)
    tool.activate()
    return tool


def ends(session, bone_id):
    skeleton, bone = find_bone(session.document, bone_id)
    w = skeleton.world_transforms(False)[bone_id]
    return w.map((0, 0)), bone.tip(w)


def key(tool, name, mods=NO_MODIFIERS):
    event = KeyEvent(name, mods)
    return tool.wants_key(event) and tool.key_press(event)


def item(items, label):
    return next(i for i in items if i.label == label)


def test_g_moves_the_bone_and_attaches_its_head_to_a_tip(session, tool):
    assert not key(tool, "G")  # no bone selected
    session.rig.select_bone("arm")
    assert not key(tool, "G", SHIFT)
    tool.move(PointerEvent(Point(30, 40)))
    assert key(tool, "G")
    tool.move(PointerEvent(Point(60, 50)))  # free move by (30, 10)
    assert ends(session, "arm")[0] == pytest.approx(Point(50, 50))
    tool.move(PointerEvent(Point(161, 101)))  # head near the spine's tip (150, 100)
    assert ends(session, "arm")[0] == pytest.approx(Point(150, 100))
    assert tool.overlays(1.0)[0].label == "bone tip"
    tool.press(PointerEvent(Point(161, 101)))  # click confirms
    tool.release(PointerEvent(Point(161, 101)))
    _skeleton, arm = find_bone(session.document, "arm")
    assert arm.parent == "spine" and arm.bind.x == pytest.approx(50) and arm.bind.y == 0
    assert list(ends(session, "arm")) == [
        pytest.approx(Point(150, 100)),
        pytest.approx(Point(180, 100)),
    ]
    session.history.undo()  # one step
    assert find_bone(session.document, "arm")[1].parent is None
    assert ends(session, "arm")[0] == pytest.approx(Point(20, 40))


def test_g_cancels_and_does_not_attach_to_its_own_children(session, tool):
    session.rig.select_bone("spine")
    tool.move(PointerEvent(Point(100, 100)))
    key(tool, "G")
    tool.move(PointerEvent(Point(170, 100)))  # own child's tip is no target
    assert tool._attach_to is None
    assert ends(session, "spine")[0] == pytest.approx(Point(170, 100))
    assert key(tool, "Escape")
    assert ends(session, "spine")[0] == pytest.approx(Point(100, 100))
    key(tool, "G")
    tool.move(PointerEvent(Point(120, 100)))
    tool.context_click(PointerEvent(Point(120, 100), button=MouseButton.RIGHT))  # cancels
    assert ends(session, "spine")[0] == pytest.approx(Point(100, 100))


def test_r_rotates_around_the_head_or_the_tail(session, tool, menus):
    session.rig.select_bone("spine")
    tool.move(PointerEvent(Point(150, 120)))
    assert key(tool, "R")
    item(menus[-1], "Rotate around Tail").action()
    tool.move(PointerEvent(Point(170, 100)))  # 90° counterclockwise around (150, 100)
    assert close(ends(session, "spine"), (150, 150), (150, 100))
    assert ends(session, "neck")[1] == pytest.approx(Point(150, 80), abs=1e-6)  # children follow
    key(tool, "Enter")
    session.history.undo()
    tool.move(PointerEvent(Point(150, 100)))
    key(tool, "R")
    item(menus[-1], "Rotate around Head").action()
    tool.move(PointerEvent(Point(103, 152)))
    tool.move(PointerEvent(Point(103, 152), modifiers=SHIFT))  # snaps to 90°
    key(tool, "Enter")
    assert close(ends(session, "spine"), (100, 100), (100, 150))


def test_right_click_menu_parents_connects_renames_and_deletes(session, tool, menus):
    def menu_for(bone_id, at):
        tool.context_click(PointerEvent(Point(*at), button=MouseButton.RIGHT))
        assert session.rig.selected_bone_id == bone_id
        return menus[-1]

    items = menu_for("arm", (35, 40))
    assert not item(items, "Clear Parent").enabled
    parents = item(items, "Set Parent").children
    assert [p.label for p in parents] == ["Spine", "Neck"]
    parents[0].action()  # keeps the arm where it is: a dashed link appears
    assert find_bone(session.document, "arm")[1].parent == "spine"
    assert ends(session, "arm")[0] == pytest.approx(Point(20, 40))
    assert any(type(i).__name__ == "OverlayBoneLink" for i in bone_overlays(session))
    item(menu_for("arm", (35, 40)), "Connect to Parent").action()
    assert ends(session, "arm")[0] == pytest.approx(Point(150, 100))
    assert not item(menu_for("arm", (180, 100)), "Connect to Parent").enabled
    item(menu_for("arm", (180, 100)), "Clear Parent").action()
    assert find_bone(session.document, "arm")[1].parent is None
    assert not any(type(i).__name__ == "OverlayBoneLink" for i in bone_overlays(session))
    neck_items = menu_for("neck", (170, 100))
    assert [p.label for p in item(neck_items, "Set Parent").children] == ["Spine", "Arm"]
    item(neck_items, "Rename…").action()
    assert find_bone(session.document, "neck")[1].name == "Head"
    item(menu_for("neck", (170, 100)), "Delete Bone").action()
    assert find_bone(session.document, "neck") is None
    tool.context_click(PointerEvent(Point(5, 5), button=MouseButton.RIGHT))  # no bone: no menu
    assert len(menus) == 6


def close(points, *expected):
    return all(
        p == pytest.approx(Point(*e), abs=1e-6) for p, e in zip(points, expected, strict=True)
    )
