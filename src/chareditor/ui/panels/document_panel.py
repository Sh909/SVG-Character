"""Document Properties dialog (docked), modelled on Inkscape's (Ctrl+Shift+D).

Page size, page background, grid spacing and "Resize page to drawing or
selection" (Ctrl+Shift+R), which game assets need to get tight export areas.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.commands.document_cmds import SetProperties, fit_page_to_box
from chareditor.core.document import DocumentChange
from chareditor.core.i18n import tr
from chareditor.core.session import Session
from chareditor.core.style import WHITE, Color
from chareditor.render import geometry
from chareditor.ui.panels.properties_panel import ColorButton


def _spin(minimum: float, maximum: float, suffix: str = " px") -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(minimum, maximum)
    box.setDecimals(2)
    box.setSuffix(suffix)
    box.setKeyboardTracking(False)
    return box


class DocumentPanel(QWidget):
    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self._updating = False
        layout = QVBoxLayout(self)

        page = QGroupBox(tr("Page"))
        form = QFormLayout(page)
        self.width_box = _spin(0.01, 100_000)
        self.height_box = _spin(0.01, 100_000)
        form.addRow(tr("Width"), self.width_box)
        form.addRow(tr("Height"), self.height_box)
        background = QHBoxLayout()
        self.background_on = QCheckBox(tr("Color"))
        self.background_on.setToolTip(tr("Unchecked: transparent page (checkerboard)"))
        self.background_color = ColorButton()
        self.background_color.set_color(WHITE)
        background.addWidget(self.background_on)
        background.addWidget(self.background_color)
        background.addStretch(1)
        form.addRow(tr("Background"), background)
        layout.addWidget(page)

        resize = QGroupBox(tr("Resize page to content"))
        form = QFormLayout(resize)
        self.margin = _spin(0.0, 10_000)
        form.addRow(tr("Margin"), self.margin)
        self.resize_button = QPushButton(tr("Resize to Drawing or Selection"))
        self.resize_button.setToolTip(
            tr(
                "Fit the page to the selection, or to the whole drawing when nothing is "
                "selected (Ctrl+Shift+R)"
            )
        )
        self.resize_button.clicked.connect(self.resize_to_content)
        form.addRow(self.resize_button)
        layout.addWidget(resize)

        grid = QGroupBox(tr("Grid"))
        form = QFormLayout(grid)
        self.grid_spacing = _spin(0.5, 10_000)
        form.addRow(tr("Spacing"), self.grid_spacing)
        layout.addWidget(grid)
        layout.addStretch(1)

        self.width_box.valueChanged.connect(lambda v: self._set(width=v))
        self.height_box.valueChanged.connect(lambda v: self._set(height=v))
        self.grid_spacing.valueChanged.connect(lambda v: self._set(grid_spacing=v))
        self.background_on.toggled.connect(lambda _on: self._set_background())
        self.background_color.color_changed.connect(lambda _c: self._set_background())

        session.document_replaced.connect(self._on_document_replaced)
        session.document.changed.connect(self._on_document_changed)
        self.refresh()

    # --- model → widgets -------------------------------------------------

    def _on_document_replaced(self, _doc: object) -> None:
        self.session.document.changed.connect(self._on_document_changed)
        self.refresh()

    def _on_document_changed(self, change: DocumentChange) -> None:
        if self.session.document.id in change.node_ids:
            self.refresh()

    def refresh(self) -> None:
        doc = self.session.document
        self._updating = True
        try:
            self.width_box.setValue(doc.width)
            self.height_box.setValue(doc.height)
            self.grid_spacing.setValue(doc.grid_spacing)
            self.background_on.setChecked(doc.background is not None)
            if doc.background is not None:
                self.background_color.set_color(doc.background)
            self.background_color.setEnabled(doc.background is not None)
        finally:
            self._updating = False

    # --- widgets → model -------------------------------------------------

    def _set(self, **values: float | Color | None) -> None:
        if self._updating:
            return
        doc = self.session.document
        if all(getattr(doc, k) == v for k, v in values.items()):
            return
        self.session.execute(SetProperties(doc.id, dict(values), "Document properties"))

    def _set_background(self) -> None:
        on = self.background_on.isChecked()
        self.background_color.setEnabled(on)
        self._set(background=self.background_color.color if on else None)

    def resize_to_content(self) -> None:
        session = self.session
        nodes = session.selection.nodes() or list(session.document.layers())
        box = geometry.nodes_bbox(nodes, visual=True)  # strokes must fit in the page
        if box is None:
            return
        session.execute(fit_page_to_box(session.document, box, self.margin.value()))
