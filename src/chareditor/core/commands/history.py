"""Undo/redo stack."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.document import Document
from chareditor.core.events import Signal


class History:
    def __init__(self, document: Document) -> None:
        self.document = document
        self.changed: Signal[None] = Signal()
        self._undo: list[Command] = []
        self._redo: list[Command] = []
        self._merging = False
        # Undo-stack depth that matches the saved file; None if unreachable.
        self._clean_depth: int | None = 0

    # --- state ------------------------------------------------------------

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo_label(self) -> str:
        return self._undo[-1].label if self._undo else ""

    def redo_label(self) -> str:
        return self._redo[-1].label if self._redo else ""

    def is_clean(self) -> bool:
        return self._clean_depth == len(self._undo)

    def mark_clean(self) -> None:
        self._clean_depth = len(self._undo)
        self.changed.emit(None)

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
        self._merging = False
        self._clean_depth = 0
        self.changed.emit(None)

    # --- operations -------------------------------------------------------

    def execute(self, cmd: Command) -> None:
        """Apply ``cmd`` and record it (possibly merging with the previous step)."""
        cmd.do(self.document)
        top = self._undo[-1] if self._undo else None
        if (
            self._merging
            and top is not None
            and cmd.merge_key is not None
            and top.merge_key == cmd.merge_key
        ):
            if top.can_merge(cmd):
                top.merge(cmd)
            else:
                self._undo[-1] = CompoundCommand([top, cmd], top.label, top.merge_key)
            if self._clean_depth == len(self._undo):
                self._clean_depth = None
        else:
            if self._clean_depth is not None and self._clean_depth > len(self._undo):
                self._clean_depth = None
            self._undo.append(cmd)
            self._merging = cmd.merge_key is not None
        self._redo.clear()
        self.changed.emit(None)

    def end_merge(self) -> None:
        """Close the current merge window (call at the end of a drag)."""
        self._merging = False

    @contextmanager
    def transaction(self, label: str) -> Iterator[None]:
        """Fold the commands executed inside the block into one undo step; if
        the block raises, undo them and re-raise. Blocks may be nested. Undo,
        redo and clear must not be called inside."""
        start = len(self._undo)
        self._merging = False
        try:
            with self.document.batch():
                yield
        except BaseException:
            while len(self._undo) > start:
                self._undo.pop().undo(self.document)
            self.changed.emit(None)
            raise
        self._merging = False
        children = self._undo[start:]
        if len(children) < 2:
            return
        del self._undo[start:]
        self._undo.append(CompoundCommand(children, label))
        if self._clean_depth is not None and self._clean_depth > start:
            self._clean_depth = None
        self.changed.emit(None)

    def undo(self) -> bool:
        if not self._undo:
            return False
        self._merging = False
        cmd = self._undo.pop()
        cmd.undo(self.document)
        self._redo.append(cmd)
        self.changed.emit(None)
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        self._merging = False
        cmd = self._redo.pop()
        cmd.redo(self.document)
        self._undo.append(cmd)
        self.changed.emit(None)
        return True
