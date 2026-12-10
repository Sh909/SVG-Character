"""Command base class.

Every document edit is a ``Command``. Commands hold enough state to undo
themselves and are applied through ``History.execute``.

Continuous interactions (dragging, live property edits) execute one command per
pointer move with the same ``merge_key``; ``History`` folds them into a single
undo step until ``History.end_merge`` is called.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from chareditor.core.document import Document


class Command(ABC):
    label: str = ""
    merge_key: str | None = None

    @abstractmethod
    def do(self, doc: Document) -> None: ...

    @abstractmethod
    def undo(self, doc: Document) -> None: ...

    def redo(self, doc: Document) -> None:
        self.do(doc)

    def can_merge(self, other: Command) -> bool:
        """True if ``other`` (already applied) can be folded into this command."""
        return False

    def merge(self, other: Command) -> None:
        """Absorb ``other``; only called when ``can_merge`` returned True."""
        raise NotImplementedError


class CompoundCommand(Command):
    """Several commands applied and undone as one step."""

    def __init__(
        self, children: list[Command], label: str = "", merge_key: str | None = None
    ) -> None:
        self.children = children
        self.label = label or (children[0].label if children else "")
        self.merge_key = merge_key

    def do(self, doc: Document) -> None:
        with doc.batch():
            for cmd in self.children:
                cmd.do(doc)

    def undo(self, doc: Document) -> None:
        with doc.batch():
            for cmd in reversed(self.children):
                cmd.undo(doc)

    def redo(self, doc: Document) -> None:
        with doc.batch():
            for cmd in self.children:
                cmd.redo(doc)

    def can_merge(self, other: Command) -> bool:
        return True

    def merge(self, other: Command) -> None:
        # Dragging several objects produces compounds with the same shape: merge pairwise.
        if (
            isinstance(other, CompoundCommand)
            and len(other.children) == len(self.children)
            and all(a.can_merge(b) for a, b in zip(self.children, other.children, strict=True))
        ):
            for a, b in zip(self.children, other.children, strict=True):
                a.merge(b)
        elif self.children and self.children[-1].can_merge(other):
            self.children[-1].merge(other)
        else:
            self.children.append(other)
