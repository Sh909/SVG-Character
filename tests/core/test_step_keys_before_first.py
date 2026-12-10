"""Visibility and switch keys act from their frame on: before the first one the art
shows as it is stored. Bone and property tracks still hold their nearest key."""

from chareditor.core.animation import (
    Animation,
    BoneKey,
    Interpolation,
    Keyframe,
    KeyframeLocks,
    PropertyKey,
    SwitchKey,
    VisibilityKey,
)
from chareditor.core.commands.animation_cmds import (
    add_animation,
    duplicate_keyframe,
    set_visibility_key,
)
from chareditor.core.commands.history import History
from chareditor.core.document import Document, Group
from chareditor.core.elements import Rect
from chareditor.core.rig import animation_display
from chareditor.core.skeleton import BoneTransform


def scene(animation: Animation | None = None) -> tuple[Document, History, Animation]:
    doc = Document.new()
    layer = doc.layers()[0]
    layer.append(Rect(id="star", width=5, height=5))
    layer.append(Rect(id="ghost", width=5, height=5, visible=False))
    group = Group(id="mouth", switch=True, active="open")
    group.append(Rect(id="open", width=5, height=5))
    group.append(Rect(id="closed", width=5, height=5))
    layer.append(group)
    history = History(doc)
    a = animation or Animation(id="a", length=30)
    history.execute(add_animation(doc, a))
    return doc, history, a


def current(doc: Document) -> Animation:
    return doc.animations[0]


def test_an_object_shows_until_a_hide_key():
    doc, _h, _a = scene(
        Animation(id="a", length=30).with_visibility_key("star", VisibilityKey(5, False))
    )
    star = doc.get("star")
    a = current(doc)
    for frame in (0, 4, 4.9):
        assert animation_display(doc, a, frame).visible(star)
    for frame in (5, 6, 29):
        assert not animation_display(doc, a, frame).visible(star)


def test_a_hidden_object_stays_hidden_until_a_show_key():
    doc, _h, _a = scene(
        Animation(id="a", length=30).with_visibility_key("ghost", VisibilityKey(5, True))
    )
    ghost = doc.get("ghost")
    a = current(doc)
    assert not animation_display(doc, a, 0).visible(ghost)
    assert animation_display(doc, a, 5).visible(ghost)


def test_a_key_at_frame_zero_rules_from_the_start():
    doc, _h, _a = scene(
        Animation(id="a", length=30).with_visibility_key("star", VisibilityKey(0, False))
    )
    assert not animation_display(doc, current(doc), 0).visible(doc.get("star"))


def test_the_stored_child_shows_until_a_switch_key():
    doc, _h, _a = scene(
        Animation(id="a", length=30).with_switch_key("mouth", SwitchKey(5, "closed"))
    )
    a = current(doc)
    assert animation_display(doc, a, 0).visible(doc.get("open"))
    assert not animation_display(doc, a, 0).visible(doc.get("closed"))
    assert animation_display(doc, a, 5).visible(doc.get("closed"))
    assert not animation_display(doc, a, 5).visible(doc.get("open"))


def test_curves_still_hold_their_first_key():
    a = (
        Animation(id="a", length=30)
        .with_bone_key("arm", BoneKey(5, BoneTransform(rotation=30), Interpolation.LINEAR))
        .with_key("opacity", "star", PropertyKey(5, 0.5, Interpolation.LINEAR))
    )
    assert a.bone_offset_at("arm", 0).rotation == 30
    assert a.property_at("opacity", 0) == {"star": 0.5}


def test_duplicating_a_keyframe_before_the_first_key_copies_what_it_shows():
    """Closing a loop: frame 0 shows the star, hidden from 5, so the copy must show it."""
    a = Animation(id="a", length=30).with_keyframe(Keyframe(0, "start"))
    a = a.with_visibility_key("star", VisibilityKey(5, False))
    a = a.with_switch_key("mouth", SwitchKey(5, "closed"))
    doc, history, _a = scene(a)
    history.execute(duplicate_keyframe(doc, "a", 0, 20))
    copy = current(doc)
    assert animation_display(doc, copy, 10).visible(doc.get("star")) is False
    assert animation_display(doc, copy, 20).visible(doc.get("star")) is True
    assert animation_display(doc, copy, 20).visible(doc.get("open")) is True
    assert animation_display(doc, copy, 10).visible(doc.get("closed")) is True


def test_locks_keep_what_the_keyframes_show_before_the_first_key():
    a = Animation(id="a", length=30).with_keyframe(Keyframe(0)).with_keyframe(Keyframe(20))
    a = a.with_visibility_key("star", VisibilityKey(25, False))
    doc, history, _a = scene(a)
    star = doc.get("star")
    locks = KeyframeLocks(past=True, future=True)
    history.execute(set_visibility_key(doc, "a", ["star"], 10, False, locks))
    locked = current(doc)
    assert animation_display(doc, locked, 0).visible(star) is True
    assert animation_display(doc, locked, 10).visible(star) is False
    assert animation_display(doc, locked, 20).visible(star) is True
    assert animation_display(doc, locked, 25).visible(star) is False
