"""The Mesh tool with synthetic events."""

import pytest

from chareditor.core.animation import Animation
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.elements import Path, Rect
from chareditor.core.geometry.transform import Point
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    MouseButton,
    OverlayLine,
    OverlayNode,
    OverlayRubberBand,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.mesh_tool import MeshTool

SHIFT = Modifiers(shift=True)
CTRL = Modifiers(ctrl=True)


def at(x, y, mods=NO_MODIFIERS):
    return PointerEvent(Point(x, y), MouseButton.LEFT, mods)


def click(tool, x, y, mods=NO_MODIFIERS):
    tool.press(at(x, y, mods))
    tool.release(at(x, y, mods))


def drag(tool, a, b, mods=NO_MODIFIERS):
    tool.press(at(*a, mods))
    tool.move(at((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, mods))
    tool.move(at(*b, mods))
    tool.release(at(*b, mods))


@pytest.fixture
def rect(session):
    node = Rect(id="r", x=20, y=20, width=90, height=90)
    session.document.layers()[0].append(node)
    return node


@pytest.fixture
def tool(session, rect):
    session.settings.shapes.mesh_rows = 3
    session.settings.shapes.mesh_cols = 3
    instance = MeshTool(ToolContext(session))
    instance.activate()
    return instance


def with_mesh(tool):
    click(tool, 65, 65)
    return tool.target()


def test_clicking_an_object_gives_it_a_mesh_in_one_undo_step(session, tool, rect):
    click(tool, 65, 65)
    assert session.selection.ids == ["r"]
    assert rect.mesh is not None
    assert (rect.mesh.rows, rect.mesh.cols) == (3, 3)
    session.history.undo()
    assert rect.mesh is None


def test_clicking_empty_space_deselects(session, tool, rect):
    with_mesh(tool)
    click(tool, 190, 190)
    assert session.selection.ids == []


def test_clicking_it_again_keeps_the_same_mesh(tool, rect):
    with_mesh(tool)
    mesh = rect.mesh
    click(tool, 65, 65)
    assert rect.mesh is mesh


def test_a_locked_object_gets_no_mesh(session, tool, rect):
    rect.locked = True
    click(tool, 65, 65)
    assert rect.mesh is None


def test_dragging_a_point_bends_the_art_and_leaves_its_geometry(session, tool, rect):
    with_mesh(tool)
    # (50, 20) is a point of the top row: a third of the way along.
    drag(tool, (50, 20), (50, -10))
    assert tool.selected == {rect.mesh.index(0, 1)}
    assert rect.mesh.offsets[rect.mesh.index(0, 1)].y == pytest.approx(-30)
    assert rect.y == 20
    assert rect.shown_outline().bbox().y == pytest.approx(-10, abs=1.0)


def test_a_drag_is_one_undo_step(session, tool, rect):
    with_mesh(tool)
    drag(tool, (50, 20), (50, -10))
    session.history.undo()
    assert rect.mesh.is_rest()
    assert rect.mesh is not None


def test_several_points_move_together(tool, rect):
    with_mesh(tool)
    click(tool, 50, 20)
    click(tool, 80, 20, SHIFT)
    assert len(tool.selected) == 2
    drag(tool, (50, 20), (50, 0))
    assert rect.mesh.offsets[rect.mesh.index(0, 1)].y == pytest.approx(-20)
    assert rect.mesh.offsets[rect.mesh.index(0, 2)].y == pytest.approx(-20)


def test_shift_click_takes_a_point_off_the_selection(tool):
    with_mesh(tool)
    click(tool, 50, 20)
    click(tool, 80, 20, SHIFT)
    click(tool, 80, 20, SHIFT)
    assert len(tool.selected) == 1


def test_dragging_around_selects_the_points_inside(tool, rect):
    with_mesh(tool)
    drag(tool, (10, 10), (60, 60))
    assert tool.selected == {
        rect.mesh.index(0, 0),
        rect.mesh.index(0, 1),
        rect.mesh.index(1, 0),
        rect.mesh.index(1, 1),
    }
    assert rect.mesh.is_rest()


def test_ctrl_a_selects_every_point(tool, rect):
    with_mesh(tool)
    event = KeyEvent("A", CTRL)
    assert tool.wants_key(event)
    tool.key_press(event)
    assert len(tool.selected) == 16


def test_arrows_nudge_the_selected_points(session, tool, rect):
    with_mesh(tool)
    click(tool, 50, 20)
    session.settings.arrow_step = 4.0
    event = KeyEvent("Down")
    assert tool.wants_key(event)
    tool.key_press(event)
    tool.key_press(KeyEvent("Down", SHIFT))
    assert rect.mesh.offsets[rect.mesh.index(0, 1)].y == pytest.approx(44)


def test_delete_puts_points_back_at_rest(tool, rect):
    with_mesh(tool)
    drag(tool, (50, 20), (50, -10))
    tool.key_press(KeyEvent("Delete"))
    assert rect.mesh.is_rest()


def test_keys_are_left_alone_with_nothing_selected(tool):
    with_mesh(tool)
    assert not tool.wants_key(KeyEvent("Delete"))
    assert not tool.wants_key(KeyEvent("Left"))


def test_esc_deselects_points_then_the_object(session, tool):
    with_mesh(tool)
    click(tool, 50, 20)
    tool.key_press(KeyEvent("Escape"))
    assert not tool.selected
    assert session.selection.ids == ["r"]
    tool.key_press(KeyEvent("Escape"))
    assert session.selection.ids == []


def test_esc_during_a_drag_undoes_it(tool, rect):
    with_mesh(tool)
    tool.press(at(50, 20))
    tool.move(at(50, 0))
    tool.key_press(KeyEvent("Escape"))
    assert rect.mesh.is_rest()


def test_it_shows_the_grid_and_the_rubber_band(tool, rect):
    with_mesh(tool)
    items = tool.overlays(1.0)
    assert sum(isinstance(i, OverlayNode) for i in items) == 16
    assert sum(isinstance(i, OverlayLine) for i in items) == 24
    tool.press(at(5, 5))
    tool.move(at(30, 30))
    assert any(isinstance(i, OverlayRubberBand) for i in tool.overlays(1.0))
    tool.release(at(30, 30))


def test_the_grid_follows_the_moved_points(tool, rect):
    with_mesh(tool)
    drag(tool, (50, 20), (50, -10))
    assert Point(50, -10) in [p for p in tool.page_points(rect)]


# --- commands ---------------------------------------------------------------------------


def test_new_grids_use_the_set_size_and_change_the_object(session, tool, rect):
    tool.set_grid(2, 4)
    click(tool, 65, 65)
    assert (rect.mesh.rows, rect.mesh.cols) == (2, 4)
    tool.set_grid(5, 5)
    assert (rect.mesh.rows, rect.mesh.cols) == (5, 5)
    assert session.settings.shapes.mesh_rows == 5


def test_reset_puts_all_back(tool, rect):
    with_mesh(tool)
    drag(tool, (50, 20), (50, -10))
    tool.reset()
    assert rect.mesh.is_rest()


def test_remove_brings_the_drawn_art_back(tool, rect):
    with_mesh(tool)
    drag(tool, (50, 20), (50, -10))
    tool.remove()
    assert rect.mesh is None
    assert rect.shown_outline().bbox().y == 20


def test_apply_folds_it_into_a_path(session, tool):
    with_mesh(tool)
    drag(tool, (50, 20), (50, -10))
    tool.apply()
    node = session.document.get("r")
    assert isinstance(node, Path)
    assert node.mesh is None
    assert node.data.bbox().y == pytest.approx(-10, abs=1.0)


def test_commands_with_nothing_selected_are_harmless(session, tool):
    session.selection.clear()
    tool.reset()
    tool.remove()
    tool.apply()
    tool.set_grid(4, 4)


# --- animating --------------------------------------------------------------------------


@pytest.fixture
def animating(session, tool, rect):
    with_mesh(tool)
    session.execute(add_animation(session.document, Animation(id="a", length=10)))
    session.rig.set_pose_mode(True)
    session.rig.set_animation("a")
    session.rig.set_frame(4, session.document)
    return session


def test_in_pose_mode_a_move_keys_the_mesh_at_the_frame(animating, tool, rect):
    drag(tool, (50, 20), (50, -10))
    assert rect.mesh.is_rest()
    keys = animating.document.animations[0].mesh_tracks["r"]
    assert [k.frame for k in keys] == [4]
    assert keys[0].offsets[rect.mesh.index(0, 1)].y == pytest.approx(-30)


def test_the_tool_shows_the_mesh_of_the_current_frame(animating, tool, rect):
    drag(tool, (50, 20), (50, -10))
    assert tool.shown_mesh(rect).offsets[rect.mesh.index(0, 1)].y == pytest.approx(-30)
    assert Point(50, -10) in tool.page_points(rect)


def test_dragging_on_another_frame_starts_from_what_is_shown(animating, tool, rect):
    drag(tool, (50, 20), (50, -10))
    animating.rig.set_frame(8, animating.document)
    drag(tool, (50, -10), (50, -20))
    keys = animating.document.animations[0].mesh_tracks["r"]
    assert [k.frame for k in keys] == [4, 8]
    assert keys[1].offsets[rect.mesh.index(0, 1)].y == pytest.approx(-40)


def test_outside_pose_mode_it_is_a_lasting_deformation(animating, tool, rect):
    animating.rig.set_pose_mode(False)
    drag(tool, (50, 20), (50, -10))
    assert not rect.mesh.is_rest()
    assert animating.document.animations[0].mesh_tracks == {}
