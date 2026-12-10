import pytest
from lxml import etree

from chareditor.core.clipping import all_nodes, clip_area, masks_for
from chareditor.core.commands.clip_cmds import ClipError, release_clip_nodes, set_clip_nodes
from chareditor.core.commands.document_cmds import transform_nodes
from chareditor.core.commands.history import History
from chareditor.core.commands.structure_cmds import StructureError, ungroup_nodes
from chareditor.core.document import Document, Group
from chareditor.core.elements import Ellipse, Rect
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.project import serializer
from chareditor.core.style import Color, Style
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.core.svg.importer import import_svg_bytes
from chareditor.render import geometry
from chareditor.render.offscreen import render_to_image

RED = Style(fill=Color(255, 0, 0), stroke=None)
WHITE = Style(fill=Color(255, 255, 255), stroke=None)


def rounded(box):
    return tuple(round(v, 3) for v in (box.x, box.y, box.width, box.height))


@pytest.fixture
def doc():
    doc = Document.new(100, 100)
    layer = doc.layers()[0]
    layer.append(Rect(id="body", x=0, y=0, width=100, height=100, style=RED))
    layer.append(Rect(id="window", x=0, y=0, width=50, height=100, style=WHITE))
    return doc


def run(doc, cmd):
    history = History(doc)
    history.execute(cmd)
    return history


def test_set_clip_takes_top_object_and_undo(doc):
    cmd, ids = set_clip_nodes(doc, ["body", "window"])
    history = run(doc, cmd)
    body = doc.get("body")
    assert ids == ["body"] and doc.find("window") is None
    assert isinstance(body.clip, Rect) and body.clip.id != "window"
    assert rounded(clip_area(body).bbox()) == (0, 0, 50, 100)
    history.undo()
    assert doc.get("body").clip is None and doc.find("window") is not None


def test_set_clip_errors_and_each_object_gets_a_copy(doc):
    with pytest.raises(ClipError):
        set_clip_nodes(doc, ["body"])
    doc.layers()[0].insert(0, Ellipse(id="eye", cx=10, cy=10, rx=5, ry=5, style=RED))
    cmd, ids = set_clip_nodes(doc, ["eye", "body", "window"])
    assert ids == ["eye", "body"]
    run(doc, cmd)
    eye, body = doc.get("eye"), doc.get("body")
    assert eye.clip is not None and body.clip is not None and eye.clip is not body.clip
    assert eye.clip.id != body.clip.id


def test_clip_follows_owner_when_moved_or_scaled(doc):
    run(doc, set_clip_nodes(doc, ["body", "window"])[0])
    body = doc.get("body")
    run(doc, transform_nodes(doc, ["body"], Transform.translate(10, 5)))
    assert body.x == 10 and body.transform.is_identity()  # folded into the rect
    world = clip_area(body).transformed(body.world_transform())
    assert rounded(world.bbox()) == (10, 5, 50, 100)
    run(doc, transform_nodes(doc, ["body"], Transform.scale(2)))
    world = clip_area(body).transformed(body.world_transform())
    assert rounded(world.bbox()) == (20, 10, 100, 200)


def test_release_clip_puts_it_back_in_place(doc):
    run(doc, set_clip_nodes(doc, ["body", "window"])[0])
    run(doc, transform_nodes(doc, ["body"], Transform.translate(10, 0)))
    cmd, ids = release_clip_nodes(doc, ["body"])
    history = run(doc, cmd)
    layer = doc.layers()[0]
    body, released = layer.children
    assert body.clip is None and ids == ["body", released.id]
    assert rounded(geometry.node_bbox(released)) == (10, 0, 50, 100)
    history.undo()
    assert doc.get("body").clip is not None and len(layer.children) == 1
    with pytest.raises(ClipError):
        release_clip_nodes(doc, ["body"], "mask")


def test_group_clip_applies_to_children_and_blocks_ungroup(doc):
    layer = doc.layers()[0]
    body = doc.get("body")
    layer.remove(body)
    layer.remove(doc.get("window"))
    group = Group(id="g", children=[body], transform=Transform.translate(20, 0))
    group.clip = Rect(x=0, y=0, width=30, height=30)
    layer.insert(0, group)
    assert rounded(clip_area(body).bbox()) == (0, 0, 30, 30)
    assert rounded(geometry.node_bbox(group)) == (20, 0, 30, 30)
    assert geometry.hit_test(doc, Point(25, 10)) is body
    assert geometry.hit_test(doc, Point(25, 60)) is None  # clipped away
    with pytest.raises(StructureError):
        ungroup_nodes(doc, ["g"])


def test_render_clip_and_luminance_mask(doc, qapp):
    body = doc.get("body")
    doc.layers()[0].remove(doc.get("window"))
    body.clip = Rect(x=0, y=0, width=50, height=100)
    image = render_to_image(doc)
    assert image.pixelColor(25, 50).red() == 255
    assert image.pixelColor(75, 50).alpha() == 0
    body.clip = None
    body.mask = Group(children=[
        Rect(x=0, y=0, width=50, height=100, style=WHITE),
        Rect(x=50, y=0, width=50, height=100, style=Style(fill=Color(128, 128, 128))),
    ])  # fmt: skip
    assert masks_for(body)
    image = render_to_image(doc, scale=2)
    assert image.pixelColor(50, 100).alpha() == 255
    assert image.pixelColor(150, 100).alpha() == pytest.approx(128, abs=3)


def test_project_round_trip_and_fresh_ids(doc):
    run(doc, set_clip_nodes(doc, ["body", "window"])[0])
    body = doc.get("body")
    body.mask = Group(children=[Ellipse(cx=5, cy=5, rx=5, ry=5)])
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    back = loaded.get("body")
    assert isinstance(back.clip, Rect) and back.clip.width == 50
    assert isinstance(back.mask, Group) and isinstance(back.mask.children[0], Ellipse)
    clone = serializer.clone_with_new_ids(body)
    old = {n.id for n in all_nodes(body)}
    assert not old & {n.id for n in all_nodes(clone)}


def test_svg_round_trip(doc):
    run(doc, set_clip_nodes(doc, ["body", "window"])[0])
    doc.get("body").mask = Rect(x=0, y=0, width=10, height=10, style=WHITE)
    data = export_svg_bytes(doc)
    root = etree.fromstring(data)
    svg = "{http://www.w3.org/2000/svg}"
    rect = root.find(f".//{svg}rect[@id='body']")
    assert rect.get("clip-path") == "url(#clip-body)" and rect.get("mask") == "url(#mask-body)"
    assert root.find(f".//{svg}clipPath").get("clipPathUnits") == "userSpaceOnUse"
    result = import_svg_bytes(data)
    assert result.warnings == []
    back = result.document.layers()[0].children[0]
    assert rounded(back.clip.outline().bbox()) == (0, 0, 50, 100)
    assert isinstance(back.mask, Rect)


def test_svg_import_object_bounding_box_units_and_missing_target():
    data = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
        b'<defs><clipPath id="c" clipPathUnits="objectBoundingBox">'
        b'<rect width="0.5" height="1"/></clipPath></defs>'
        b'<rect id="a" x="20" y="0" width="40" height="40" clip-path="url(#c)"/>'
        b'<rect id="b" width="5" height="5" mask="url(#nothing)"/></svg>'
    )
    result = import_svg_bytes(data)
    a, b = result.document.layers()[0].children
    assert rounded(clip_area(a).bbox()) == (20, 0, 20, 40)
    assert b.mask is None and any("missing target" in w for w in result.warnings)
