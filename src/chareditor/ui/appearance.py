"""Theme and language: saved with QSettings, applied when the app starts."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QProcess, QSettings, QTranslator
from PySide6.QtWidgets import QApplication

from chareditor.core.i18n import DEFAULT_LANGUAGE, LANGUAGES, current_language, set_language
from chareditor.ui import theme

THEME_KEY = "appearance/theme"
LANGUAGE_KEY = "appearance/language"
# Qt's own texts (Yes, No, Cancel, the file and colour dialogs), under the names it uses.
_QT_NAMES = {"pt": "pt_BR"}

_qt_translator: QTranslator | None = None


def saved_language() -> str:
    code = str(QSettings().value(LANGUAGE_KEY, DEFAULT_LANGUAGE))
    return code if code in LANGUAGES else DEFAULT_LANGUAGE


def save_language(code: str) -> None:
    QSettings().setValue(LANGUAGE_KEY, code)


def choose_theme(app: QApplication, key: str) -> None:
    """Use a theme now and from now on."""
    QSettings().setValue(THEME_KEY, key)
    theme.set_theme(key)
    theme.refresh(app)


def _install_qt_translation(app: QApplication) -> None:
    """Qt ships some languages and not others; those it lacks stay in English."""
    global _qt_translator
    if _qt_translator is not None:
        app.removeTranslator(_qt_translator)
        _qt_translator = None
    code = current_language()
    if code == DEFAULT_LANGUAGE:
        return
    translator = QTranslator(app)
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(f"qtbase_{_QT_NAMES.get(code, code)}", folder):
        app.installTranslator(translator)
        _qt_translator = translator


def load_appearance(app: QApplication) -> None:
    """Apply what was saved. It goes before building the window, which reads the language."""
    saved = QSettings().value(THEME_KEY)
    theme.set_theme(str(saved) if saved else None)
    set_language(saved_language())
    _install_qt_translation(app)


def relaunch(project: Path | None = None) -> bool:
    """Start the app again, to take up another language, with the project that was open."""
    # A packaged build (PyInstaller) is its own executable; from source it is python -m.
    frozen = getattr(sys, "frozen", False)
    arguments = [] if frozen else ["-m", "chareditor"]
    if frozen:
        # A one-file build unpacks itself into a temporary folder that this process deletes on
        # exit: the new instance must unpack its own copy instead of reusing this one.
        os.environ["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    if project is not None:
        arguments.append(str(project))
    return QProcess.startDetached(sys.executable, arguments)
