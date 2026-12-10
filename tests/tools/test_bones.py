import pytest
from lxml import etree

from chareditor.core.commands.skeleton_cmds import add_skeleton, bind_nodes, set_pose_bone
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.core.style import Color, Style
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.render.offscreen import render_to_image
from chareditor.tools.bones import bone_at, bone_overlays, placed_bones


@pytest.fixture
def rigged(session):
    doc = session.document
    doc.layers()[0].append(
        Rect(id="arm", x=100, y=95, width=50, height=10, style=Style(fill=Color(255, 0, 0)))
    )
    skeleton = Skeleton(id="sk", bones=(
        Bone(id="upper", length=50, bind=BoneTransform(100, 100)),
        Bone(id="lower", parent="upper", length=30, bind=BoneTransform(50, 0)),
    ))  # fmt: skip
    session.execute(add_skeleton(doc, skeleton))
    session.execute(bind_nodes(doc, ["arm"], "upper"))
    session.execute(set_pose_bone(doc, "upper", BoneTransform(100, 100, 90)))
    return session


def test_bones_show_rest_in_edit_mode_and_pose_in_pose_mode(rigged):
    tips = {p.bone.id: p.tip for p in placed_bones(rigged)}
    assert tips["lower"] == pytest.approx(Point(180, 100))
    rigged.rig.set_pose_mode(True)
    tips = {p.bone.id: p.tip for p in placed_bones(rigged)}
    assert tips["lower"] == pytest.approx(Point(100, 180))


def test_bone_hit_test_prefers_joints_and_respects_visibility(rigged):
    hit = bone_at(rigged, Point(150, 101), 1.0)
    assert hit.placed.bone.id in ("upper", "lower") and hit.part in ("tip", "origin")
    assert bone_at(rigged, Point(125, 102), 1.0).part == "body"
    assert bone_at(rigged, Point(125, 120), 1.0) is None
    rigged.rig.select_bone("lower")
    overlays = bone_overlays(rigged, hot_bone="upper")
    assert [(o.selected, o.hot) for o in overlays] == [(False, True), (True, False)]
    rigged.rig.set_show_bones(False)
    assert bone_overlays(rigged) == [] and bone_at(rigged, Point(125, 100), 1.0) is None


def test_render_and_svg_export_posed(rigged):
    doc = rigged.document
    rest = render_to_image(doc)
    assert rest.pixelColor(140, 100).red() == 255 and rest.pixelColor(100, 140).alpha() == 0
    assert rigged.rig.display(doc).is_rest()  # edit mode
    rigged.rig.set_pose_mode(True)
    display = rigged.rig.display(doc)
    posed = render_to_image(doc, display=display)
    assert posed.pixelColor(100, 140).red() == 255 and posed.pixelColor(140, 100).alpha() == 0
    root = etree.fromstring(export_svg_bytes(doc, display=display))
    rect = root.find(".//{http://www.w3.org/2000/svg}rect")
    assert rect.get("transform", "").startswith("matrix(")
    assert doc.get("arm").transform.is_identity()  # the art is untouched
