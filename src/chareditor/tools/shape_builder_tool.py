"""Shape Builder tool (Inkscape's ``booleans-tool``).

The selected objects are fractured into the pieces their outlines form. Drag
over pieces to unite them (each release is one task), Shift+drag to delete
them; a click on a piece keeps it as it is. Enter, or leaving the tool,
applies the tasks: when anything was united only the built shapes are kept,
otherwise every remaining piece. Esc discards the tasks and Ctrl+Z undoes the
last one. Pieces take the style of the topmost object that covers them.
"""

from __future__ import annotations

from dataclasses import dataclass

from chareditor.core.commands.path_cmds import (
    selected_elements,
    shape_builder_nodes,
    world_outline,
)
from chareditor.core.document import Document, DocumentChange
from chareditor.core.elements import Element
from chareditor.core.geometry import path_ops
from chareditor.core.geometry.boolean import BooleanOp, combine
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import N_
from chareditor.tools.base import (
    KeyEvent,
    Overlay,
    OverlayRegion,
    PointerEvent,
    RegionKind,
    Tool,
    ToolContext,
)

STATUS = N_(
    "Drag over pieces to unite them, Shift+drag to delete them, click to keep one; "
    "Enter to apply, Esc to reset, Ctrl+Z to undo the last step"
)
EMPTY_STATUS = N_("Select the objects to build shapes from")


@dataclass(frozen=True, slots=True)
class Piece:
    data: PathData  # world coordinates
    key: str  # id of the source whose style the piece takes
    built: bool = False


class ShapeBuilderTool(Tool):
    name = "booleans"
    label = "Shape Builder"
    shortcut = "X"
    cursor = "cross"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self.pieces: list[Piece] = []
        self._source_ids: list[str] = []
        self._undo: list[list[Piece]] = []
        self._stroke: list[int] = []
        self._dragging = False
        self._deleting = False
        self._hover: int | None = None
        self._busy = False  # ignore our own document and selection changes
        self._doc: Document | None = None

    # --- lifecycle ----------------------------------------------------------

    def activate(self) -> None:
        self.session.selection.changed.connect(self._on_selection_changed)
        self.reset()

    def deactivate(self) -> None:
        # Like Inkscape, leaving the tool applies the pending steps.
        self.apply()
        self.session.selection.changed.disconnect(self._on_selection_changed)
        self._watch(None)
        self.pieces, self._source_ids, self._undo = [], [], []
        self._end_drag()

    def _watch(self, doc: Document | None) -> None:
        if self._doc is not None:
            self._doc.changed.disconnect(self._on_document_changed)
        self._doc = doc
        if doc is not None:
            doc.changed.connect(self._on_document_changed)

    def _on_selection_changed(self, _ids: list[str]) -> None:
        if not self._busy:
            self.reset()

    def _on_document_changed(self, _change: DocumentChange) -> None:
        if not self._busy:
            self.reset()

    def reset(self) -> None:
        """Split the current selection into pieces, dropping pending steps."""
        doc = self.session.document
        if doc is not self._doc:
            self._watch(doc)
        elements = [
            e
            for e in selected_elements(doc, self.session.selection.ids, Element)
            if e.is_effectively_visible() and not e.is_effectively_locked()
        ]
        self._source_ids = [e.id for e in elements]
        operands = [(world_outline(e), e.id) for e in elements]
        self.pieces = [Piece(data, key) for data, key in path_ops.fracture(operands)]
        self._undo = []
        self._end_drag()
        self.ctx.set_status(STATUS if self.pieces else EMPTY_STATUS)
        self.ctx.request_redraw()

    # --- pointer ------------------------------------------------------------

    def piece_at(self, pos: Point) -> int | None:
        return next(
            (i for i, p in enumerate(self.pieces) if path_ops.contains_point(p.data, pos)), None
        )

    def press(self, event: PointerEvent) -> None:
        self._dragging = True
        self._deleting = event.modifiers.shift
        index = self.piece_at(event.pos)
        self._stroke = [] if index is None else [index]
        self.ctx.request_redraw()

    def move(self, event: PointerEvent) -> None:
        index = self.piece_at(event.pos)
        if self._dragging:
            if index is not None and index not in self._stroke:
                self._stroke.append(index)
                self.ctx.request_redraw()
            return
        self._deleting = event.modifiers.shift
        if index != self._hover:
            self._hover = index
            self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        if not self._dragging:
            return
        touched = set(self._stroke)
        stroke = [self.pieces[i] for i in self._stroke]
        self._end_drag()
        if not stroke or (not self._deleting and len(stroke) == 1 and stroke[0].built):
            return
        self._undo.append(list(self.pieces))
        rest = [p for i, p in enumerate(self.pieces) if i not in touched]
        if not self._deleting:
            united = combine(BooleanOp.UNION, [p.data for p in stroke])
            rest.append(Piece(united, stroke[0].key, built=True))
        self.pieces = rest
        self.ctx.request_redraw()

    def _end_drag(self) -> None:
        self._dragging = False
        self._stroke = []
        self._hover = None

    # --- steps --------------------------------------------------------------

    @property
    def has_steps(self) -> bool:
        return bool(self._undo)

    def apply(self) -> None:
        """Replace the sources by the built shapes (or by all remaining pieces)."""
        if not self._undo:
            return
        built = [p for p in self.pieces if p.built]
        results = [(p.data, p.key) for p in (built or self.pieces)]
        cmd, new_ids = shape_builder_nodes(self.session.document, self._source_ids, results)
        self._busy = True
        try:
            self.ctx.execute(cmd)
            self.session.selection.set(new_ids)
        finally:
            self._busy = False
        self.reset()

    def undo_step(self) -> None:
        if self._undo:
            self.pieces = self._undo.pop()
            self._end_drag()
            self.ctx.request_redraw()

    def cancel(self) -> None:
        if self._dragging:
            self._end_drag()
            self.ctx.request_redraw()

    def _is_undo(self, event: KeyEvent) -> bool:
        return event.key == "Z" and event.modifiers.ctrl and not event.modifiers.shift

    def wants_key(self, event: KeyEvent) -> bool:
        return self.has_steps and (event.key in ("Enter", "Escape") or self._is_undo(event))

    def key_press(self, event: KeyEvent) -> bool:
        if event.key == "Enter":
            self.apply()
            return True
        if event.key == "Escape":
            if self._undo or self._dragging:
                self.reset()
            else:
                self.session.selection.clear()
            return True
        if self._is_undo(event) and self._undo:
            self.undo_step()
            return True
        return False

    def overlays(self, pixel_size: float) -> list[Overlay]:
        result: list[Overlay] = []
        for i, piece in enumerate(self.pieces):
            active = i in self._stroke or (not self._dragging and i == self._hover)
            if active:
                kind = RegionKind.DELETE if self._deleting else RegionKind.ADD
            else:
                kind = RegionKind.BUILT if piece.built else RegionKind.FRAGMENT
            result.append(OverlayRegion(piece.data, kind))
        return result
