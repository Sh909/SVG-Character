"""Text and Font dialog (docked), modelled on Inkscape's (Ctrl+Shift+T).

Font family, size, bold / italic, alignment, line and letter spacing, and a
box to edit the text of the selected text. "Apply" sets them on the selected
texts; "Set as default" makes them the font of new texts. With no text
selected the fields show the defaults.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFontComboBox,
    QFormLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.elements import Text
from chareditor.core.i18n import N_, tr
from chareditor.core.session import Session
from chareditor.core.text import BOLD_WEIGHT, NORMAL_WEIGHT, TextAnchor
from chareditor.render.qt_text import family_font

ALIGNMENTS = (N_("Left"), N_("Center"), N_("Right"))  # in TextAnchor order


def _spin(minimum: float, maximum: float, step: float) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(minimum, maximum)
    box.setDecimals(2)
    box.setSingleStep(step)
    box.setKeyboardTracking(False)
    return box


class TextPanel(QWidget):
    # Emitted after "Set as default" (the tool controls show the new font).
    defaults_changed = Signal()

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self.family = QFontComboBox()
        self.font_size = _spin(0.5, 10_000.0, 1.0)
        self.bold = QCheckBox(tr("Bold"))
        self.italic = QCheckBox(tr("Italic"))
        self.anchor = QComboBox()
        self.anchor.addItems([tr(a) for a in ALIGNMENTS])
        self.line_height = _spin(0.0, 100.0, 0.05)
        self.letter_spacing = _spin(-1000.0, 1000.0, 0.5)
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText(tr("Text of the selected text object"))

        form = QFormLayout()
        form.addRow(tr("Font"), self.family)
        form.addRow(tr("Size"), self.font_size)
        styles = QHBoxLayout()
        styles.addWidget(self.bold)
        styles.addWidget(self.italic)
        styles.addStretch(1)
        form.addRow(tr("Style"), styles)
        form.addRow(tr("Alignment"), self.anchor)
        form.addRow(tr("Line spacing"), self.line_height)
        form.addRow(tr("Letter spacing"), self.letter_spacing)
        self.apply_button = QPushButton(tr("Apply"))
        self.apply_button.clicked.connect(self.apply)
        default = QPushButton(tr("Set as default"))
        default.clicked.connect(self.set_as_default)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(default)
        buttons.addWidget(self.apply_button)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.text, 1)
        layout.addLayout(buttons)

        session.selection.changed.connect(lambda _ids: self.sync())
        session.document.changed.connect(self._on_document_changed)
        session.document_replaced.connect(
            lambda doc: doc.changed.connect(self._on_document_changed)
        )
        self.sync()

    def _on_document_changed(self, _change: object) -> None:
        # Typing on the canvas changes the text; keep what the user is typing here.
        focus = QApplication.focusWidget()
        if focus is None or not self.isAncestorOf(focus):
            self.sync()

    def selected_texts(self) -> list[Text]:
        return [n for n in self.session.selection.nodes() if isinstance(n, Text)]

    def values(self) -> dict[str, Any]:
        """Text properties shown in the fields (without the content)."""
        return {
            "font_family": self.family.currentFont().family(),
            "font_size": self.font_size.value(),
            "font_weight": BOLD_WEIGHT if self.bold.isChecked() else NORMAL_WEIGHT,
            "italic": self.italic.isChecked(),
            "anchor": list(TextAnchor)[self.anchor.currentIndex()],
            "line_height": self.line_height.value(),
            "letter_spacing": self.letter_spacing.value(),
        }

    def sync(self) -> None:
        """Show the first selected text, or the defaults for new texts."""
        texts = self.selected_texts()
        if texts:
            t = texts[0]
            family, size, bold_on, italic = (
                t.font_family, t.font_size, t.font_weight >= BOLD_WEIGHT, t.italic,
            )  # fmt: skip
            anchor, line_height, spacing = t.anchor, t.line_height, t.letter_spacing
        else:
            s = self.session.settings.shapes
            family, size, bold_on, italic = (
                s.text_font_family, s.text_font_size, s.text_bold, s.text_italic,
            )  # fmt: skip
            anchor, line_height, spacing = s.text_anchor, s.text_line_height, s.text_letter_spacing
        self.family.setCurrentFont(family_font(family))
        self.font_size.setValue(size)
        self.bold.setChecked(bold_on)
        self.italic.setChecked(italic)
        self.anchor.setCurrentIndex(list(TextAnchor).index(anchor))
        self.line_height.setValue(line_height)
        self.letter_spacing.setValue(spacing)
        # The content box edits a single text.
        self.text.setEnabled(len(texts) == 1)
        self.text.setPlainText(texts[0].text if len(texts) == 1 else "")
        self.apply_button.setEnabled(bool(texts))

    def apply(self) -> None:
        texts = self.selected_texts()
        values = self.values()
        cmds: list[Command] = []
        for t in texts:
            changes = dict(values)
            if len(texts) == 1 and self.text.toPlainText().strip():
                changes["text"] = self.text.toPlainText()
            cmds.append(SetProperties(t.id, changes, "Text and font"))
        if cmds:
            self.session.execute(CompoundCommand(cmds, "Text and font"))

    def set_as_default(self) -> None:
        v = self.values()
        s = self.session.settings.shapes
        s.text_font_family = v["font_family"]
        s.text_font_size = v["font_size"]
        s.text_bold = v["font_weight"] >= BOLD_WEIGHT
        s.text_italic = v["italic"]
        s.text_anchor = v["anchor"]
        s.text_line_height = v["line_height"]
        s.text_letter_spacing = v["letter_spacing"]
        self.defaults_changed.emit()
