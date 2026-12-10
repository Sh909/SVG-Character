"""Animation ▸ Generate Motion…: choose a motion and key it on the selected objects or bone."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.i18n import N_, tr
from chareditor.core.motion import BONE_MOTION_KINDS, MAX_CYCLES, MOTION_KINDS, Motion

LABELS = {"wave": N_("Wave"), "float": N_("Float"), "pulse": N_("Pulse"), "sway": N_("Sway")}
TIPS = {
    "wave": N_("Crests travel across the points, like a flag"),
    "float": N_("Everything moves together, up and down"),
    "pulse": N_("It grows and shrinks from its centre, like breathing"),
    "sway": N_("One side stays still and the other swings, like grass"),
}
ANGLES = {"wave": 90.0, "float": 90.0, "pulse": 90.0, "sway": 0.0}


class MotionDialog(QDialog):
    def __init__(
        self, target: str, length: int, is_bone: bool = False, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Generate Motion"))
        self.is_bone = is_bone
        self.kind = QComboBox()
        for kind in BONE_MOTION_KINDS if is_bone else MOTION_KINDS:
            self.kind.addItem(tr(LABELS[kind]), kind)
        self.tip = QLabel()
        self.tip.setWordWrap(True)
        self.amplitude = QDoubleSpinBox()
        self.amplitude.setRange(-10_000.0, 10_000.0)
        self.amplitude.setValue(10.0)
        self.cycles = QSpinBox()
        self.cycles.setRange(1, MAX_CYCLES)
        self.cycles.setToolTip(tr("How many times it repeats in the frames chosen"))
        self.waves = QDoubleSpinBox()
        self.waves.setRange(0.0, 64.0)
        self.waves.setSingleStep(0.5)
        self.waves.setValue(1.0)
        self.waves.setToolTip(tr("How many waves fit across the object"))
        self.angle = QDoubleSpinBox()
        self.angle.setRange(-360.0, 360.0)
        self.angle.setSuffix("°")
        self.angle.setToolTip(tr("Where it moves on the page: 0 is right, 90 is down"))
        self.pinned = QCheckBox(tr("One side stays still"))
        self.pinned.setToolTip(tr("The movement grows from one side, like a flag on its pole"))
        self.first = QSpinBox()
        self.first.setRange(0, length - 1)
        self.last = QSpinBox()
        self.last.setRange(0, length - 1)
        self.last.setValue(length - 1)
        self.every = QSpinBox()
        self.every.setRange(1, max(1, length))
        self.every.setValue(2)
        self.every.setSuffix(tr(" frames"))
        self.every.setToolTip(
            tr("Fewer keys are easier to edit; the frames between are interpolated")
        )
        self.add = QCheckBox(tr("Add to the keys already there"))
        self.add.setToolTip(tr("Layer it on top; otherwise it replaces the keys in these frames"))
        self.form = QFormLayout()
        self.form.addRow(tr("For"), QLabel(target))
        self.form.addRow(tr("Motion"), self.kind)
        self.form.addRow(self.tip)
        self.form.addRow(tr("Amount"), self.amplitude)
        self.form.addRow(tr("Cycles"), self.cycles)
        self.form.addRow(tr("Waves"), self.waves)
        self.form.addRow(tr("Direction"), self.angle)
        self.form.addRow(self.pinned)
        self.form.addRow(tr("First frame"), self.first)
        self.form.addRow(tr("Last frame"), self.last)
        self.form.addRow(tr("Key every"), self.every)
        self.form.addRow(self.add)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Generate"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(self.form)
        layout.addWidget(buttons)
        self.kind.currentIndexChanged.connect(self._on_kind)
        self._on_kind()

    def _on_kind(self) -> None:
        kind = self.kind.currentData()
        self.tip.setText(tr(TIPS[kind]))
        self.angle.setValue(ANGLES[kind])
        wave = kind == "wave"
        self._show_row(self.waves, wave)
        self.pinned.setVisible(wave)
        self._show_row(self.angle, kind != "pulse" and not (self.is_bone and kind == "sway"))
        unit = ""
        if self.is_bone and kind == "sway":
            unit = "°"
        elif self.is_bone and kind == "pulse":
            unit = " %"
        self.amplitude.setSuffix(unit)

    def _show_row(self, field: QWidget, visible: bool) -> None:
        self.form.labelForField(field).setVisible(visible)
        field.setVisible(visible)

    def motion(self) -> Motion:
        return Motion(
            kind=str(self.kind.currentData()),
            amplitude=self.amplitude.value(),
            cycles=self.cycles.value(),
            waves=self.waves.value(),
            angle=self.angle.value(),
            pinned=self.pinned.isChecked(),
        )
