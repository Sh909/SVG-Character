"""Transform dialog (docked), modelled on Inkscape's (Object ▸ Transform, Ctrl+Shift+M).

Tabs: Move, Scale, Rotate, Skew and Matrix. "Apply" transforms the selection
with the values of the current tab; "Apply to each object separately" uses
every object's own bounding box instead of the selection's.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.geometry.transform import Transform
from chareditor.core.i18n import tr
from chareditor.core.session import Session
from chareditor.ui import selection_ops

LARGE = 1_000_000.0


def _spin(value: float = 0.0, suffix: str = "", decimals: int = 3) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(-LARGE, LARGE)
    box.setDecimals(decimals)
    box.setValue(value)
    if suffix:
        box.setSuffix(suffix)
    return box


class TransformPanel(QWidget):
    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        layout.addWidget(self.tabs)

        # Move
        move = QWidget()
        form = QFormLayout(move)
        self.move_x = _spin(suffix=" px")
        self.move_y = _spin(suffix=" px")
        self.move_relative = QCheckBox(tr("Relative move"))
        self.move_relative.setChecked(True)
        self.move_relative.toggled.connect(self._on_relative_toggled)
        form.addRow(tr("Horizontal"), self.move_x)
        form.addRow(tr("Vertical"), self.move_y)
        form.addRow(self.move_relative)
        self.tabs.addTab(move, tr("Move"))

        # Scale
        scale = QWidget()
        form = QFormLayout(scale)
        self.scale_w = _spin(100.0, " %")
        self.scale_h = _spin(100.0, " %")
        self.scale_proportional = QCheckBox(tr("Scale proportionally"))
        self.scale_w.valueChanged.connect(lambda v: self._keep_proportion(self.scale_h, v))
        self.scale_h.valueChanged.connect(lambda v: self._keep_proportion(self.scale_w, v))
        form.addRow(tr("Width"), self.scale_w)
        form.addRow(tr("Height"), self.scale_h)
        form.addRow(self.scale_proportional)
        self.tabs.addTab(scale, tr("Scale"))

        # Rotate (Inkscape's default direction is counterclockwise)
        rotate = QWidget()
        form = QFormLayout(rotate)
        self.angle = _spin(suffix=" °")
        self.direction = QComboBox()
        self.direction.addItems([tr("Counterclockwise"), tr("Clockwise")])
        form.addRow(tr("Angle"), self.angle)
        form.addRow(tr("Direction"), self.direction)
        self.tabs.addTab(rotate, tr("Rotate"))

        # Skew
        skew = QWidget()
        form = QFormLayout(skew)
        self.skew_x = _spin(suffix=" °")
        self.skew_y = _spin(suffix=" °")
        for box in (self.skew_x, self.skew_y):
            box.setRange(-89.0, 89.0)
        form.addRow(tr("Horizontal"), self.skew_x)
        form.addRow(tr("Vertical"), self.skew_y)
        self.tabs.addTab(skew, tr("Skew"))

        # Matrix
        matrix = QWidget()
        form = QFormLayout(matrix)
        self.matrix = [_spin(v, decimals=4) for v in (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)]
        for name, box in zip("ABCDEF", self.matrix, strict=True):
            form.addRow(name, box)
        self.matrix_replace = QCheckBox(tr("Edit current matrix"))
        self.matrix_replace.toggled.connect(lambda _on: self._load_matrix())
        form.addRow(self.matrix_replace)
        self.tabs.addTab(matrix, tr("Matrix"))

        self.separately = QCheckBox(tr("Apply to each object separately"))
        layout.addWidget(self.separately)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.clear_button = QPushButton(tr("Clear"))
        self.clear_button.clicked.connect(self.clear)
        self.apply_button = QPushButton(tr("Apply"))
        self.apply_button.setDefault(True)
        self.apply_button.clicked.connect(self.apply)
        buttons.addWidget(self.clear_button)
        buttons.addWidget(self.apply_button)
        layout.addLayout(buttons)
        layout.addStretch(1)

        session.selection.changed.connect(lambda _ids: self._on_selection_changed())
        self._on_selection_changed()

    # --- helpers -----------------------------------------------------------

    def _keep_proportion(self, other: QDoubleSpinBox, value: float) -> None:
        if self.scale_proportional.isChecked() and other.value() != value:
            other.blockSignals(True)
            other.setValue(value)
            other.blockSignals(False)

    def _on_relative_toggled(self, relative: bool) -> None:
        """Convert the values so they point to the same place (as Inkscape does)."""
        box = selection_ops.selection_bbox(self.session)
        if box is None:
            return
        sign = -1.0 if relative else 1.0
        self.move_x.setValue(self.move_x.value() + sign * box.x)
        self.move_y.setValue(self.move_y.value() + sign * box.y)

    def _on_selection_changed(self) -> None:
        self.apply_button.setEnabled(not self.session.selection.is_empty())
        self._load_matrix()

    def _load_matrix(self) -> None:
        nodes = self.session.selection.nodes()
        if self.matrix_replace.isChecked() and nodes:
            t = nodes[0].transform
            for box, value in zip(self.matrix, (t.a, t.b, t.c, t.d, t.e, t.f), strict=True):
                box.setValue(value)

    def clear(self) -> None:
        """Reset the current tab to values that change nothing."""
        page = self.tabs.currentIndex()
        if page == 0:
            relative = self.move_relative.isChecked()
            box = selection_ops.selection_bbox(self.session)
            self.move_x.setValue(0.0 if relative or box is None else box.x)
            self.move_y.setValue(0.0 if relative or box is None else box.y)
        elif page == 1:
            self.scale_w.setValue(100.0)
            self.scale_h.setValue(100.0)
        elif page == 2:
            self.angle.setValue(0.0)
        elif page == 3:
            self.skew_x.setValue(0.0)
            self.skew_y.setValue(0.0)
        else:
            for box, value in zip(self.matrix, (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), strict=True):
                box.setValue(value)

    def apply(self) -> None:
        session = self.session
        if session.selection.is_empty():
            return
        separately = self.separately.isChecked()
        page = self.tabs.currentIndex()
        if page == 0:
            selection_ops.move_selection(
                session,
                self.move_x.value(),
                self.move_y.value(),
                self.move_relative.isChecked(),
                separately,
            )
        elif page == 1:
            sx, sy = self.scale_w.value() / 100, self.scale_h.value() / 100
            if abs(sx) > 1e-9 and abs(sy) > 1e-9:
                selection_ops.scale_selection(session, sx, sy, separately)
        elif page == 2:
            clockwise = self.direction.currentIndex() == 1
            degrees = self.angle.value() if clockwise else -self.angle.value()
            selection_ops.rotate_selection_by(session, degrees, separately)
        elif page == 3:
            selection_ops.skew_selection(
                session, self.skew_x.value(), self.skew_y.value(), separately
            )
        else:
            matrix = Transform(*(box.value() for box in self.matrix))
            selection_ops.apply_matrix(session, matrix, self.matrix_replace.isChecked())
