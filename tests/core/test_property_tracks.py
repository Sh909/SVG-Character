import pytest

from chareditor.core.animation import Animation, Interpolation, PropertyKey
from chareditor.core.commands.animation_cmds import (
    add_animation,
    key_properties,
    set_key_interpolation,
    set_key_tcb,
)
from chareditor.core.document import Document, Group
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import BBox
from chareditor.core.project import serializer
from chareditor.core.rig import animation_display
from chareditor.core.selection_style import set_selection_style, shown_style
from chareditor.core.session import Session
from chareditor.core.style import Color, LinearGradient, Style
from chareditor.core.svg.exporter import export_svg_bytes

RED, BLUE = Color(255, 0, 0), Color(0, 0, 255)


def fade() -> Animation:
    return (
        Animation(id="fade", length=20)
        .with_key("opacity", "arm", PropertyKey(0, 1.0, Interpolation.LINEAR))
        .with_key("opacity", "arm", PropertyKey(10, 0.0))
        .with_key("fill", "arm", PropertyKey(0, RED, Interpolation.LINEAR))
        .with_key("fill", "arm", PropertyKey(10, BLUE))
    )


def test_property_values_interpolate_and_hold():
    a = fade()
    assert a.property_at("opacity", 5) == {"arm": pytest.approx(0.5)}
    assert a.property_at("fill", 5) == {"arm": Color(128, 0, 128)}  # channel by channel
    assert a.property_at("fill", -1) == {"arm": RED} and a.property_at("opacity", 15) == {"arm": 0}
    # Smooth keys go through the same curves as bones and stay in range.
    smooth = (
        Animation()
        .with_key("opacity", "x", PropertyKey(0, 0.0, Interpolation.TCB))
        .with_key("opacity", "x", PropertyKey(5, 1.0, Interpolation.TCB))
        .with_key("opacity", "x", PropertyKey(10, 0.0))
    )
    assert all(0 <= smooth.property_at("opacity", f)["x"] <= 1 for f in range(11))
    assert 10 in a.key_frames()


@pytest.fixture
def doc():
    doc = Document.new(100, 100)
    group = Group(id="body", children=[
        Rect(id="arm", width=10, height=10, style=Style(fill=Color(0, 255, 0), opacity=0.8)),
        Rect(id="leg", x=20, width=10, height=10, style=Style(fill=Color(0, 255, 0))),
    ])  # fmt: skip
    doc.layers()[0].append(group)
    return doc


def test_display_style_and_group_multiplier(doc):
    arm, leg = doc.get("arm"), doc.get("leg")
    a = fade().with_key("opacity", "body", PropertyKey(0, 0.5))
    display = animation_display(doc, a, 5)
    assert display.style(arm).opacity == pytest.approx(0.5 * 0.5)  # own 0.5 x group 0.5
    assert display.style(arm, inherited=False).opacity == pytest.approx(0.5)
    assert display.style(leg).opacity == pytest.approx(0.5)  # stored 1 x group 0.5
    assert display.style(arm).fill == Color(128, 0, 128)
    assert arm.style.opacity == 0.8 and arm.style.fill == Color(0, 255, 0)  # art unchanged
    # SVG export writes what is shown.
    svg = export_svg_bytes(doc, display=display).decode()
    assert "#800080" in svg


def test_rendering_uses_the_animated_colour(doc):
    from chareditor.render.offscreen import render_region

    a = Animation().with_key("fill", "leg", PropertyKey(0, RED))
    image = render_region(doc, BBox(20, 0, 10, 10), 1.0, animation_display(doc, a, 0))
    pixel = image.pixelColor(5, 5)
    assert (pixel.red(), pixel.green(), pixel.blue()) == (255, 0, 0)


def test_style_edits_become_keys_when_animating(doc):
    session = Session(doc)
    session.selection.set(["arm"])
    # Edit mode: the art changes.
    set_selection_style(session, fill=RED)
    assert doc.get("arm").style.fill == RED
    session.execute(add_animation(doc, Animation(id="walk")))
    rig = session.rig
    rig.set_pose_mode(True)
    rig.set_animation("walk")
    rig.set_frame(3, doc)
    set_selection_style(session, fill=BLUE, opacity=0.25, stroke_width=4.0)
    walk = doc.animations[0]
    assert walk.fill_tracks["arm"] == (PropertyKey(3, BLUE, Interpolation.CLAMPED),)
    assert walk.opacity_tracks["arm"][0].value == 0.25
    arm = doc.get("arm")
    assert arm.style.fill == RED and arm.style.opacity == 0.8  # keyed, not changed
    assert arm.style.stroke_width == 4.0  # not animatable: edits the art
    assert shown_style(session).fill == BLUE and shown_style(session).opacity == 0.25
    # A selected group keys its own opacity (a multiplier for its elements).
    session.selection.set(["body"])
    set_selection_style(session, opacity=0.5)
    assert doc.animations[0].opacity_tracks["body"][0].value == 0.5
    # Gradients cannot be keyed: they edit the art.
    gradient = LinearGradient()
    set_selection_style(session, fill=gradient)
    assert doc.get("leg").style.fill == gradient and "leg" not in doc.animations[0].fill_tracks
    session.history.undo()
    session.history.undo()
    assert "body" not in doc.animations[0].opacity_tracks


def test_key_commands_and_round_trip(doc):
    session = Session(doc)
    session.execute(add_animation(doc, Animation(id="walk")))
    session.execute(
        key_properties(doc, "walk", {"fill": {"arm": RED}, "opacity": {"body": 0.3}}, 2)
    )
    session.execute(set_key_interpolation(doc, "walk", "arm", 2, Interpolation.STEP, "fill"))
    session.execute(set_key_tcb(doc, "walk", "body", 2, 0.5, 0, 0, "opacity"))
    session.execute(key_properties(doc, "walk", {"fill": {"arm": BLUE}}, 2))  # keeps step
    walk = doc.animations[0]
    assert walk.fill_tracks["arm"] == (PropertyKey(2, BLUE, Interpolation.STEP),)
    assert walk.opacity_tracks["body"][0].interpolation == Interpolation.TCB
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    assert loaded.animations[0] == walk
