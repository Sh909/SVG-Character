"""Text tool (Inkscape's ``text-tool``), for game UI labels.

Click on empty canvas places the caret; the text is created with the first
typed character, using the font from the tool controls and the current fill
(no stroke). Click on a text to edit it. Enter starts a new line; Backspace,
Delete, arrows, Home and End edit and move the caret; Esc (or clicking
elsewhere) finishes. A whole editing session is one undo step, and a text
left empty is deleted. Flowed text and text on path are out of scope.
"""

from __future__ import annotations

from chareditor.core.commands.base import CompoundCommand
from chareditor.core.commands.document_cmds import InsertNode, RemoveNode, SetProperties
from chareditor.core.elements import Text
from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import N_
from chareditor.core.style import Color, Style
from chareditor.core.text import BOLD_WEIGHT, NORMAL_WEIGHT
from chareditor.render import geometry
from chareditor.render.qt_text import TextMetrics
from chareditor.tools.base import (
    KeyEvent,
    Overlay,
    OverlayBox,
    OverlayLine,
    PointerEvent,
    Tool,
    ToolContext,
)

STATUS = N_("Click to place the cursor and type; click a text to edit it; Esc to finish")
EDITING_STATUS = N_("Type the text; Enter for a new line; Esc to finish")
HIT_TOLERANCE_PX = 3.0
_EDIT_KEYS = {"Enter", "Escape", "Backspace", "Delete", "Left", "Right", "Up", "Down",
              "Home", "End"}  # fmt: skip


def _line_col(text: str, index: int) -> tuple[int, int]:
    before = text[:index].split("\n")
    return len(before) - 1, len(before[-1])


def _index(text: str, line: int, col: int) -> int:
    lines = text.split("\n")
    line = min(max(line, 0), len(lines) - 1)
    return sum(len(s) + 1 for s in lines[:line]) + min(col, len(lines[line]))


class TextTool(Tool):
    name = "text"
    label = "Text"
    shortcut = "T"
    cursor = "text"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._text_id: str | None = None
        # Caret placed on empty canvas (document coordinates); the text is
        # created with the first character, with the font set at that moment.
        self._pending: Point | None = None
        self.caret = 0  # index into the text

    # --- state ----------------------------------------------------------------

    @property
    def editing(self) -> bool:
        return self._text_id is not None or self._pending is not None

    def current(self) -> Text | None:
        """The text being edited, or a preview of the one about to be created."""
        if self._text_id is not None:
            node = self.session.document.find(self._text_id)
            if isinstance(node, Text):
                return node
            self._text_id = None
        return self.new_text(self._pending) if self._pending is not None else None

    def _merge_key(self) -> str:
        return f"text-edit-{self._text_id}"

    def new_text(self, pos: Point) -> Text:
        """A text at ``pos`` (document coordinates) with the tool's font."""
        s = self.session.settings.shapes
        style = self.session.settings.default_style
        layer = self.session.selection.current_layer()
        local = layer.world_transform().inverted().map(pos)
        return Text(
            x=local.x,
            y=local.y,
            font_family=s.text_font_family,
            font_size=s.text_font_size,
            font_weight=BOLD_WEIGHT if s.text_bold else NORMAL_WEIGHT,
            italic=s.text_italic,
            anchor=s.text_anchor,
            line_height=s.text_line_height,
            letter_spacing=s.text_letter_spacing,
            style=Style(
                fill=style.fill or Color(0, 0, 0),
                stroke=None,
                stroke_width=style.stroke_width,
                opacity=style.opacity,
            ),
        )

    # --- lifecycle ------------------------------------------------------------

    def activate(self) -> None:
        self.ctx.set_status(STATUS)
        # Like Inkscape, a selected text gets the caret (at its end).
        selected = self.session.selection.nodes()
        if len(selected) == 1 and isinstance(selected[0], Text):
            self.edit(selected[0])

    def deactivate(self) -> None:
        self.finish()

    def cancel(self) -> None:
        self.finish()

    def finish(self) -> None:
        """End the editing session; an empty text is deleted."""
        text = self.current()
        if self._text_id is not None and text is not None:
            if not text.text.strip():
                remove = RemoveNode(text.id, "Delete empty text")
                self.ctx.execute(CompoundCommand([remove], remove.label, self._merge_key()))
                self.session.selection.clear()
            self.session.history.end_merge()
        self._text_id = None
        self._pending = None
        self.caret = 0
        self.ctx.request_redraw()

    def edit(self, text: Text, caret: int | None = None) -> None:
        """Start editing an existing text."""
        if text.id != self._text_id:
            self.finish()
        self._text_id = text.id
        self._pending = None
        self.caret = len(text.text) if caret is None else caret
        self.session.selection.set([text.id])
        self.ctx.set_status(EDITING_STATUS)
        self.ctx.request_redraw()

    # --- pointer --------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        doc = self.session.document
        hit = geometry.hit_test(doc, event.pos, HIT_TOLERANCE_PX * event.pixel_size)
        if isinstance(hit, Text):
            local = hit.world_transform().inverted().map(event.pos)
            line, col = TextMetrics(hit.layout()).position_at(local - Point(hit.x, hit.y))
            self.edit(hit, _index(hit.text, line, col))
            return
        self.finish()
        self._pending = event.pos
        self.session.selection.clear()
        self.ctx.set_status(EDITING_STATUS)
        self.ctx.request_redraw()

    # --- keys -----------------------------------------------------------------

    @staticmethod
    def _types(event: KeyEvent) -> bool:
        return bool(event.text) and not event.modifiers.ctrl and not event.modifiers.alt

    def context_click(self, event: PointerEvent) -> None:
        if not self.editing:
            super().context_click(event)

    def wants_key(self, event: KeyEvent) -> bool:
        return self.editing and (self._types(event) or event.key in _EDIT_KEYS)

    def key_press(self, event: KeyEvent) -> bool:
        if not self.editing:
            if event.key == "Escape":
                self.session.selection.clear()
                return True
            return False
        key = event.key
        if key == "Escape":
            kept = self._text_id
            self.finish()
            if kept is not None and self.session.document.find(kept) is not None:
                self.session.selection.set([kept])
            return True
        if key == "Enter":
            self.insert("\n")
        elif key == "Backspace":
            self._delete(-1)
        elif key == "Delete":
            self._delete(1)
        elif key in ("Left", "Right", "Up", "Down", "Home", "End"):
            self._move(key)
        elif self._types(event):
            self.insert(event.text)
        else:
            return False
        self.ctx.request_redraw()
        return True

    def insert(self, chars: str) -> None:
        text = self.current()
        if text is None:
            return
        value = text.text[: self.caret] + chars + text.text[self.caret :]
        self._set_text(value)
        self.caret += len(chars)

    def _delete(self, direction: int) -> None:
        text = self.current()
        if text is None:
            return
        start, end = (self.caret - 1, self.caret) if direction < 0 else (self.caret, self.caret + 1)
        if start < 0 or end > len(text.text):
            return
        self._set_text(text.text[:start] + text.text[end:])
        self.caret = start

    def _move(self, key: str) -> None:
        text = self.current()
        if text is None:
            return
        line, col = _line_col(text.text, self.caret)
        if key == "Left":
            self.caret = max(self.caret - 1, 0)
        elif key == "Right":
            self.caret = min(self.caret + 1, len(text.text))
        elif key in ("Up", "Down"):
            self.caret = _index(text.text, line + (1 if key == "Down" else -1), col)
        elif key == "Home":
            self.caret = _index(text.text, line, 0)
        else:
            self.caret = _index(text.text, line, len(text.text.split("\n")[line]))

    def _set_text(self, value: str) -> None:
        if self._pending is not None:
            text = self.new_text(self._pending)
            text.text = value
            layer = self.session.selection.current_layer()
            self._pending = None
            self._text_id = text.id
            self.ctx.execute(
                InsertNode(layer.id, len(layer.children), text, "Create text", self._merge_key())
            )
            self.session.selection.set([text.id])
            return
        assert self._text_id is not None
        self.ctx.execute(
            SetProperties(self._text_id, {"text": value}, "Edit text", self._merge_key())
        )

    # --- feedback -------------------------------------------------------------

    def overlays(self, pixel_size: float) -> list[Overlay]:
        text = self.current()
        if text is None:
            return []
        line, col = _line_col(text.text, self.caret)
        top, bottom = TextMetrics(text.layout()).caret(line, col)
        origin = Point(text.x, text.y)
        world = (
            text.world_transform()
            if self._pending is None
            else self.session.selection.current_layer().world_transform()
        )
        result: list[Overlay] = [OverlayLine(world.map(top + origin), world.map(bottom + origin))]
        if self._pending is None:
            box = geometry.node_bbox(text)
            if box is not None:
                result.append(OverlayBox(box))
        return result
