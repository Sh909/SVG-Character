import pytest

from chareditor.core.elements import Rect, Text
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.style import Color, Style
from chareditor.core.text import TextAnchor
from chareditor.tools.base import (
    NO_MODIFIERS,
    KeyEvent,
    Modifiers,
    OverlayBox,
    OverlayLine,
    PointerEvent,
    ToolContext,
)
from chareditor.tools.text_tool import TextTool

CTRL = Modifiers(ctrl=True)


@pytest.fixture(autouse=True)
def _fonts(fonts):
    pass


@pytest.fixture
def tool(session):
    tool = TextTool(ToolContext(session))
    tool.activate()
    return tool


def click(tool, x, y):
    tool.press(PointerEvent(Point(x, y)))
    tool.release(PointerEvent(Point(x, y)))


def type_text(tool, text):
    for ch in text:
        if ch == "\n":
            assert tool.key_press(KeyEvent("Enter"))
        else:
            event = KeyEvent(ch.upper(), NO_MODIFIERS, ch)
            assert tool.wants_key(event)
            assert tool.key_press(event)


def key(tool, name, mods=NO_MODIFIERS):
    return tool.key_press(KeyEvent(name, mods))


def texts(session):
    return [n for n in session.document.layers()[0].children if isinstance(n, Text)]


def test_click_and_type_creates_text_with_tool_font(session, tool):
    shapes = session.settings.shapes
    shapes.text_font_size = 30
    shapes.text_bold = True
    shapes.text_anchor = TextAnchor.MIDDLE
    session.settings.default_style = Style(fill=Color(10, 20, 30), stroke=Color(0, 0, 0))
    click(tool, 50, 60)
    assert texts(session) == []  # nothing until the first character
    assert any(isinstance(o, OverlayLine) for o in tool.overlays(1.0))
    type_text(tool, "Hi\nyou")
    (text,) = texts(session)
    assert text.text == "Hi\nyou" and (text.x, text.y) == (50, 60)
    assert text.font_size == 30 and text.font_weight == 700
    assert text.anchor == TextAnchor.MIDDLE
    assert text.style.fill == Color(10, 20, 30) and text.style.stroke is None
    assert session.selection.ids == [text.id]
    assert key(tool, "Escape") and not tool.editing
    assert session.selection.ids == [text.id]
    # The whole session is one undo step.
    session.history.undo()
    assert texts(session) == []


def test_caret_moves_and_deletes(session, tool):
    click(tool, 10, 50)
    type_text(tool, "abc\nde")
    text = texts(session)[0]
    key(tool, "Up")  # column 2 of "abc"
    key(tool, "Backspace")
    assert text.text == "ac\nde"
    key(tool, "Home")
    key(tool, "Delete")
    assert text.text == "c\nde"
    key(tool, "End")
    key(tool, "Right")
    key(tool, "Right")
    type_text(tool, "X")
    assert text.text == "c\ndXe"
    key(tool, "Left")
    key(tool, "Down")
    assert tool.caret == 3  # before "X": Down on the last line keeps the column


def test_click_on_text_edits_it_at_the_click(session, tool):
    text = Text(x=10, y=50, text="Hello", font_size=20, style=Style(fill=Color(0, 0, 0)))
    session.document.layers()[0].append(text)
    box = text.outline().bbox()
    click(tool, box.right - 0.5, box.center.y)
    assert tool.editing and session.selection.ids == [text.id]
    assert tool.caret == 5
    assert any(isinstance(o, OverlayBox) for o in tool.overlays(1.0))
    type_text(tool, "!")
    assert text.text == "Hello!"
    click(tool, box.x + 0.5, box.center.y)
    assert tool.caret == 0


def test_text_inside_transformed_group(session, tool):
    text = Text(x=0, y=0, text="Hey", font_size=20, transform=Transform.translate(100, 100))
    session.document.layers()[0].append(text)
    box = text.outline().transformed(text.world_transform()).bbox()
    click(tool, box.right - 0.5, box.center.y)
    assert tool.caret == 3
    line = next(o for o in tool.overlays(1.0) if isinstance(o, OverlayLine))
    assert line.p0.x == pytest.approx(box.right, abs=2)


def test_emptied_text_is_deleted_and_shortcuts_are_left_alone(session, tool):
    click(tool, 10, 50)
    type_text(tool, "a")
    key(tool, "Backspace")
    tool.finish()
    assert texts(session) == []
    # Ctrl shortcuts (copy, undo...) are not claimed; without editing nothing is.
    click(tool, 10, 50)
    assert not tool.wants_key(KeyEvent("C", CTRL, "\x03"))
    assert tool.wants_key(KeyEvent(" ", NO_MODIFIERS, " "))
    tool.finish()
    assert not tool.wants_key(KeyEvent("T", NO_MODIFIERS, "t"))


def test_switching_tools_and_clicking_elsewhere_finish(session, tool):
    rect = Rect(x=150, y=150, width=20, height=20)
    session.document.layers()[0].append(rect)
    click(tool, 10, 50)
    type_text(tool, "one")
    click(tool, 100, 100)  # empty canvas: new caret, first text kept
    type_text(tool, "two")
    tool.deactivate()
    assert [t.text for t in texts(session)] == ["one", "two"]
    assert not tool.editing
