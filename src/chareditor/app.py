"""Application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from chareditor.ui.appearance import load_appearance
from chareditor.ui.icons import app_icon
from chareditor.ui.main_window import MainWindow
from chareditor.ui.theme import apply_theme

APP_USER_MODEL_ID = "chareditor.CharacterEditor"


def _use_own_taskbar_icon() -> None:
    """On Windows, group the app under its own icon instead of python.exe's."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv if argv is None else argv
    _use_own_taskbar_icon()
    app = QApplication.instance() or QApplication(args)
    app.setOrganizationName("chareditor")
    app.setApplicationName("Character Editor")
    app.setWindowIcon(app_icon())
    load_appearance(app)
    apply_theme(app)
    window = MainWindow()
    # Older macOS passes a process serial number (-psn_...) to apps started from Finder.
    if len(args) > 1 and not args[1].startswith("-psn_"):
        window.open_path(Path(args[1]))
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
