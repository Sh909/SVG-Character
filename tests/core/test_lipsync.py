import json

import pytest

from chareditor.core.animation import Animation, SwitchKey
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.commands.history import History
from chareditor.core.commands.switch_cmds import SwitchError, import_lipsync, set_switch
from chareditor.core.document import Document, Group
from chareditor.core.elements import Rect
from chareditor.core.lipsync import (
    Cue,
    LipSync,
    LipSyncError,
    default_mapping,
    parse_pgo,
    parse_rhubarb_json,
    parse_rhubarb_tsv,
    parse_rhubarb_xml,
    read_lipsync,
)
from chareditor.core.rig import RigState

PGO = """lipsync version 1
C:\\sounds\\hello.wav
24
48
1
\tVoice 1
\thello world
\t1
\t\thello world
\t\t6
\t\t30
\t\t2
\t\t\thello 6 16 3
\t\t\t\t6 E
\t\t\t\t10 L
\t\t\t\t13 O
\t\t\t\tworld 18 30 2
\t\t\t\t18 WQ
\t\t\t\t24 rest
"""


def test_papagayo():
    sync = parse_pgo(PGO)
    assert sync.sound == "C:\\sounds\\hello.wav"
    frames = [(round(c.seconds * 24), c.phoneme) for c in sync.cues]
    # Rest before the first phoneme and at the end of each word.
    assert frames == [
        (0, "rest"), (6, "E"), (10, "L"), (13, "O"), (16, "rest"),
        (18, "WQ"), (24, "rest"), (30, "rest"),
    ]  # fmt: skip
    assert sync.phonemes() == ["rest", "E", "L", "O", "WQ"]
    with pytest.raises(LipSyncError):
        parse_pgo("hello")
    with pytest.raises(LipSyncError):
        parse_pgo(PGO[:60])  # ends too early


def test_rhubarb_formats(tmp_path):
    tsv = "0.00\tX\n0.25\tB\n\n0.40\tE\n"
    assert parse_rhubarb_tsv(tsv).cues == (Cue(0.0, "X"), Cue(0.25, "B"), Cue(0.4, "E"))
    xml = """<?xml version="1.0"?><rhubarbResult><metadata><soundFile>a.wav</soundFile>
    </metadata><mouthCues><mouthCue start="0.00" end="0.25">X</mouthCue>
    <mouthCue start="0.25" end="0.40">B</mouthCue></mouthCues></rhubarbResult>"""
    parsed = parse_rhubarb_xml(xml)
    assert parsed.sound == "a.wav" and [c.phoneme for c in parsed.cues] == ["X", "B"]
    data = {"metadata": {"soundFile": "a.wav"},
            "mouthCues": [{"start": 0.0, "end": 0.2, "value": "X"},
                          {"start": 0.2, "end": 0.5, "value": "C"}]}  # fmt: skip
    assert [c.phoneme for c in parse_rhubarb_json(json.dumps(data)).cues] == ["X", "C"]
    path = tmp_path / "talk.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert read_lipsync(path).sound == "a.wav"
    bad_inputs = (
        lambda: parse_rhubarb_tsv("abc"),
        lambda: parse_rhubarb_xml("<a/>"),
        lambda: parse_rhubarb_json("{}"),
        lambda: read_lipsync(tmp_path / "x.mp3"),
    )
    for bad in bad_inputs:
        with pytest.raises(LipSyncError):
            bad()


def test_default_mapping_by_name_and_rest_aliases():
    children = {"m1": "Closed", "m2": "AI", "m3": "e"}
    assert default_mapping(["rest", "X", "AI", "E", "MBP"], children) == {
        "rest": "m1", "X": "m1", "AI": "m2", "E": "m3", "MBP": None,
    }  # fmt: skip


@pytest.fixture
def doc():
    doc = Document.new(100, 100)
    doc.layers()[0].append(Group(id="mouth", children=[
        Rect(id="closed", name="rest"), Rect(id="e", name="E"), Rect(id="o", name="O"),
    ]))  # fmt: skip
    history = History(doc)
    history.execute(set_switch(doc, ["mouth"], True))
    talk = Animation(id="talk", fps=12, length=10).with_switch_key("mouth", SwitchKey(1, "o"))
    talk = talk.with_switch_key("mouth", SwitchKey(9, "o"))
    history.execute(add_animation(doc, talk))
    return doc


def test_import_keys_from_the_current_frame(doc):
    rig = RigState()
    sync = LipSync((Cue(0.0, "rest"), Cue(0.25, "E"), Cue(0.5, "MBP"), Cue(0.75, "E"),
                    Cue(1.0, "O")))  # fmt: skip
    with pytest.raises(SwitchError):
        import_lipsync(doc, rig, "mouth", sync, {}, 0)  # no animation
    rig.set_animation("talk")
    mapping = default_mapping(sync.phonemes(), {"closed": "rest", "e": "E", "o": "O"})
    cmd, count = import_lipsync(doc, rig, "mouth", sync, mapping, 2)
    History(doc).execute(cmd)
    talk = doc.animations[0]
    # 12 fps from frame 2; MBP has no child (E holds, so the next E is not
    # keyed again); the key at 9 is inside the range and replaced, the one
    # at 1 is kept; the animation grows to fit.
    assert talk.switch_tracks["mouth"] == (
        SwitchKey(1, "o"), SwitchKey(2, "closed"), SwitchKey(5, "e"), SwitchKey(14, "o"),
    )  # fmt: skip
    assert count == 3 and talk.length == 15
    with pytest.raises(SwitchError):
        import_lipsync(doc, rig, "mouth", sync, {}, 0)  # nothing mapped
    with pytest.raises(SwitchError):
        import_lipsync(doc, rig, "e", sync, mapping, 0)  # not a switch group
