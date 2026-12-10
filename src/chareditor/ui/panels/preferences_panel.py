"""Preferences dialog (docked), opened with Edit ▸ Preferences (Ctrl+Shift+P).

Only settings that matter for making game assets (see ``ui/preferences.py``);
changes apply at once and are saved for the next session.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.i18n import LANGUAGES, N_, current_language, load_catalog, tr
from chareditor.core.session import Session
from chareditor.ui import theme
from chareditor.ui.appearance import choose_theme, save_language, saved_language
from chareditor.ui.preferences import (
    PREFERENCES,
    Preference,
    reset_preferences,
    save_preferences,
)


class PreferencesPanel(QWidget):
    # Emitted after a preference changed (other widgets showing it refresh).
    changed = Signal()
    # The user chose another language and wants to start again now.
    restart_requested = Signal()

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self._syncing = False
        self.spins: dict[str, QDoubleSpinBox] = {}
        self.checks: dict[str, QCheckBox] = {}
        layout = QVBoxLayout(self)
        layout.addWidget(self._appearance_box())
        forms: dict[str, QFormLayout] = {}
        for pref in PREFERENCES:
            if pref.section not in forms:
                box = QGroupBox(tr(pref.section))
                forms[pref.section] = QFormLayout(box)
                layout.addWidget(box)
            if pref.is_bool:
                check = QCheckBox(tr(pref.label))
                check.setToolTip(tr(pref.tooltip))
                check.toggled.connect(lambda on, p=pref: self._on_value(p, on))
                forms[pref.section].addRow(check)
                self.checks[pref.attr] = check
                continue
            spin = self._spin(pref)
            forms[pref.section].addRow(tr(pref.label), spin)
            self.spins[pref.attr] = spin
        reset = QPushButton(tr("Reset to defaults"))
        reset.clicked.connect(self.reset)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(reset)
        layout.addLayout(row)
        layout.addStretch(1)
        self.refresh()

    def _appearance_box(self) -> QGroupBox:
        box = QGroupBox(tr("Appearance"))
        form = QFormLayout(box)
        self.theme = QComboBox()
        for key, label in theme.THEME_LABELS.items():
            self.theme.addItem(tr(label), key)
        self.theme.setCurrentIndex(self.theme.findData(theme.current_theme()))
        self.theme.setToolTip(tr("The colours of the whole window"))
        self.theme.activated.connect(self._on_theme)
        form.addRow(tr("Theme"), self.theme)
        self.language = QComboBox()
        for code, name in LANGUAGES.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(self.language.findData(current_language()))
        self.language.setToolTip(tr("The language of the menus, panels and documentation"))
        self.language.activated.connect(self._on_language)
        form.addRow(tr("Language"), self.language)
        return box

    def _on_theme(self) -> None:
        app = QApplication.instance()
        assert isinstance(app, QApplication)
        choose_theme(app, str(self.theme.currentData()))

    def _on_language(self) -> None:
        """Every widget is built with its text, so another language needs a new start. The
        question goes in the language chosen, which is the one its reader can read."""
        code = str(self.language.currentData())
        if code == saved_language():
            return
        save_language(code)
        catalog = load_catalog(code)
        ask = N_("The language changes when the app starts again. Restart now?")
        answer = QMessageBox.question(
            self,
            catalog.get("Language", "Language"),
            catalog.get(ask, ask),
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.restart_requested.emit()

    def _spin(self, pref: Preference) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(pref.minimum, pref.maximum)
        spin.setDecimals(pref.decimals)
        spin.setSingleStep(pref.step)
        spin.setSuffix(pref.suffix)
        spin.setToolTip(tr(pref.tooltip))
        spin.setKeyboardTracking(False)
        spin.valueChanged.connect(lambda v, p=pref: self._on_value(p, v))
        return spin

    def _on_value(self, pref: Preference, value: float | bool) -> None:
        if self._syncing:
            return
        pref.set(self.session.settings, value)
        save_preferences(self.session.settings)
        self.changed.emit()

    def refresh(self) -> None:
        """Show the current values (tool controls may have changed some)."""
        self._syncing = True
        try:
            for pref in PREFERENCES:
                value = pref.get(self.session.settings)
                if pref.is_bool:
                    self.checks[pref.attr].setChecked(bool(value))
                else:
                    self.spins[pref.attr].setValue(float(value))
        finally:
            self._syncing = False

    def reset(self) -> None:
        reset_preferences(self.session.settings)
        save_preferences(self.session.settings)
        self.refresh()
        self.changed.emit()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.refresh()
