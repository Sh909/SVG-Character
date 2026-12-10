"""Ways to close and float docks.

Tabbed docks need no title bar: their tab names them and carries a close button. A
dock alone in its area, or floating, has no tab, so it gets a small title bar. Qt's
own buttons are not used because the style sheet cannot tint their icons, which
leaves them invisible in the dark theme.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QTabBar,
    QToolButton,
    QWidget,
)

from chareditor.core.i18n import tr

CLOSE_GLYPH = "×"  # noqa: RUF001
FLOAT_GLYPH = "⧉"


def _button(parent: QWidget, glyph: str, tip: str) -> QToolButton:
    button = QToolButton(parent)
    button.setText(glyph)
    button.setToolTip(tip)
    button.setAutoRaise(True)
    button.setFixedSize(18, 18)
    button.setStyleSheet("QToolButton { padding: 0; }")
    return button


class DockTitleBar(QWidget):
    """The dock's name, and buttons to float and close it."""

    def __init__(self, dock: QDockWidget) -> None:
        super().__init__(dock)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)  # the themes paint it
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 2, 4, 2)
        layout.setSpacing(2)
        self.title = QLabel(dock.windowTitle(), self)
        layout.addWidget(self.title, 1)
        self.float_button = _button(self, FLOAT_GLYPH, tr("Float or dock this panel"))
        self.float_button.clicked.connect(lambda: dock.setFloating(not dock.isFloating()))
        layout.addWidget(self.float_button)
        self.close_button = _button(self, CLOSE_GLYPH, tr("Close this panel"))
        self.close_button.clicked.connect(dock.close)
        layout.addWidget(self.close_button)


def _close_tab(window: QMainWindow, bar: QTabBar, button: QToolButton) -> None:
    """Close the dock of the tab that holds ``button``. Qt reuses tab bars and tabs when
    docks change, so the tab is found at the moment of the click."""
    index = bar.tabAt(button.geometry().center())
    title = bar.tabText(index)
    for dock in window.findChildren(QDockWidget):
        if dock.windowTitle() == title and not dock.isHidden():
            dock.close()
            return


def update_dock_chrome(window: QMainWindow, docks: list[QDockWidget]) -> None:
    """Give ``docks`` a title bar or nothing, and every tab its full title and close button."""
    for dock in docks:
        tabbed = any(not d.isHidden() for d in window.tabifiedDockWidgets(dock))
        wanted_bar = dock.isFloating() or not tabbed
        current = dock.titleBarWidget()
        if wanted_bar and not isinstance(current, DockTitleBar):
            dock.setTitleBarWidget(DockTitleBar(dock))
        elif not wanted_bar and isinstance(current, DockTitleBar):
            dock.setTitleBarWidget(QWidget())
    # Only the window's own bars: panels have tabs of their own that must not close.
    for bar in window.findChildren(QTabBar, options=Qt.FindChildOption.FindDirectChildrenOnly):
        bar.setElideMode(Qt.TextElideMode.ElideNone)
        for index in range(bar.count()):
            if bar.tabButton(index, QTabBar.ButtonPosition.RightSide) is None:
                button = _button(bar, CLOSE_GLYPH, tr("Close this panel"))
                button.clicked.connect(lambda _=False, b=bar, c=button: _close_tab(window, b, c))
                bar.setTabButton(index, QTabBar.ButtonPosition.RightSide, button)
