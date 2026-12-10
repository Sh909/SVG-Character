import json
import random
import re

import pytest
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage

from chareditor.core.animation import Animation, BoneKey, VisibilityKey
from chareditor.core.commands.history import History
from chareditor.core.commands.skeleton_cmds import add_skeleton, bind_nodes
from chareditor.core.document import Document
from chareditor.core.elements import Rect
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.core.style import Color, Style
from chareditor.export.sprites import (
    ExportError,
    ExportOptions,
    alpha_bounds,
    content_rect,
    export_animations,
    pack_sheet,
    unity_meta,
)


@pytest.fixture
def doc():
    """A 10x10 red square bound to a bone that slides 40 px right in 5 frames."""
    doc = Document.new(100, 100)
    doc.layers()[0].append(
        Rect(id="sq", x=10, y=10, width=10, height=10, style=Style(fill=Color(255, 0, 0)))
    )
    history = History(doc)
    history.execute(add_skeleton(doc, Skeleton(id="sk", bones=(Bone(id="b"),))))
    history.execute(bind_nodes(doc, ["sq"], "b"))
    slide = (
        Animation(id="slide", name="Slide", fps=10, length=5, loop=False)
        .with_bone_key("b", BoneKey(0, BoneTransform(0, 0)))
        .with_bone_key("b", BoneKey(4, BoneTransform(40, 0)))
        .with_visibility_key("sq", VisibilityKey(0, True))
        .with_visibility_key("sq", VisibilityKey(2, False))
        .with_visibility_key("sq", VisibilityKey(3, True))
    )
    doc.animations = [slide, Animation(id="idle", name="Idle Loop", length=2)]
    return doc


def test_alpha_bounds_and_pack_sheet():
    image = QImage(20, 10, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    assert alpha_bounds(image) is None
    image.setPixelColor(3, 2, QColor(0, 0, 0))
    image.setPixelColor(15, 7, QColor(0, 0, 0, 10))
    assert alpha_bounds(image) == QRect(3, 2, 13, 6)
    sheet, cells = pack_sheet([image] * 5, columns=0, spacing=2)
    assert len(cells) == 5 and cells[3] == QRect(0, 12, 20, 10)  # 3 columns
    assert (sheet.width(), sheet.height()) == (64, 22)
    with pytest.raises(ExportError):
        pack_sheet([])


def test_content_rect_spans_every_frame(doc):
    # A generous estimate (the exact crop happens on the final frames).
    rect = content_rect(doc, [doc.animations[0]])
    assert 7 <= rect.x <= 10 and 60 <= rect.right <= 63
    assert 7 <= rect.y <= 10 and 20 <= rect.bottom <= 23


def test_png_frames_are_posed_and_follow_visibility(doc, tmp_path):
    files = export_animations(doc, [doc.animations[0]], tmp_path, "hero",
                              ExportOptions(format="png", fit_content=False))  # fmt: skip
    assert [f.name for f in files] == [f"hero_Slide_{i:04d}.png" for i in range(1, 6)]
    first, hidden, last = (QImage(str(files[i])) for i in (0, 2, 4))
    assert first.size().width() == 100
    assert first.pixelColor(15, 15).red() == 255 and first.pixelColor(55, 15).alpha() == 0
    assert last.pixelColor(55, 15).red() == 255
    assert alpha_bounds(hidden) is None  # hidden by its visibility key
    assert doc.get("sq").x == 10  # the art is untouched


def test_json_sheet_with_fit_and_scale(doc, tmp_path):
    options = ExportOptions(format="json", scale=2, padding=0, spacing=0)
    files = export_animations(doc, [doc.animations[0]], tmp_path, "hero", options)
    sheet_path, json_path = files
    data = json.loads(json_path.read_text())
    assert data["meta"]["image"] == sheet_path.name and data["meta"]["fps"] == 10
    frames = list(data["frames"].values())
    assert len(frames) == 5
    w = frames[0]["frame"]["w"]
    assert w == pytest.approx(100, abs=2)  # 50 document units at 2x, cropped exactly
    assert frames[0]["frame"]["h"] == pytest.approx(20, abs=2)
    sheet = QImage(str(sheet_path))
    assert sheet.width() == 3 * w


def test_godot_sprite_frames(doc, tmp_path):
    files = export_animations(doc, doc.animations, tmp_path, "hero", ExportOptions())
    names = [f.name for f in files]
    assert names == ["hero_Slide.png", "hero_Idle_Loop.png", "hero.tres"]
    tres = files[-1].read_text()
    assert tres.startswith('[gd_resource type="SpriteFrames" load_steps=10 format=3]')
    assert tres.count('[sub_resource type="AtlasTexture"') == 7
    assert 'path="hero_Slide.png"' in tres and 'path="hero_Idle_Loop.png"' in tres
    assert '"name": &"Slide"' in tres and '"speed": 10.0' in tres
    assert '"loop": false' in tres and '"loop": true' in tres
    assert re.search(r"region = Rect2\(\d+, \d+, \d+, \d+\)", tres)


def test_unity_meta_slices_from_the_bottom(doc, tmp_path):
    files = export_animations(doc, [doc.animations[0]], tmp_path, "hero",
                              ExportOptions(format="unity", spacing=0, columns=5))  # fmt: skip
    sheet_path, meta_path = files
    assert meta_path.name == "hero_Slide.png.meta"
    meta = meta_path.read_text()
    assert "spriteMode: 2" in meta and "textureType: 8" in meta
    assert meta.count("    - serializedVersion: 2") == 5
    assert "name: Slide_4" in meta
    sheet = QImage(str(sheet_path))
    image = QImage(10, 10, QImage.Format.Format_ARGB32_Premultiplied)
    two_rows, cells = pack_sheet([image, image], columns=1)
    text = unity_meta(doc.animations[0], two_rows, cells, random.Random(1))
    ys = [int(y) for y in re.findall(r"\n        y: (\d+)", text)]
    assert ys == [10, 0]  # the top cell is the highest in Unity's y-up space
    assert sheet.height() > 0


def test_export_errors(doc, tmp_path):
    with pytest.raises(ExportError):
        export_animations(doc, [], tmp_path, "x", ExportOptions())
    with pytest.raises(ExportError):
        export_animations(doc, doc.animations, tmp_path, "x", ExportOptions(format="bmp"))
    with pytest.raises(ExportError):
        export_animations(doc, doc.animations, tmp_path, "x", ExportOptions(scale=0))
