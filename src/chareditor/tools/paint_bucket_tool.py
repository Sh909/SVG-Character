"""Paint Bucket tool (Inkscape's ``flood-tool``): fill a bounded area.

Inkscape traces a rendered bitmap; this tool works on the vector outlines of
fills and strokes (``path_cmds.bucket_region``), so the result is exact and
has few nodes. Click creates a path on top of the current layer with the
current fill and no stroke; Shift+click adds the area to the selected path;
Ctrl+click sets the fill of the clicked object. The area can grow or shrink
by a fixed amount (tool controls).
"""

from __future__ import annotations

from dataclasses import replace

from chareditor.core.commands.document_cmds import InsertNode, SetProperties
from chareditor.core.commands.path_cmds import (
    PathOpError,
    bucket_region,
    grow_region,
    world_outline,
)
from chareditor.core.elements import Path
from chareditor.core.geometry.boolean import BooleanOp, boolean
from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import N_, tr
from chareditor.core.style import Color, Style
from chareditor.render.geometry import hit_test
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    KeyEvent,
    Modifiers,
    PointerEvent,
    Tool,
    ToolContext,
)

STATUS = N_(
    "Click to paint a bounded area, Shift+click to union the new fill with the "
    "selection, Ctrl+click to change the clicked object's fill"
)


class PaintBucketTool(Tool):
    name = "paintbucket"
    label = "Paint Bucket"
    shortcut = "U"
    cursor = "bucket"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._press: Point | None = None

    def activate(self) -> None:
        self.ctx.set_status(STATUS)

    def press(self, event: PointerEvent) -> None:
        self._press = event.pos

    def release(self, event: PointerEvent) -> None:
        start, self._press = self._press, None
        if start is None or start.distance_to(event.pos) > DRAG_TOLERANCE_PX * event.pixel_size:
            return
        self.fill_at(start, event.modifiers)

    def cancel(self) -> None:
        self._press = None

    def fill_style(self) -> Style:
        style = self.session.settings.default_style
        return replace(style, fill=style.fill or Color(0, 0, 0), stroke=None)

    def fill_at(self, pos: Point, modifiers: Modifiers) -> str | None:
        """Fill the area at ``pos``; returns the id of the filled path, if any."""
        doc = self.session.document
        if modifiers.ctrl:
            element = hit_test(doc, pos)
            if element is None:
                return None
            fill = self.fill_style().fill
            style = replace(element.style, fill=fill)
            self.ctx.execute(SetProperties(element.id, {"style": style}, "Set fill"))
            return element.id
        target = self._union_target() if modifiers.shift else None
        skip = frozenset([target.id]) if target is not None else frozenset()
        try:
            region = bucket_region(doc, pos, skip)
        except PathOpError as error:
            self.ctx.set_status(str(error))
            return None
        region = grow_region(region, self.session.settings.shapes.bucket_grow)
        if region.is_empty():
            self.ctx.set_status(tr("The area is empty after shrinking"))
            return None
        label = "Fill bounded area"
        if target is not None:
            united = boolean(BooleanOp.UNION, world_outline(target), region)
            local = united.transformed(target.world_transform().inverted())
            self.ctx.execute(SetProperties(target.id, {"data": local}, label))
            return target.id
        layer = self.session.selection.current_layer()
        local = region.transformed(layer.world_transform().inverted())
        path = Path(style=self.fill_style(), data=local)
        self.ctx.execute(InsertNode(layer.id, len(layer.children), path, label))
        self.session.selection.set([path.id])
        self.ctx.set_status(tr("Area filled"))
        return path.id

    def _union_target(self) -> Path | None:
        paths = [n for n in self.session.selection.nodes() if isinstance(n, Path)]
        return paths[-1] if paths else None

    def key_press(self, event: KeyEvent) -> bool:
        if event.key == "Escape":
            self.session.selection.clear()
            return True
        return False
