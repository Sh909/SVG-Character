"""Arrow keys move the selection (Selector tool), as in Inkscape."""

import pytest

from chareditor.core.document import Document, Group
from chareditor.core.elements import Rect, node_bbox
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.session import Session
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.select_tool import SelectTool

SHIFT = Modifiers(shift=True)
ALT = Modifiers(alt=True)
CTRL = Modifiers(ctrl=True)


@pytest.fixture
def scene():
    session = Session(Document.new(200, 200))
    layer = session.document.layers()[0]
    a, b = Rect(id="a", x=10, y=10, width=5, height=5), Rect(id="b", x=50, y=50, width=5, height=5)
    layer.append(a)
    layer.append(b)
    session.selection.set(["a"])
    return session, SelectTool(ToolContext(session, pixel_size=lambda: 0.25))


def press(tool, key, mods=NO_MODIFIERS):
    return tool.key_press(KeyEvent(key, mods))


@pytest.mark.parametrize(
    ("key", "dx", "dy"), [("Left", -2, 0), ("Right", 2, 0), ("Up", 0, -2), ("Down", 0, 2)]
)
def test_each_arrow_moves_by_the_step(scene, key, dx, dy):
    session, tool = scene
    assert press(tool, key) is True
    box = node_bbox(session.document.get("a"))
    assert (box.x, box.y) == (10 + dx, 10 + dy)
    assert node_bbox(session.document.get("b")).x == 50


def test_the_step_comes_from_the_settings(scene):
    session, tool = scene
    session.settings.arrow_step = 0.5
    press(tool, "Right")
    assert node_bbox(session.document.get("a")).x == 10.5


def test_shift_moves_ten_times_as_far(scene):
    session, tool = scene
    press(tool, "Right", SHIFT)
    assert node_bbox(session.document.get("a")).x == 30


def test_alt_moves_one_screen_pixel(scene):
    session, tool = scene
    press(tool, "Right", ALT)
    assert node_bbox(session.document.get("a")).x == 10.25
    press(tool, "Right", Modifiers(alt=True, shift=True))
    assert node_bbox(session.document.get("a")).x == 12.75


def test_ctrl_is_left_alone(scene):
    session, tool = scene
    assert press(tool, "Right", CTRL) is False
    assert node_bbox(session.document.get("a")).x == 10
    assert not session.history.can_undo()


def test_without_a_selection_the_key_is_not_used(scene):
    session, tool = scene
    session.selection.clear()
    assert press(tool, "Right") is False
    assert not session.history.can_undo()


def test_presses_in_a_row_are_one_undo_step(scene):
    session, tool = scene
    for _ in range(5):
        press(tool, "Right")
    press(tool, "Down")
    a = session.document.get("a")
    assert (node_bbox(a).x, node_bbox(a).y) == (20, 12)
    session.history.undo()
    assert (node_bbox(a).x, node_bbox(a).y) == (10, 10)
    assert not session.history.can_undo()
    session.history.redo()
    assert (node_bbox(a).x, node_bbox(a).y) == (20, 12)


def test_another_selection_is_another_undo_step(scene):
    session, tool = scene
    press(tool, "Right")
    session.selection.set(["b"])
    press(tool, "Right")
    session.history.undo()
    assert node_bbox(session.document.get("b")).x == 50
    assert node_bbox(session.document.get("a")).x == 12


def test_another_edit_ends_the_step(scene):
    session, tool = scene
    press(tool, "Right")
    tool.press(PointerEvent(Point(12, 12), MouseButton.LEFT))
    tool.move(PointerEvent(Point(32, 12), MouseButton.LEFT))
    tool.release(PointerEvent(Point(32, 12), MouseButton.LEFT))
    dragged = node_bbox(session.document.get("a")).x
    assert dragged != 12
    press(tool, "Right")
    session.history.undo()
    assert node_bbox(session.document.get("a")).x == pytest.approx(dragged)


def test_moving_with_the_keys_after_saving_marks_it_changed(scene, tmp_path):
    session, tool = scene
    press(tool, "Right")
    session.save(tmp_path / "a.chrproj")
    assert not session.is_modified()
    press(tool, "Right")
    assert session.is_modified()


def test_several_objects_and_a_group_move_together(scene):
    session, tool = scene
    session.selection.set(["a", "b"])
    press(tool, "Up")
    assert node_bbox(session.document.get("a")).y == 8
    assert node_bbox(session.document.get("b")).y == 48


def test_a_transformed_parent_still_moves_in_page_coordinates(scene):
    session, tool = scene
    layer = session.document.layers()[0]
    group = Group(id="g", transform=Transform.rotate(90))
    inner = Rect(id="i", x=0, y=-40, width=5, height=5)
    group.append(inner)
    layer.append(group)
    session.selection.set(["i"])
    before = node_bbox(inner)
    press(tool, "Right")
    after = node_bbox(inner)
    assert after.x - before.x == pytest.approx(2)
    assert after.y - before.y == pytest.approx(0)


def test_locked_objects_do_not_move(scene):
    session, tool = scene
    session.document.get("a").locked = True
    assert press(tool, "Right") is False
    assert node_bbox(session.document.get("a")).x == 10


def test_no_nudging_during_a_drag(scene):
    session, tool = scene
    tool.press(PointerEvent(Point(12, 12), MouseButton.LEFT))
    tool.move(PointerEvent(Point(20, 12), MouseButton.LEFT))
    x = node_bbox(session.document.get("a")).x
    assert press(tool, "Right") is False
    assert node_bbox(session.document.get("a")).x == x
