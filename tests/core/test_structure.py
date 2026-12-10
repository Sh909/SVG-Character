import pytest

from chareditor.core.commands.history import History
from chareditor.core.commands.structure_cmds import (
    StructureError,
    add_layer,
    delete_layer,
    duplicate_layer,
    group_nodes,
    reparent_nodes,
    ungroup_nodes,
)
from chareditor.core.document import Document, Group, Layer
from chareditor.core.elements import Ellipse, Rect
from chareditor.core.geometry.transform import Transform
from chareditor.render import geometry


def make_doc():
    doc = Document.new()
    layer = doc.layers()[0]
    for name in "AXBY":
        layer.append(Rect(id=name, x=ord(name), y=0, width=5, height=5))
    return doc, layer, History(doc)


def ids(container):
    return [c.id for c in container.children]


@pytest.mark.parametrize(
    ("moved", "index", "expected"),
    [
        (["A", "B"], 4, ["X", "Y", "A", "B"]),
        (["A", "B"], 0, ["A", "B", "X", "Y"]),
        (["Y", "A"], 2, ["X", "A", "Y", "B"]),  # paint order is kept: A before Y
        (["B"], 1, ["A", "B", "X", "Y"]),
        (["X"], 3, ["A", "B", "X", "Y"]),
    ],
)
def test_reparent_within_same_parent(moved, index, expected):
    doc, layer, history = make_doc()
    history.execute(reparent_nodes(doc, moved, layer.id, index))
    assert ids(layer) == expected
    history.undo()
    assert ids(layer) == ["A", "X", "B", "Y"]


def test_reparent_into_transformed_group_keeps_world_position():
    doc, layer, history = make_doc()
    group = Group(id="g", transform=Transform.translate(100, 50) @ Transform.scale(2))
    layer.append(group)
    before = geometry.node_bbox(doc.get("A"))
    history.execute(reparent_nodes(doc, ["A"], "g", 0))
    assert ids(group) == ["A"]
    assert geometry.node_bbox(doc.get("A")) == before


def test_reparent_rules():
    doc, layer, _history = make_doc()
    other = Layer(id="L2")
    doc.append(other)
    with pytest.raises(StructureError):
        reparent_nodes(doc, ["L2"], layer.id, 0)  # layer into layer
    with pytest.raises(StructureError):
        reparent_nodes(doc, ["A"], doc.id, 0)  # object at top level
    group = Group(id="g")
    layer.append(group)
    with pytest.raises(StructureError):
        reparent_nodes(doc, ["g"], "g", 0)


def test_group_and_ungroup_round_trip():
    doc, layer, history = make_doc()
    cmd, group_id = group_nodes(doc, ["B", "A"])
    history.execute(cmd)
    group = doc.get(group_id)
    assert isinstance(group, Group)
    assert ids(group) == ["A", "B"]
    assert ids(layer) == ["X", group_id, "Y"]  # where the topmost (B) was
    history.undo()
    assert ids(layer) == ["A", "X", "B", "Y"]
    history.redo()
    cmd, released = ungroup_nodes(doc, [group_id])
    history.execute(cmd)
    assert released == ["A", "B"]
    assert ids(layer) == ["X", "A", "B", "Y"]
    assert doc.find(group_id) is None


def test_group_across_layers_keeps_positions():
    doc, _layer, history = make_doc()
    top = Layer(id="L2", transform=Transform.translate(0, 30))
    doc.append(top)
    top.append(Ellipse(id="E", cx=0, cy=0, rx=3, ry=3))
    before = geometry.node_bbox(doc.get("E"))
    cmd, group_id = group_nodes(doc, ["A", "E"])
    history.execute(cmd)
    assert doc.get(group_id).parent is top
    assert geometry.node_bbox(doc.get("E")) == before
    assert geometry.node_bbox(doc.get("A")).y == pytest.approx(0)


def test_ungroup_pushes_group_transform_into_children():
    doc, layer, history = make_doc()
    group = Group(id="g", transform=Transform.translate(10, 20))
    layer.append(group)
    group.append(Rect(id="r", x=0, y=0, width=4, height=4))
    inner = Group(id="inner")
    group.append(inner)
    history.execute(ungroup_nodes(doc, ["g"])[0])
    rect = doc.get("r")
    assert (rect.x, rect.y) == (10, 20)  # folded into the geometry
    assert rect.transform.is_identity()
    assert doc.get("inner").transform == Transform.translate(10, 20)


def test_group_errors():
    doc, layer, _history = make_doc()
    with pytest.raises(StructureError):
        group_nodes(doc, [layer.id])
    with pytest.raises(StructureError):
        ungroup_nodes(doc, ["A"])


def test_add_and_delete_layers():
    doc = Document.new()
    history = History(doc)
    first = doc.layers()[0]
    cmd, new_id = add_layer(doc, above_id=first.id)
    history.execute(cmd)
    assert [layer.id for layer in doc.layers()] == [first.id, new_id]
    assert doc.get(new_id).name == "Layer 2"
    history.execute(delete_layer(doc, new_id))
    with pytest.raises(StructureError):
        delete_layer(doc, first.id)


def test_duplicate_layer_copies_children_with_new_ids():
    doc, layer, history = make_doc()
    layer.name = "Body"
    top = Layer(name="Top")
    doc.append(top)
    cmd, new_id = duplicate_layer(doc, layer.id)
    history.execute(cmd)
    copy = doc.get(new_id)
    assert isinstance(copy, Layer) and copy.name == "Body copy"
    assert doc.layers() == [layer, copy, top]
    assert len(copy.children) == 4
    assert {c.id for c in copy.children}.isdisjoint({c.id for c in layer.children})
    history.undo()
    assert doc.layers() == [layer, top]
    with pytest.raises(StructureError):
        duplicate_layer(doc, "A")
