"""Align and Distribute dialog (docked), modelled on Inkscape's.

Rows of buttons align the selected objects to an anchor ("Relative to") or
distribute them; the work is done by ``core.align`` and applied as one
undoable command per click.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.align import (
    AlignTo,
    Edge,
    Spacing,
    align_moves,
    distribute_moves,
    move_nodes,
)
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.i18n import N_, tr
from chareditor.core.session import Session
from chareditor.render import geometry
from chareditor.ui.icons import icon

TARGETS = [
    (AlignTo.LAST, N_("Last selected")),
    (AlignTo.FIRST, N_("First selected")),
    (AlignTo.BIGGEST, N_("Biggest object")),
    (AlignTo.SMALLEST, N_("Smallest object")),
    (AlignTo.PAGE, N_("Page")),
    (AlignTo.DRAWING, N_("Drawing")),
    (AlignTo.SELECTION, N_("Selection area")),
]

# Button order of Inkscape's dialog.
ALIGN_ORDER = (Edge.BEFORE, Edge.START, Edge.CENTER, Edge.END, Edge.AFTER)
_ALIGN_TIPS = {
    Edge.BEFORE: (N_("Align right edges of objects to the left edge of anchor"),
                  N_("Align bottom edges of objects to the top edge of anchor")),
    Edge.START: (N_("Align left edges"), N_("Align top edges")),
    Edge.CENTER: (N_("Center on vertical axis"), N_("Center on horizontal axis")),
    Edge.END: (N_("Align right edges"), N_("Align bottom edges")),
    Edge.AFTER: (N_("Align left edges of objects to the right edge of anchor"),
                 N_("Align top edges of objects to the bottom edge of anchor")),
}  # fmt: skip
_DISTRIBUTE_TIPS = {
    Spacing.START: (N_("Distribute left edges equidistantly"),
                    N_("Distribute top edges equidistantly")),
    Spacing.CENTER: (N_("Distribute centers equidistantly horizontally"),
                     N_("Distribute centers equidistantly vertically")),
    Spacing.END: (N_("Distribute right edges equidistantly"),
                  N_("Distribute bottom edges equidistantly")),
    Spacing.GAPS: (N_("Make horizontal gaps between objects equal"),
                   N_("Make vertical gaps between objects equal")),
}  # fmt: skip


class AlignPanel(QWidget):
    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        layout = QVBoxLayout(self)

        options = QFormLayout()
        self.target = QComboBox()
        for value, text in TARGETS:
            self.target.addItem(tr(text), value)
        options.addRow(tr("Relative to"), self.target)
        self.as_group = QCheckBox(tr("Treat selection as group"))
        options.addRow(self.as_group)
        layout.addLayout(options)

        self.buttons: dict[str, QToolButton] = {}
        align_box = QGroupBox(tr("Align"))
        align_grid = QGridLayout(align_box)
        for row, horizontal in enumerate((True, False)):
            axis = "h" if horizontal else "v"
            for col, edge in enumerate(ALIGN_ORDER):
                tip = _ALIGN_TIPS[edge][row]
                button = self._button(
                    f"align-{axis}-{edge}", tip, lambda e=edge, h=horizontal: self.align(e, h)
                )
                align_grid.addWidget(button, row, col)
        layout.addWidget(align_box)

        distribute_box = QGroupBox(tr("Distribute"))
        distribute_grid = QGridLayout(distribute_box)
        for row, horizontal in enumerate((True, False)):
            axis = "h" if horizontal else "v"
            for col, spacing in enumerate(Spacing):
                tip = _DISTRIBUTE_TIPS[spacing][row]
                button = self._button(
                    f"distribute-{axis}-{spacing}",
                    tip,
                    lambda s=spacing, h=horizontal: self.distribute(s, h),
                )
                distribute_grid.addWidget(button, row, col)
        layout.addWidget(distribute_box)
        layout.addStretch(1)

        session.selection.changed.connect(lambda _ids: self._update_enabled())
        self._update_enabled()

    def _button(self, name: str, tip: str, slot: Callable[[], None]) -> QToolButton:
        button = QToolButton()
        button.setIcon(icon(name))
        button.setIconSize(QSize(22, 22))
        button.setToolTip(tr(tip))
        button.setAutoRaise(True)
        button.clicked.connect(lambda _checked=False: slot())
        self.buttons[name] = button
        return button

    def _update_enabled(self) -> None:
        enabled = not self.session.selection.is_empty()
        for button in self.buttons.values():
            button.setEnabled(enabled)

    # --- actions ---------------------------------------------------------

    def _objects(self) -> tuple[list[str], list[BBox]]:
        """Selected top-level objects in selection order, with their boxes."""
        selected = set(self.session.selection.ids)
        ids: list[str] = []
        boxes: list[BBox] = []
        for node in self.session.selection.nodes():
            if any(a.id in selected for a in node.ancestors()):
                continue
            box = geometry.node_bbox(node)
            if box is not None:
                ids.append(node.id)
                boxes.append(box)
        return ids, boxes

    def _execute(self, ids: list[str], moves: list[Point], label: str) -> None:
        cmd = move_nodes(self.session.document, ids, moves, label)
        if cmd.children:
            self.session.execute(cmd)

    def align(self, edge: Edge, horizontal: bool) -> None:
        ids, boxes = self._objects()
        if not ids:
            return
        doc = self.session.document
        moves = align_moves(
            boxes,
            edge,
            horizontal,
            self.target.currentData(),
            page=BBox(0.0, 0.0, doc.width, doc.height),
            drawing=geometry.nodes_bbox(list(doc.layers())),
            as_group=self.as_group.isChecked(),
        )
        self._execute(ids, moves, "Align")

    def distribute(self, spacing: Spacing, horizontal: bool) -> None:
        ids, boxes = self._objects()
        if ids:
            self._execute(ids, distribute_moves(boxes, spacing, horizontal), "Distribute")
