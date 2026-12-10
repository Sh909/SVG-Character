"""Shared drag-to-create behaviour for the shape tools.

The shape is inserted once the pointer passes the drag tolerance and then
updated on every move; all of it is one undo step (``merge_key``). On release
the new shape becomes the selection.
"""

from __future__ import annotations

from typing import Any

from chareditor.core.commands.document_cmds import InsertNode, SetProperties
from chareditor.core.elements import Element
from chareditor.core.geometry.transform import Point
from chareditor.render import geometry
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    KeyEvent,
    Overlay,
    OverlayBox,
    OverlaySnap,
    PointerEvent,
    Tool,
    ToolContext,
)
from chareditor.tools.snapping import Snapper, SnapResult


class ShapeTool(Tool):
    cursor = "cross"
    merge_key = "draw-shape"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._start: Point | None = None
        self._element_id: str | None = None
        self._snapper: Snapper | None = None
        self._snap: SnapResult | None = None

    # Subclasses -------------------------------------------------------------

    def create_element(self) -> Element:
        raise NotImplementedError

    def shape_properties(self, start: Point, pos: Point, event: PointerEvent) -> dict[str, Any]:
        raise NotImplementedError

    # Events -----------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        # Built before the new shape exists, so it never snaps to itself.
        self._snapper = Snapper(self.session)
        self._start = self._snapped(event)
        self._element_id = None

    def move(self, event: PointerEvent) -> None:
        if self._start is None:
            return
        if self._element_id is not None and self.session.document.find(self._element_id) is None:
            self._finish()  # undone in the middle of the drag
            return
        if self._element_id is None:
            if self._start.distance_to(event.pos) <= DRAG_TOLERANCE_PX * event.pixel_size:
                return
            element = self.create_element()
            element.style = self.session.settings.default_style
            layer = self.session.selection.current_layer()
            label = f"Create {self.label.lower()}"
            self.ctx.execute(
                InsertNode(layer.id, len(layer.children), element, label, self.merge_key)
            )
            self._element_id = element.id
        props = self.shape_properties(self._start, self._snapped(event), event)
        self.ctx.execute(
            SetProperties(self._element_id, props, f"Create {self.label.lower()}", self.merge_key)
        )
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        if self._element_id is not None:
            self.session.selection.set([self._element_id])
        self._finish()

    def cancel(self) -> None:
        if self._element_id is not None:
            self.session.history.end_merge()
            self.session.history.undo()
        self._finish()

    def key_press(self, event: KeyEvent) -> bool:
        if event.key == "Escape":
            if self._start is not None:
                self.cancel()
            else:
                self.session.selection.clear()
            return True
        return False

    def _snapped(self, event: PointerEvent) -> Point:
        self._snap = (
            self._snapper.snap_point(event.pos, event.pixel_size) if self._snapper else None
        )
        return self._snap.point if self._snap is not None else event.pos

    def _finish(self) -> None:
        self.session.history.end_merge()
        self._snapper = None
        self._snap = None
        self._start = None
        self._element_id = None
        self.ctx.request_redraw()

    def overlays(self, pixel_size: float) -> list[Overlay]:
        if self._start is not None:
            snap = self._snap
            return [OverlaySnap(snap.point, snap.kind.value)] if snap is not None else []
        box = geometry.nodes_bbox(self.session.selection.nodes())
        return [OverlayBox(box)] if box is not None else []
