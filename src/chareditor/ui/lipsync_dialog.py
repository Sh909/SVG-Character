"""Animation ▸ Import Lip-sync dialog: phoneme → switch child table.

Each phoneme of the file gets a child of the switch group (filled in by
name, see ``core/lipsync.default_mapping``) or "keep previous mouth"; the
keys start at the chosen frame of the active animation.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.document import Group
from chareditor.core.i18n import N_, tr
from chareditor.core.lipsync import LipSync, default_mapping

KEEP = N_("(keep previous mouth)")


class LipSyncDialog(QDialog):
    def __init__(
        self,
        lipsync: LipSync,
        group: Group,
        start_frame: int,
        file_name: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Import Lip-sync"))
        self.lipsync = lipsync
        self.phonemes = lipsync.phonemes()
        # Topmost child first, as in the Layers panel.
        self.children = {c.id: c.name or c.id for c in reversed(group.children)}
        mapping = default_mapping(self.phonemes, self.children)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow(tr("File:"), QLabel(file_name))
        if lipsync.sound:
            form.addRow(tr("Sound:"), QLabel(tr("{0} (not played)").format(lipsync.sound)))
        form.addRow(tr("Switch group:"), QLabel(group.name or group.id))
        self.start = QSpinBox()
        self.start.setRange(0, 100_000)
        self.start.setValue(start_frame)
        form.addRow(tr("Start at frame:"), self.start)
        layout.addLayout(form)
        for warning in lipsync.warnings:
            layout.addWidget(QLabel(warning))

        self.table = QTableWidget(len(self.phonemes), 2)
        self.table.setHorizontalHeaderLabels([tr("Phoneme"), tr("Shows")])
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.combos: list[QComboBox] = []
        for row, phoneme in enumerate(self.phonemes):
            self.table.setCellWidget(row, 0, QLabel(phoneme))
            combo = QComboBox()
            combo.addItem(tr(KEEP), None)
            for child_id, name in self.children.items():
                combo.addItem(name, child_id)
            combo.setCurrentIndex(max(combo.findData(mapping[phoneme]), 0))
            self.table.setCellWidget(row, 1, combo)
            self.combos.append(combo)
        layout.addWidget(self.table)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(360, 420)

    def mapping(self) -> dict[str, str | None]:
        return {p: combo.currentData() for p, combo in zip(self.phonemes, self.combos, strict=True)}
