"""Shape Builder, Paint Bucket and Eraser tools."""

import pytest

from chareditor.core.elements import Path, Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.style import Color, Style
from chareditor.core.svg.path_data import parse_path_data
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    OverlayRegion,
    PointerEvent,
    RegionKind,
    ToolContext,
)
from chareditor.tools.eraser_tool import EraserTool
from chareditor.tools.paint_bucket_tool import PaintBucketTool
from chareditor.tools.shape_builder_tool import ShapeBuilderTool

SHIFT = Modifiers(shift=True)
CTRL = Modifiers(ctrl=True)
RED = Color(200, 0, 0)
BLUE = Color(0, 0, 200)


def ev(x, y, mods=NO_MODIFIERS):
    return PointerEvent(Point(x, y), modifiers=mods)


def drag(tool, points, mods=NO_MODIFIERS):
    tool.press(ev(*points[0], mods))
    for p in points[1:]:
        tool.move(ev(*p, mods))
    tool.release(ev(*points[-1], mods))


def click(tool, x, y, mods=NO_MODIFIERS):
    drag(tool, [(x, y)], mods)


def add(session, element, color=RED, stroke=None, width=1.0):
    element.style = Style(fill=color, stroke=stroke, stroke_width=width)
    session.document.layers()[0].append(element)
    return element


def elements(session):
    return list(session.document.layers()[0].children)


def box(node):
    b = node.outline().transformed(node.world_transform()).bbox()
    return tuple(round(v, 3) for v in (b.x, b.y, b.width, b.height))


class Status:
    def __init__(self, session):
        self.messages = []
        self.ctx = ToolContext(session, set_status=self.messages.append)


# --- shape builder --------------------------------------------------------------------


@pytest.fixture
def builder(session):
    a = add(session, Rect(x=0, y=0, width=100, height=100), RED)
    b = add(session, Rect(x=50, y=0, width=100, height=100), BLUE)
    session.selection.set([a.id, b.id])
    tool = ShapeBuilderTool(ToolContext(session))
    tool.activate()
    yield tool, a, b
    tool.deactivate()


def test_builder_fractures_the_selection(builder):
    tool, a, b = builder
    keys = sorted((p.data.bbox().x, p.key) for p in tool.pieces)
    assert keys == [(0, a.id), (50, b.id), (100, b.id)]
    overlays = tool.overlays(1.0)
    assert all(isinstance(o, OverlayRegion) and o.kind == RegionKind.FRAGMENT for o in overlays)


def test_builder_unites_dragged_pieces_and_keeps_only_built_ones(session, builder):
    tool, a, b = builder
    drag(tool, [(20, 50), (70, 50)])
    assert sum(p.built for p in tool.pieces) == 1
    assert tool.key_press(KeyEvent("Enter"))
    (result,) = elements(session)
    assert isinstance(result, Path)
    assert box(result) == (0, 0, 100, 100)
    assert result.style.fill == RED  # style of the first piece dragged over
    assert session.selection.ids == [result.id]
    session.history.undo()
    assert [n.id for n in elements(session)] == [a.id, b.id]


def test_builder_delete_pieces_keeps_the_rest(session, builder):
    tool, _a, _b = builder
    click(tool, 75, 50, SHIFT)
    assert len(tool.pieces) == 2
    tool.apply()
    nodes = elements(session)
    assert sorted((box(n), n.style.fill) for n in nodes) == [
        ((0, 0, 50, 100), RED),
        ((100, 0, 50, 100), BLUE),
    ]


def test_builder_undo_step_reset_and_apply_on_leave(session, builder):
    tool, _a, _b = builder
    click(tool, 75, 50, SHIFT)
    drag(tool, [(20, 50), (120, 50)])  # crosses the hole left by the deleted piece
    assert len(tool.pieces) == 1
    assert tool.wants_key(KeyEvent("Z", CTRL))
    tool.key_press(KeyEvent("Z", CTRL))
    assert len(tool.pieces) == 2
    tool.key_press(KeyEvent("Escape"))
    assert len(tool.pieces) == 3 and not tool.has_steps
    assert not tool.wants_key(KeyEvent("Escape"))
    # Leaving the tool applies pending steps.
    click(tool, 20, 50)
    tool.deactivate()
    tool.activate()
    (kept,) = elements(session)
    assert box(kept) == (0, 0, 50, 100)


def test_builder_follows_selection_and_empty_selection(session, builder):
    tool, a, _b = builder
    session.selection.set([a.id])
    assert len(tool.pieces) == 1
    session.selection.clear()
    assert tool.pieces == []
    click(tool, 20, 50)
    tool.apply()
    assert len(elements(session)) == 2


# --- paint bucket ---------------------------------------------------------------------

RING = parse_path_data("M 20,20 L 120,20 L 120,120 L 20,120 Z M 50,50 L 50,90 L 90,90 L 90,50 Z")


def test_bucket_fills_the_hole_of_a_ring(session):
    add(session, Path(data=RING), RED)
    session.settings.default_style = Style(fill=BLUE, stroke=Color(0, 0, 0))
    status = Status(session)
    tool = PaintBucketTool(status.ctx)
    click(tool, 70, 70)
    filled = elements(session)[-1]
    assert isinstance(filled, Path) and len(elements(session)) == 2
    assert box(filled) == (50, 50, 40, 40)
    assert filled.style.fill == BLUE and filled.style.stroke is None
    assert session.selection.ids == [filled.id]


def test_bucket_refuses_unbounded_area_and_fills_shapes(session):
    add(session, Path(data=RING), RED)
    status = Status(session)
    tool = PaintBucketTool(status.ctx)
    click(tool, 170, 170)
    assert len(elements(session)) == 1
    assert "not bounded" in status.messages[-1]
    # On the ring itself the area is the ring.
    click(tool, 30, 30)
    assert box(elements(session)[-1]) == (20, 20, 100, 100)


def test_bucket_fills_area_closed_by_strokes(session):
    outline = add(session, Rect(x=10, y=10, width=80, height=80), None, Color(0, 0, 0), 4.0)
    tool = PaintBucketTool(ToolContext(session))
    click(tool, 50, 50)
    filled = elements(session)[-1]
    assert filled is not outline
    assert box(filled) == (12, 12, 76, 76)  # inside the stroke


def test_bucket_shift_unions_ctrl_sets_fill_and_grow(session):
    add(session, Path(data=RING), RED)
    tool = PaintBucketTool(ToolContext(session))
    click(tool, 70, 70)
    hole = elements(session)[-1]
    # Shift+click on the ring adds it to the selected fill.
    click(tool, 30, 30, SHIFT)
    assert len(elements(session)) == 2
    assert box(hole) == (20, 20, 100, 100)
    session.settings.default_style = Style(fill=BLUE)
    click(tool, 30, 30, CTRL)
    assert hole.style.fill == BLUE
    session.history.undo()
    session.settings.shapes.bucket_grow = 5.0
    session.selection.clear()
    click(tool, 30, 30)
    assert box(elements(session)[-1]) == (15, 15, 110, 110)


# --- eraser ---------------------------------------------------------------------------


def test_eraser_cuts_filled_shape_in_two(session):
    rect = add(session, Rect(x=0, y=0, width=100, height=60))
    session.settings.shapes.eraser_width = 10
    tool = EraserTool(ToolContext(session))
    drag(tool, [(50, -20), (50, 30), (50, 80)])
    nodes = elements(session)
    assert len(nodes) == 2 and nodes[0].id == rect.id
    assert sorted(box(n) for n in nodes) == [(0, 0, 45, 60), (55, 0, 45, 60)]
    assert all(n.style.fill == RED for n in nodes)
    session.history.undo()
    assert elements(session) == [rect]


def test_eraser_cuts_open_stroke_and_removes_inside_parts(session):
    line = Path(data=parse_path_data("M 0,50 L 100,50"))
    add(session, line, None, Color(0, 0, 0), 2.0)
    tool = EraserTool(ToolContext(session))
    drag(tool, [(50, 0), (50, 100)])
    nodes = elements(session)
    assert sorted(box(n) for n in nodes) == [(0, 50, 45, 0), (55, 50, 45, 0)]


def test_eraser_delete_mode_and_selection_only(session):
    a = add(session, Rect(x=0, y=0, width=40, height=40))
    b = add(session, Rect(x=60, y=0, width=40, height=40))
    session.settings.shapes.eraser_cut = False
    tool = EraserTool(ToolContext(session))
    session.selection.set([b.id])
    drag(tool, [(-10, 20), (110, 20)])
    assert elements(session) == [a]
    session.selection.clear()
    drag(tool, [(-10, 20), (110, 20)])
    assert elements(session) == []
    drag(tool, [(150, 150), (160, 160)])  # nothing there: no history entry
    assert not session.history.can_redo()


def test_eraser_overlays_and_escape(session):
    tool = EraserTool(ToolContext(session))
    tool.move(ev(10, 10))
    assert len(tool.overlays(1.0)) == 1
    tool.press(ev(10, 10))
    tool.move(ev(30, 10))
    (region,) = tool.overlays(1.0)
    assert isinstance(region, OverlayRegion) and region.kind == RegionKind.ERASER
    assert tool.wants_key(KeyEvent("Escape"))
    tool.key_press(KeyEvent("Escape"))
    tool.release(ev(30, 10))
    assert not session.history.can_undo()
