"""The look of the app: palette, fonts and style sheet, in one of eight themes.

Until one is chosen in Preferences, it is the light or dark one that the system is using.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

from chareditor.core.i18n import N_
from chareditor.ui.theme_retro import LOOKS, tinted_glyph

FONT_FAMILIES = ("SF Pro Text", "Segoe UI Variable Text", "Segoe UI", "Helvetica Neue")
FONT_POINT_SIZE = 9.5


@dataclass(frozen=True, slots=True)
class ThemeColors:
    window: str
    chrome: str  # tool bars, status bar, dock titles
    base: str  # text fields, lists
    alt_base: str
    control: str  # buttons, combo boxes
    border: str
    separator: str
    text: str
    secondary_text: str
    disabled_text: str
    accent: str
    accent_text: str
    hover: str
    pressed: str
    checked: str  # background of a checked tool button
    desk: str  # canvas area around the page
    # Under ``accent_text`` (selections, the default button, a checked box), when the accent is
    # too light for it; the accent stays for links, active icons and focus, which need it light.
    selection: str = ""

    @property
    def highlight(self) -> str:
        return self.selection or self.accent


LIGHT = ThemeColors(
    window="#ececec",
    chrome="#f6f6f6",
    base="#ffffff",
    alt_base="#f4f5f5",
    control="#ffffff",
    border="#c8c8c8",
    separator="#dcdcdc",
    text="#1d1d1f",
    secondary_text="#6e6e73",
    disabled_text="#b0b0b5",
    accent="#007aff",
    accent_text="#ffffff",
    hover="rgba(0, 0, 0, 0.06)",
    pressed="rgba(0, 0, 0, 0.12)",
    checked="rgba(0, 0, 0, 0.10)",
    desk="#d9d9de",
    selection="#0070eb",  # #007aff is too light under white text
)

DARK = ThemeColors(
    window="#1e1e1e",
    chrome="#2b2b2d",
    base="#1c1c1e",
    alt_base="#242426",
    control="#3a3a3c",
    border="#48484a",
    separator="#3a3a3c",
    text="#f5f5f7",
    secondary_text="#98989d",
    disabled_text="#5a5a5e",
    accent="#0a84ff",
    accent_text="#ffffff",
    hover="rgba(255, 255, 255, 0.07)",
    pressed="rgba(255, 255, 255, 0.14)",
    checked="rgba(255, 255, 255, 0.14)",
    desk="#141416",
    selection="#0072e5",
)


MIDNIGHT = ThemeColors(
    window="#0f1724",
    chrome="#18233a",
    base="#0f1a2e",
    alt_base="#15213a",
    control="#233352",
    border="#3a4f7a",
    separator="#263755",
    text="#e6edf7",
    secondary_text="#9db0ce",
    disabled_text="#55688c",
    accent="#38bdf8",
    accent_text="#06202e",
    hover="rgba(148, 190, 255, 0.10)",
    pressed="rgba(148, 190, 255, 0.20)",
    checked="rgba(148, 190, 255, 0.20)",
    desk="#0a111d",
)

SAND = ThemeColors(
    window="#efe7d8",
    chrome="#e6dcc8",
    base="#fbf6ea",
    alt_base="#f3ecdc",
    control="#fffaf0",
    border="#c4b596",
    separator="#d8cbb2",
    text="#33291b",
    secondary_text="#6d5e48",
    disabled_text="#ab9d85",
    accent="#a84e24",
    accent_text="#ffffff",
    hover="rgba(90, 60, 20, 0.07)",
    pressed="rgba(90, 60, 20, 0.14)",
    checked="rgba(90, 60, 20, 0.12)",
    desk="#d6cbb5",
)

WIN95 = ThemeColors(
    window="#c0c0c0",
    chrome="#c0c0c0",
    base="#ffffff",
    alt_base="#c0c0c0",
    control="#c0c0c0",
    border="#808080",
    separator="#808080",
    text="#000000",
    secondary_text="#404040",
    disabled_text="#808080",
    accent="#000080",
    accent_text="#ffffff",
    hover="rgba(0, 0, 0, 0.08)",
    pressed="rgba(0, 0, 0, 0.16)",
    checked="#dfdfdf",
    desk="#008080",
)

WINXP = ThemeColors(
    window="#ece9d8",
    chrome="#f1efe2",
    base="#ffffff",
    alt_base="#f7f6ee",
    control="#ffffff",
    border="#aca899",
    separator="#d6d2c2",
    text="#000000",
    secondary_text="#5a5a50",
    disabled_text="#aca899",
    accent="#316ac5",
    accent_text="#ffffff",
    hover="rgba(225, 165, 58, 0.25)",
    pressed="rgba(180, 127, 31, 0.35)",
    checked="#ffffff",
    desk="#7a96df",
)

WIN7 = ThemeColors(
    window="#f0f0f0",
    chrome="#e4eef8",
    base="#ffffff",
    alt_base="#f7f9fb",
    control="#ffffff",
    border="#abadb3",
    separator="#d5dfe5",
    text="#000000",
    secondary_text="#5a6470",
    disabled_text="#a0a0a0",
    accent="#2b7cd3",
    accent_text="#ffffff",
    hover="rgba(60, 127, 177, 0.18)",
    pressed="rgba(44, 98, 139, 0.28)",
    checked="rgba(132, 172, 221, 0.35)",
    desk="#b9d1ea",
    selection="#2976c8",
)


BIGSUR = ThemeColors(
    window="#f5f5f7",
    chrome="#fafafc",
    base="#ffffff",
    alt_base="#f2f2f7",
    control="#ffffff",
    border="#d1d1d6",
    separator="#e5e5ea",
    text="#1d1d1f",
    secondary_text="#6e6e73",
    disabled_text="#b0b0b5",
    accent="#007aff",
    accent_text="#ffffff",
    hover="rgba(0, 0, 0, 0.05)",
    pressed="rgba(0, 0, 0, 0.10)",
    checked="rgba(0, 122, 255, 0.16)",
    desk="#e3e3e8",
    selection="#0070eb",
)


THEMES = {
    "light": LIGHT,
    "dark": DARK,
    "midnight": MIDNIGHT,
    "sand": SAND,
    "win95": WIN95,
    "winxp": WINXP,
    "win7": WIN7,
    "bigsur": BIGSUR,
}
THEME_LABELS = {
    "light": N_("Light"),
    "dark": N_("Dark"),
    "midnight": N_("Midnight"),
    "sand": N_("Sand"),
    # Names of products: the same in every language, so they are not in the catalogs.
    "win95": "Windows 95",
    "winxp": "Windows XP",
    "win7": "Windows 7",
    "bigsur": "macOS Big Sur",
}

_chosen: str | None = None  # None: as the system


def is_dark() -> bool:
    return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark


def set_theme(key: str | None) -> None:
    """Use one of ``THEMES``, or None to go by the system."""
    global _chosen
    _chosen = key if key in THEMES else None


def current_theme() -> str:
    if _chosen is not None:
        return _chosen
    return "dark" if is_dark() else "light"


def colors() -> ThemeColors:
    return THEMES[current_theme()]


def _font() -> QFont:
    look = LOOKS.get(current_theme())
    available = set(QFontDatabase.families())
    families = look.fonts if look else FONT_FAMILIES
    family = next((f for f in families if f in available), "")
    font = QFont(family) if family else QFont()
    font.setPointSizeF(look.point_size if look else FONT_POINT_SIZE)
    return font


def build_palette(c: ThemeColors) -> QPalette:
    p = QPalette()
    role, group = QPalette.ColorRole, QPalette.ColorGroup
    p.setColor(role.Window, QColor(c.window))
    p.setColor(role.WindowText, QColor(c.text))
    p.setColor(role.Base, QColor(c.base))
    p.setColor(role.AlternateBase, QColor(c.alt_base))
    p.setColor(role.Button, QColor(c.control))
    p.setColor(role.ButtonText, QColor(c.text))
    p.setColor(role.Text, QColor(c.text))
    p.setColor(role.PlaceholderText, QColor(c.secondary_text))
    p.setColor(role.ToolTipBase, QColor(c.chrome))
    p.setColor(role.ToolTipText, QColor(c.text))
    p.setColor(role.Highlight, QColor(c.highlight))
    p.setColor(role.HighlightedText, QColor(c.accent_text))
    p.setColor(role.Link, QColor(c.accent))
    p.setColor(role.Accent, QColor(c.accent))
    p.setColor(role.Mid, QColor(c.border))
    p.setColor(role.Midlight, QColor(c.separator))
    p.setColor(role.Dark, QColor(c.border))
    p.setColor(role.Light, QColor(c.chrome))
    for r in (role.WindowText, role.Text, role.ButtonText):
        p.setColor(group.Disabled, r, QColor(c.disabled_text))
    return p


def build_style_sheet(c: ThemeColors, key: str | None = None) -> str:
    """The common sheet and, painted over it, the shape of the controls of the look ``key``."""
    look = LOOKS.get(key) if key else None
    return _common_sheet(c) + (look.sheet(c) if look else "")


def _common_sheet(c: ThemeColors) -> str:
    return f"""
QMainWindow, QDialog {{ background: {c.window}; }}
QMainWindow::separator {{ background: {c.separator}; width: 5px; height: 5px; }}
QMainWindow::separator:hover {{ background: {c.accent}; }}

QToolBar {{
    background: {c.chrome}; border: none; spacing: 2px; padding: 3px;
}}
QToolBar#commands_bar, QToolBar#tool_controls {{ border-bottom: 1px solid {c.separator}; }}
QToolBar#toolbox {{ border-right: 1px solid {c.separator}; padding: 4px; }}
QToolBar::separator {{ background: {c.separator}; width: 1px; height: 1px; margin: 4px; }}
QToolButton {{
    background: transparent; border: none; border-radius: 6px; padding: 4px; color: {c.text};
}}
QToolButton:hover {{ background: {c.hover}; }}
QToolButton:pressed {{ background: {c.pressed}; }}
QToolButton:checked {{ background: {c.checked}; }}
QToolButton:disabled {{ color: {c.disabled_text}; }}
QToolButton::menu-indicator {{ image: none; width: 0; }}
QToolButton[popupMode="1"] {{ padding-right: 20px; }}
QToolButton::menu-button {{ width: 16px; border: none; }}

QMenuBar {{ background: {c.chrome}; border-bottom: 1px solid {c.separator}; padding: 1px 4px; }}
QMenuBar::item {{ background: transparent; padding: 3px 9px; border-radius: 5px; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{ background: {c.pressed}; }}
QMenu {{
    background: {c.chrome}; border: 1px solid {c.border}; border-radius: 8px; padding: 5px;
}}
QMenu::item {{ padding: 4px 22px 4px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: {c.highlight}; color: {c.accent_text}; }}
QMenu::item:disabled {{ color: {c.disabled_text}; background: transparent; }}
QMenu::separator {{ height: 1px; background: {c.separator}; margin: 5px 8px; }}
QMenu::indicator {{ width: 14px; height: 14px; left: 4px; }}

QStatusBar {{ background: {c.chrome}; border-top: 1px solid {c.separator}; }}
QStatusBar::item {{ border: none; }}
QStatusBar QLabel {{ color: {c.secondary_text}; padding: 0 4px; }}

QDockWidget {{ color: {c.secondary_text}; }}
QDockWidget::title {{
    background: {c.chrome}; padding: 5px 8px; border-bottom: 1px solid {c.separator};
}}
QTabBar::tab {{
    background: transparent; color: {c.secondary_text}; padding: 4px 10px; margin: 3px 1px;
    border-radius: 5px;
}}
QTabBar::tab:selected {{ background: {c.control}; color: {c.text}; border: 1px solid {c.border}; }}
QTabBar::tab:hover:!selected {{ background: {c.hover}; }}
QTabWidget::pane {{ border: none; }}

QGroupBox {{
    border: 1px solid {c.separator}; border-radius: 8px; margin-top: 14px; padding: 8px 6px 6px;
    background: {c.alt_base};
}}
QGroupBox::title {{
    subcontrol-origin: margin; left: 8px; padding: 0 2px; color: {c.secondary_text};
    font-weight: 600;
}}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {c.control}; border: 1px solid {c.border}; border-radius: 5px;
    padding: 2px 5px; min-height: 18px; selection-background-color: {c.highlight};
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 2px solid {c.accent}; padding: 1px 4px;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {{ width: 14px; border: none; }}
QComboBox::drop-down {{ border: none; width: 16px; }}
QComboBox::down-arrow {{ image: {tinted_glyph("arrow-down", c.secondary_text)}; width: 8px;
    height: 8px; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: {tinted_glyph("arrow-up", c.secondary_text)}; width: 7px; height: 7px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: {tinted_glyph("arrow-down", c.secondary_text)}; width: 7px; height: 7px; }}
QComboBox QAbstractItemView {{
    background: {c.chrome}; border: 1px solid {c.border}; border-radius: 6px;
    selection-background-color: {c.highlight}; selection-color: {c.accent_text};
}}
QPushButton {{
    background: {c.control}; border: 1px solid {c.border}; border-radius: 6px;
    padding: 3px 12px; min-height: 18px;
}}
QPushButton:hover {{ border-color: {c.secondary_text}; }}
QPushButton:pressed {{ background: {c.pressed}; }}
QPushButton:checked {{ background: {c.checked}; border-color: {c.accent}; }}
QPushButton:default {{ background: {c.highlight}; color: {c.accent_text}; border: none; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 12px; height: 12px; border: 1px solid {c.secondary_text}; border-radius: 4px;
    background: {c.control};
}}
QRadioButton::indicator {{ border-radius: 7px; }}
QCheckBox::indicator:checked {{
    background: {c.highlight}; border-color: {c.highlight};
    image: {tinted_glyph("check", c.accent_text)};
}}
QRadioButton::indicator:checked {{
    background: {c.highlight}; border-color: {c.highlight};
    image: {tinted_glyph("dot", c.accent_text)};
}}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{
    border-color: {c.disabled_text}; background: {c.window};
}}

QTreeView, QListView, QTableView {{
    background: {c.base}; border: none; alternate-background-color: {c.alt_base};
    selection-background-color: {c.highlight}; selection-color: {c.accent_text};
}}
QHeaderView::section {{
    background: {c.chrome}; border: none; border-bottom: 1px solid {c.separator}; padding: 3px;
}}
QScrollArea {{ border: none; background: transparent; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle {{ background: {c.pressed}; border-radius: 3px; min-height: 24px;
    min-width: 24px; }}
QScrollBar::handle:hover {{ background: {c.secondary_text}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{
    background: {c.chrome}; color: {c.text}; border: 1px solid {c.border}; border-radius: 5px;
    padding: 3px 6px;
}}
"""


def apply_theme(app: QApplication) -> None:
    """Apply the theme now and again whenever the system scheme changes."""
    app.setStyle("Fusion")
    _apply_colors(app)
    hints = QGuiApplication.styleHints()
    if not getattr(app, "_chareditor_theme_connected", False):
        hints.colorSchemeChanged.connect(lambda _scheme: _apply_colors(app))
        app._chareditor_theme_connected = True  # type: ignore[attr-defined]


def _apply_colors(app: QApplication) -> None:
    c = colors()
    app.setFont(_font())
    app.setPalette(build_palette(c))
    app.setStyleSheet(build_style_sheet(c, current_theme()))


def refresh(app: QApplication) -> None:
    """Show the current theme everywhere. Icons and custom painting read it when they paint."""
    _apply_colors(app)
    for widget in app.allWidgets():
        widget.update()
