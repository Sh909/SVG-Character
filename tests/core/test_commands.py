import pytest

from chareditor.core.clipboard import copy_nodes, duplicate_nodes, parse_nodes, paste_nodes
from chareditor.core.commands.document_cmds import (
    InsertNode,
    SetProperties,
    delete_nodes,
    lower_nodes,
    nodes_to_back,
    nodes_to_front,
    raise_nodes,
    transform_nodes,
)
from chareditor.core.commands.history import History
from chareditor.core.document import Document, Group
from chareditor.core.elements import Ellipse, Rect, Star
from chareditor.core.geometry.transform import Transform


def make_doc(n: int = 3) -> tuple[Document, list[Rect]]:
    doc = Document.new()
    layer = doc.layers()[0]
    rects = [Rect(id=f"r{i}", x=i * 10, y=0, width=5, height=5) for i in range(n)]
    for r in rects:
        layer.append(r)
    return doc, rects


def child_ids(doc: Document) -> list[str]:
    return [c.id for c in doc.layers()[0].children]


def test_insert_undo_redo():
    doc = Document.new()
    history = History(doc)
    layer = doc.layers()[0]
    rect = Rect(width=10, height=10)
    history.execute(InsertNode(layer.id, 0, rect))
    assert doc.find(rect.id) is rect
    history.undo()
    assert doc.find(rect.id) is None
    history.redo()
    assert doc.find(rect.id) is rect


def test_transaction_folds_commands_into_one_undo_step():
    doc, rects = make_doc()
    history = History(doc)
    with history.transaction("Edit"):
        history.execute(SetProperties("r0", {"x": 100.0}))
        with history.transaction("Inner"):
            history.execute(SetProperties("r1", {"x": 200.0}))
            history.execute(SetProperties("r2", {"x": 300.0}))
    assert history.undo_label() == "Edit"
    history.undo()
    assert [r.x for r in rects] == [0, 10, 20]
    assert not history.can_undo()
    history.redo()
    assert [r.x for r in rects] == [100, 200, 300]


def test_transaction_undoes_everything_when_it_fails():
    doc, rects = make_doc()
    history = History(doc)
    history.execute(SetProperties("r0", {"x": 1.0}, "Before"))
    with pytest.raises(RuntimeError), history.transaction("Edit"):
        history.execute(SetProperties("r0", {"x": 2.0}))
        history.execute(SetProperties("r1", {"x": 3.0}))
        raise RuntimeError
    assert [r.x for r in rects] == [1, 10, 20]
    assert history.undo_label() == "Before"


def test_transaction_tracks_the_clean_state():
    doc, _ = make_doc()
    history = History(doc)
    history.execute(SetProperties("r0", {"x": 1.0}))
    history.mark_clean()
    with pytest.raises(RuntimeError), history.transaction("Edit"):
        history.execute(SetProperties("r0", {"x": 2.0}))
        raise RuntimeError
    assert history.is_clean()
    with history.transaction("Edit"):
        history.execute(SetProperties("r0", {"x": 2.0}))
        history.execute(SetProperties("r0", {"x": 3.0}))
    assert not history.is_clean()
    history.undo()
    assert history.is_clean()


def test_set_properties_undo_restores_old_values():
    doc, (r0, *_) = make_doc()
    history = History(doc)
    history.execute(SetProperties("r0", {"width": 50, "rx": 3}))
    assert (r0.width, r0.rx) == (50, 3)
    history.undo()
    assert (r0.width, r0.rx) == (5, 0)


def test_set_unknown_property_raises():
    doc, _ = make_doc()
    with pytest.raises(AttributeError):
        History(doc).execute(SetProperties("r0", {"nope": 1}))


def test_merge_key_folds_into_one_step_until_end_merge():
    doc, (r0, *_) = make_doc()
    history = History(doc)
    for w in (6, 7, 8):
        history.execute(SetProperties("r0", {"width": w}, merge_key="drag"))
    history.end_merge()
    history.execute(SetProperties("r0", {"width": 100}, merge_key="drag"))
    history.undo()
    assert r0.width == 8
    history.undo()
    assert r0.width == 5
    assert not history.can_undo()


def test_insert_then_property_merge_is_single_undo():
    doc = Document.new()
    history = History(doc)
    layer = doc.layers()[0]
    rect = Rect()
    history.execute(InsertNode(layer.id, 0, rect, merge_key="draw"))
    history.execute(SetProperties(rect.id, {"width": 10}, merge_key="draw"))
    history.execute(SetProperties(rect.id, {"width": 20}, merge_key="draw"))
    history.end_merge()
    history.undo()
    assert doc.find(rect.id) is None
    assert not history.can_undo()
    history.redo()
    assert doc.get(rect.id) is rect and rect.width == 20


def test_clean_state_tracking():
    doc, _ = make_doc()
    history = History(doc)
    assert history.is_clean()
    history.execute(SetProperties("r0", {"width": 1}))
    assert not history.is_clean()
    history.mark_clean()
    assert history.is_clean()
    history.undo()
    assert not history.is_clean()
    history.redo()
    assert history.is_clean()
    history.undo()
    history.execute(SetProperties("r0", {"width": 2}))
    assert not history.is_clean()


def test_delete_multiple_and_undo_restores_order():
    doc, _ = make_doc(4)
    history = History(doc)
    history.execute(delete_nodes(doc, ["r1", "r3"]))
    assert child_ids(doc) == ["r0", "r2"]
    history.undo()
    assert child_ids(doc) == ["r0", "r1", "r2", "r3"]


@pytest.mark.parametrize(
    ("fn", "ids", "expected"),
    [
        (raise_nodes, ["r1"], ["r0", "r2", "r1", "r3"]),
        (raise_nodes, ["r3"], ["r0", "r1", "r2", "r3"]),
        (lower_nodes, ["r2"], ["r0", "r2", "r1", "r3"]),
        (lower_nodes, ["r0", "r1"], ["r0", "r1", "r2", "r3"]),
        (nodes_to_front, ["r0", "r2"], ["r1", "r3", "r0", "r2"]),
        (nodes_to_back, ["r3", "r1"], ["r1", "r3", "r0", "r2"]),
    ],
)
def test_z_order(fn, ids, expected):
    doc, _ = make_doc(4)
    history = History(doc)
    history.execute(fn(doc, ids))
    assert child_ids(doc) == expected
    history.undo()
    assert child_ids(doc) == ["r0", "r1", "r2", "r3"]


def test_transform_folds_scale_into_rect_geometry():
    doc, (r0, *_) = make_doc()
    history = History(doc)
    history.execute(transform_nodes(doc, ["r0"], Transform.scale(2, 3, 0, 0)))
    assert (r0.x, r0.y, r0.width, r0.height) == (0, 0, 10, 15)
    assert r0.transform.is_identity()
    history.undo()
    assert (r0.width, r0.height) == (5, 5)


def test_transform_rotation_stays_in_transform():
    doc, (r0, *_) = make_doc()
    History(doc).execute(transform_nodes(doc, ["r0"], Transform.rotate(30)))
    assert r0.width == 5
    assert r0.transform.decompose().rotation == pytest.approx(30)


def test_transform_respects_parent_transform():
    doc = Document.new()
    group = Group(transform=Transform.scale(2))
    ellipse = Ellipse(cx=10, cy=10, rx=5, ry=5)
    group.append(ellipse)
    doc.layers()[0].append(group)
    History(doc).execute(transform_nodes(doc, [ellipse.id], Transform.translate(20, 0)))
    # 20 document units are 10 units inside the scaled group.
    assert ellipse.cx == pytest.approx(20)
    assert ellipse.world_transform().map((ellipse.cx, ellipse.cy)).x == pytest.approx(40)


def test_star_similarity_is_folded():
    doc = Document.new()
    star = Star(cx=0, cy=0, radius=10)
    doc.layers()[0].append(star)
    t = Transform.translate(5, 5) @ Transform.rotate(10) @ Transform.scale(2)
    History(doc).execute(transform_nodes(doc, [star.id], t))
    assert star.transform.is_identity()
    assert star.radius == pytest.approx(20)
    assert star.angle == pytest.approx(-80)


def test_copy_paste_creates_new_ids_with_offset():
    doc, _ = make_doc()
    history = History(doc)
    nodes = parse_nodes(copy_nodes(doc, ["r1"]))
    assert len(nodes) == 1 and nodes[0].id != "r1"
    history.execute(paste_nodes(doc.layers()[0], nodes, (10, 10)))
    pasted = doc.layers()[0].children[-1]
    assert isinstance(pasted, Rect)
    assert (pasted.x, pasted.y) == (20, 10)
    history.undo()
    assert doc.find(pasted.id) is None


def test_parse_foreign_text_returns_nothing():
    assert parse_nodes("hello") == []
    assert parse_nodes('{"a": 1}') == []


def test_duplicate_places_copy_above_original():
    doc, _ = make_doc(3)
    history = History(doc)
    cmd, new_ids = duplicate_nodes(doc, ["r0", "r2"])
    history.execute(cmd)
    assert child_ids(doc) == ["r0", new_ids[0], "r1", "r2", new_ids[1]]
    history.undo()
    assert child_ids(doc) == ["r0", "r1", "r2"]


def test_document_change_notifications_are_batched():
    doc, _ = make_doc(3)
    received = []
    doc.changed.connect(received.append)
    History(doc).execute(transform_nodes(doc, ["r0", "r1"], Transform.translate(1, 0)))
    assert len(received) == 1
    assert received[0].node_ids == {"r0", "r1"}
