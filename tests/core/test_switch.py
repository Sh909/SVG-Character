import pytest

from chareditor.core.animation import Animation, SwitchKey
from chareditor.core.commands.animation_cmds import add_animation, delete_key, move_key
from chareditor.core.commands.history import History
from chareditor.core.commands.switch_cmds import (
    SwitchError,
    set_switch,
    show_in_switch,
    step_switch,
    switch_of,
)
from chareditor.core.document import Document, Group
from chareditor.core.elements import Rect
from chareditor.core.project import serializer
from chareditor.core.rig import REST, RigState, animation_display
from chareditor.core.svg.exporter import export_svg_bytes


@pytest.fixture
def doc():
    doc = Document.new(100, 100)
    mouth = Group(id="mouth", children=[
        Rect(id="closed", width=10, height=2),
        Rect(id="a", width=10, height=8),
        Rect(id="o", width=8, height=8),
    ])  # fmt: skip
    doc.layers()[0].append(mouth)
    return doc


def run(doc, cmd):
    history = History(doc)
    history.execute(cmd)
    return history


def shown(doc, display=REST):
    return [c.id for c in doc.get("mouth").children if display.visible(c)]


def test_switch_group_shows_one_child_and_undo(doc):
    assert shown(doc) == ["closed", "a", "o"]
    history = run(doc, set_switch(doc, ["mouth"], True))
    group = doc.get("mouth")
    assert group.switch and group.active == "o"  # the topmost child stays shown
    assert shown(doc) == ["o"]
    assert not doc.get("a").is_effectively_visible()
    run(doc, show_in_switch(doc, RigState(), ["a"]))  # edit mode: stored child
    assert shown(doc) == ["a"] and group.active == "a"
    with pytest.raises(SwitchError):
        set_switch(doc, ["a"], True)  # not a group
    with pytest.raises(SwitchError):
        show_in_switch(doc, RigState(), ["mouth"])  # not a child of a switch
    history.undo()
    assert not group.switch and shown(doc) == ["closed", "a", "o"]


def test_step_follows_layers_order_and_wraps(doc):
    run(doc, set_switch(doc, ["mouth"], True))
    rig = RigState()
    order = []
    for _ in range(3):
        cmd, choices = step_switch(doc, rig, ["mouth"], 1)
        run(doc, cmd)
        order.append(choices["mouth"])
    assert order == ["a", "closed", "o"]  # top to bottom as listed, then wraps
    cmd, choices = step_switch(doc, rig, ["closed"], -1)  # from a child too
    assert choices == {"mouth": "closed"}  # previous of the top child wraps to the bottom
    assert switch_of(doc, "closed").id == "mouth"
    with pytest.raises(SwitchError):
        step_switch(doc, rig, [], 1)


def test_switch_keys_in_pose_mode_and_display(doc):
    run(doc, set_switch(doc, ["mouth"], True))
    run(doc, add_animation(doc, Animation(id="talk", length=12)))
    rig = RigState()
    rig.set_pose_mode(True)
    rig.set_animation("talk")
    rig.set_frame(4, doc)
    run(doc, show_in_switch(doc, rig, ["a"]))
    talk = doc.animations[0]
    assert talk.switch_tracks == {"mouth": (SwitchKey(4, "a"),)}
    assert doc.get("mouth").active == "o"  # the art keeps its own child
    assert shown(doc, rig.display(doc)) == ["a"]
    assert shown(doc, animation_display(doc, talk, 10)) == ["a"]
    assert animation_display(doc, talk, 0).switches == {}  # the stored child until the key
    assert shown(doc, animation_display(doc, talk, 0)) == ["o"]
    # Keys move and delete like the other tracks.
    run(doc, move_key(doc, "talk", "switch", "mouth", 4, 6))
    assert doc.animations[0].switch_tracks["mouth"] == (SwitchKey(6, "a"),)
    assert 6 in doc.animations[0].key_frames()
    run(doc, delete_key(doc, "talk", "switch", "mouth", 6))
    assert doc.animations[0].switch_tracks == {}
    # A key naming a child that is gone falls back to the stored one.
    display = animation_display(doc, Animation().with_switch_key("mouth", SwitchKey(0, "gone")), 0)
    assert shown(doc, display) == ["o"]


def test_round_trip_and_svg_export(doc):
    run(doc, set_switch(doc, ["mouth"], True))
    talk = Animation(id="talk").with_switch_key("mouth", SwitchKey(2, "closed"))
    run(doc, add_animation(doc, talk))
    loaded = serializer.document_from_dict(serializer.document_to_dict(doc))
    group = loaded.get("mouth")
    assert group.switch and group.active == "o"
    assert loaded.animations[0].switch_tracks == talk.switch_tracks
    # Inactive children are written hidden; the shown one is not.
    assert hidden_ids(export_svg_bytes(doc)) == {"closed", "a"}
    assert hidden_ids(export_svg_bytes(doc, display=animation_display(doc, talk, 2))) == {
        "a",
        "o",
    }


def hidden_ids(svg: bytes) -> set[str]:
    from lxml import etree

    root = etree.fromstring(svg)
    return {e.get("id") for e in root.iter() if "display:none" in (e.get("style") or "")}
