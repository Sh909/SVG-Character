import json

import pytest

from chareditor.core.document import Document, Group, Layer
from chareditor.core.elements import Ellipse, Polygon, Rect, Star
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.project import serializer
from chareditor.core.style import Color, Style


def sample_document() -> Document:
    doc = Document(width=640, height=480, background=Color(10, 20, 30, 128), grid_spacing=8)
    layer = Layer(name="Body", locked=True)
    group = Group(name="Arm", transform=Transform.rotate(15, 3, 4), visible=False)
    group.append(
        Rect(
            id="upper",
            x=1,
            y=2,
            width=3,
            height=4,
            rx=0.5,
            style=Style(fill=None, stroke=Color(255, 0, 0, 200), stroke_width=2.5),
        )
    )
    group.append(Ellipse(cx=5, cy=6, rx=7, ry=8, style=Style(stroke=None, opacity=0.5)))
    layer.append(group)
    layer.append(Polygon(points=[Point(0, 0), Point(10, 0), Point(5, 8)]))
    layer.append(Star(cx=1, cy=1, radius=9, corners=7, inner_ratio=0.3, is_star=False))
    doc.append(layer)
    return doc


def test_round_trip_dict_is_identical():
    doc = sample_document()
    data = serializer.document_to_dict(doc)
    again = serializer.document_to_dict(serializer.document_from_dict(data))
    assert again == data


def test_round_trip_through_file_preserves_types_and_values(tmp_path):
    path = tmp_path / "test.chrproj"
    serializer.save(sample_document(), path)
    doc = serializer.load(path)
    assert (doc.width, doc.height, doc.grid_spacing) == (640, 480, 8)
    assert doc.background == Color(10, 20, 30, 128)
    layer = doc.layers()[0]
    assert layer.locked and layer.name == "Body"
    group = layer.children[0]
    assert isinstance(group, Group) and not group.visible
    assert group.transform.almost_equal(Transform.rotate(15, 3, 4))
    rect = doc.get("upper")
    assert isinstance(rect, Rect) and rect.parent is group
    assert rect.style.fill is None and rect.style.stroke == Color(255, 0, 0, 200)
    poly = layer.children[1]
    assert isinstance(poly, Polygon) and poly.points[2] == Point(5, 8)
    star = layer.children[2]
    assert isinstance(star, Star) and star.corners == 7 and not star.is_star


def test_file_is_versioned_json(tmp_path):
    path = tmp_path / "x.chrproj"
    serializer.save(Document.new(), path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["format"] == serializer.FORMAT_NAME
    assert data["format_version"] == serializer.FORMAT_VERSION


def test_missing_fields_take_defaults_and_unknown_are_ignored():
    data = serializer.document_to_dict(Document.new())
    data["document"]["children"][0]["children"].append(
        {"type": "rect", "id": "r", "width": 3, "future_field": 1}
    )
    doc = serializer.document_from_dict(data)
    rect = doc.get("r")
    assert isinstance(rect, Rect) and rect.width == 3 and rect.height == 0


@pytest.mark.parametrize(
    "data",
    [
        {"format": "other"},
        {"format": serializer.FORMAT_NAME, "format_version": 999, "document": {}},
        {
            "format": serializer.FORMAT_NAME,
            "format_version": 1,
            "document": {"type": "alien"},
        },
    ],
)
def test_invalid_files_raise(data):
    with pytest.raises(serializer.ProjectFormatError):
        serializer.document_from_dict(data)


def test_clone_with_new_ids_changes_every_id():
    doc = sample_document()
    clone = serializer.clone_with_new_ids(doc.layers()[0])
    old_ids = {n.id for n in doc.layers()[0].walk()}
    assert old_ids.isdisjoint({n.id for n in clone.walk()})


def test_load_sample_fixture():
    from pathlib import Path

    path = Path(__file__).parents[1] / "fixtures" / "projects" / "sample.chrproj"
    doc = serializer.load(path)
    face = doc.get("ellipse-face")
    assert isinstance(face, Ellipse) and face.parent is doc.get("group-head")
    assert face.world_transform().map((face.cx, face.cy)) == Point(128, 64)
    assert isinstance(doc.get("star-badge"), Star)
