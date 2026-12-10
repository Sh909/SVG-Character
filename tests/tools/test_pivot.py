import pytest
from lxml import etree

from chareditor.core.commands.document_cmds import transform_nodes
from chareditor.core.document import Document
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.project import serializer
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.core.svg.importer import import_svg_bytes
from chareditor.tools.base import (
    NO_MODIFIERS,
    HandleKind,
    Modifiers,
    OverlayHandle,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.select_tool import HandleMode, SelectTool
from chareditor.tools.snapping import SnapKind, Snapper

SHIFT = Modifiers(shift=True)


@pytest.fixture
def rect(session):
    rect = Rect(id="arm", x=100, y=90, width=60, height=20)
    session.document.layers()[0].append(rect)
    session.selection.set(["arm"])
    return rect


@pytest.fixture
def tool(session, rect):
    session.settings.snap.enabled = False
    tool = SelectTool(ToolContext(session))
    tool.handle_mode = HandleMode.ROTATE
    return tool


def drag(tool, start, end, mods=NO_MODIFIERS):
    tool.press(PointerEvent(Point(*start), modifiers=mods))
    tool.move(PointerEvent(Point(*end), modifiers=mods))
    tool.release(PointerEvent(Point(*end), modifiers=mods))


def center_handle(tool):
    return next(
        o
        for o in tool.overlays(1.0)
        if isinstance(o, OverlayHandle) and o.kind == HandleKind.CENTER
    )


def test_drag_center_sets_pivot_and_rotation_uses_it(session, tool, rect):
    assert center_handle(tool).pos == Point(130, 100)
    drag(tool, (130, 100), (105, 100))
    assert rect.pivot == pytest.approx(Point(105, 100))
    assert center_handle(tool).pos == pytest.approx(Point(105, 100))
    # Rotating 90° around the pivot (the shoulder end) swings the arm down.
    tool.handle_mode = HandleMode.ROTATE
    drag(tool, (160, 110), (95, 155))  # (55, 10) from the pivot turned 90°
    world = rect.world_transform()
    assert world.map((160, 100)) == pytest.approx(Point(105, 155), abs=1e-6)
    assert world.map(rect.pivot) == pytest.approx(Point(105, 100), abs=1e-6)


def test_shift_click_center_resets_pivot(session, tool, rect):
    rect.pivot = Point(105, 100)
    tool.press(PointerEvent(Point(105, 100), modifiers=SHIFT))
    tool.release(PointerEvent(Point(105, 100), modifiers=SHIFT))
    assert rect.pivot is None


def test_pivot_follows_folded_transforms(session, rect):
    rect.pivot = Point(105, 100)
    session.execute(transform_nodes(session.document, ["arm"], Transform.translate(10, 5)))
    assert rect.x == 110 and rect.transform.is_identity()
    assert rect.pivot == pytest.approx(Point(115, 105))
    session.execute(transform_nodes(session.document, ["arm"], Transform.scale(2)))
    assert rect.world_transform().map(rect.pivot) == pytest.approx(Point(230, 210))


def test_pivots_are_snap_targets(session, rect):
    session.settings.snap.enabled = True
    rect.pivot = Point(105, 100)
    result = Snapper(session).snap_point(Point(106, 102), 1.0)
    assert result.kind == SnapKind.PIVOT and result.point == pytest.approx(Point(105, 100))


def test_pivot_saved_in_project_and_as_inkscape_center():
    doc = Document.new(200, 200)
    rect = Rect(id="arm", x=100, y=90, width=60, height=20, pivot=Point(105, 95))
    doc.layers()[0].append(rect)
    back = serializer.document_from_dict(serializer.document_to_dict(doc)).get("arm")
    assert back.pivot == Point(105, 95)
    data = export_svg_bytes(doc)
    el = etree.fromstring(data).find(".//{http://www.w3.org/2000/svg}rect")
    ink = "{http://www.inkscape.org/namespaces/inkscape}"
    # Offset from the bbox center (130, 100), y up as in Inkscape.
    assert el.get(f"{ink}transform-center-x") == "-25"
    assert el.get(f"{ink}transform-center-y") == "5"
    imported = import_svg_bytes(data).document.layers()[0].children[0]
    assert imported.pivot == pytest.approx(Point(105, 95))
