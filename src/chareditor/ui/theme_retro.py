"""The looks of other desktops: their colours, fonts and the shape of their controls.

Each is original style sheet work in the manner of that desktop, painted over the common sheet in
``theme.py``. No artwork of those systems is used: the few glyphs are our own, in
``resources/theme``.
"""

from __future__ import annotations

import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from chareditor.ui.theme import ThemeColors

GLYPHS = Path(__file__).parent / "resources" / "theme"


TINTED = Path(tempfile.gettempdir()) / "chareditor-glyphs"


def _glyph(name: str) -> str:
    return f'url("{(GLYPHS / f"{name}.svg").as_posix()}")'


def tinted_glyph(name: str, color: str) -> str:
    """A glyph in another colour, for a style sheet. Style sheets only read images from files, so
    the copy goes to a folder in the temporary directory and is written only once."""
    target = TINTED / color.lstrip("#") / f"{name}.svg"
    if not target.exists():
        svg = (GLYPHS / f"{name}.svg").read_text(encoding="utf-8")
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(svg.replace("#000", color), encoding="utf-8")
        except OSError:
            return _glyph(name)  # black arrows are better than none
    return f'url("{target.as_posix()}")'


def _arrows() -> str:
    """Combo boxes, spin boxes and scroll bars show arrows in these looks."""
    return f"""
QComboBox::down-arrow {{ image: {_glyph("arrow-down")}; width: 8px; height: 8px; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: {_glyph("arrow-up")}; width: 7px;
    height: 7px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: {_glyph("arrow-down")}; width: 7px;
    height: 7px; }}
QScrollBar::up-arrow:vertical {{ image: {_glyph("arrow-up")}; width: 8px; height: 8px; }}
QScrollBar::down-arrow:vertical {{ image: {_glyph("arrow-down")}; width: 8px; height: 8px; }}
QScrollBar::left-arrow:horizontal {{ image: {_glyph("arrow-left")}; width: 8px; height: 8px; }}
QScrollBar::right-arrow:horizontal {{ image: {_glyph("arrow-right")}; width: 8px; height: 8px; }}
"""


def _scroll_bars(size: int, track: str, handle: str, button: str) -> str:
    """Scroll bars with a button at each end."""
    return f"""
QScrollBar:vertical {{ background: {track}; width: {size}px; margin: {size}px 0; }}
QScrollBar:horizontal {{ background: {track}; height: {size}px; margin: 0 {size}px; }}
QScrollBar::handle, QScrollBar::handle:hover {{ {handle} }}
QScrollBar::add-line:vertical {{ {button} height: {size}px; width: {size}px;
    subcontrol-position: bottom; subcontrol-origin: margin; }}
QScrollBar::sub-line:vertical {{ {button} height: {size}px; width: {size}px;
    subcontrol-position: top; subcontrol-origin: margin; }}
QScrollBar::add-line:horizontal {{ {button} width: {size}px; height: {size}px;
    subcontrol-position: right; subcontrol-origin: margin; }}
QScrollBar::sub-line:horizontal {{ {button} width: {size}px; height: {size}px;
    subcontrol-position: left; subcontrol-origin: margin; }}
"""


def _spin_buttons(button: str) -> str:
    return f"""
QSpinBox::up-button, QDoubleSpinBox::up-button {{ {button} width: 14px;
    subcontrol-origin: border; subcontrol-position: top right; }}
QSpinBox::down-button, QDoubleSpinBox::down-button {{ {button} width: 14px;
    subcontrol-origin: border; subcontrol-position: bottom right; }}
"""


# --- Windows 95: grey, square, two-tone bevels ---------------------------------------------------

_RAISED = "border: 2px solid; border-color: #ffffff #404040 #404040 #ffffff; border-radius: 0;"
_SUNKEN = "border: 2px solid; border-color: #808080 #ffffff #ffffff #808080; border-radius: 0;"


def _win95(c: ThemeColors) -> str:
    bevel_button = f"background: {c.control}; {_RAISED}"
    return (
        _arrows()
        + _scroll_bars(
            16, "#dfdfdf", f"{bevel_button} min-height: 20px; min-width: 20px;", bevel_button
        )
        + _spin_buttons(bevel_button)
        + f"""
QMainWindow::separator {{ background: {c.window}; }}
QMainWindow::separator:hover {{ background: {c.window}; }}
QToolBar {{ background: {c.window}; }}
QToolBar#commands_bar, QToolBar#tool_controls {{ border-bottom: 1px solid #808080; }}
QToolBar#toolbox {{ border-right: 1px solid #808080; }}
QToolBar::separator {{ background: #808080; }}
QToolButton {{ border-radius: 0; border: 2px solid transparent; padding: 2px; }}
QToolButton:hover {{ background: transparent; {_RAISED} }}
QToolButton:pressed {{ background: transparent; {_SUNKEN} }}
QToolButton:checked {{ background: #dfdfdf; {_SUNKEN} }}
QMenuBar {{ background: {c.window}; border-bottom: none; }}
QMenuBar::item {{ border-radius: 0; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{ background: {c.highlight};
    color: {c.accent_text}; }}
QMenu {{ background: {c.window}; {_RAISED} padding: 2px; }}
QMenu::item {{ border-radius: 0; }}
QMenu::separator {{ background: #808080; margin: 3px 2px; }}
QStatusBar {{ background: {c.window}; }}
QStatusBar QLabel {{ color: {c.text}; }}
QDockWidget::title {{ background: {c.highlight}; color: {c.accent_text}; }}
DockTitleBar {{ background: {c.highlight}; }}
DockTitleBar QLabel {{ color: {c.accent_text}; font-weight: bold; }}
DockTitleBar QToolButton {{ background: {c.control}; color: {c.text}; {_RAISED} }}
QTabBar::tab {{ background: {c.window}; color: {c.text}; margin: 2px 0 0 0; padding: 3px 9px;
    border: 2px solid; border-color: #ffffff #404040 {c.window} #ffffff; border-radius: 0; }}
QTabBar::tab:selected {{ background: {c.window}; color: {c.text}; margin-top: 0;
    border: 2px solid; border-color: #ffffff #404040 {c.window} #ffffff; }}
QTabBar::tab:hover:!selected {{ background: {c.window}; }}
QGroupBox {{ border: 1px solid #808080; border-radius: 0; background: {c.window}; }}
QGroupBox::title {{ color: {c.text}; font-weight: normal; }}
QLineEdit, QSpinBox, QDoubleSpinBox {{ background: {c.base}; {_SUNKEN} padding: 1px 3px; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ {_SUNKEN} padding: 1px 3px; }}
QComboBox, QComboBox:focus {{ background: {c.base}; {_SUNKEN} padding: 1px 3px; }}
QComboBox::drop-down {{ {bevel_button} width: 14px; subcontrol-origin: padding;
    subcontrol-position: center right; }}
QComboBox QAbstractItemView {{ background: {c.base}; border: 1px solid #000000;
    border-radius: 0; }}
QPushButton {{ {bevel_button} padding: 2px 12px; }}
QPushButton:hover {{ border-color: #ffffff #404040 #404040 #ffffff; }}
QPushButton:pressed, QPushButton:checked {{ background: {c.control}; {_SUNKEN} }}
QPushButton:checked {{ background: #dfdfdf; }}
QPushButton:default {{ background: {c.control}; color: {c.text}; border: 2px solid #000000; }}
QCheckBox::indicator, QRadioButton::indicator {{ background: {c.base}; {_SUNKEN} width: 10px;
    height: 10px; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked,
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{ background: {c.base};
    border-color: #808080 #ffffff #ffffff #808080; }}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{ background: {c.window}; }}
QCheckBox::indicator:checked {{ image: {_glyph("check")}; }}
QRadioButton::indicator:checked {{ image: {_glyph("dot")}; }}
QTreeView, QListView, QTableView {{ border: none; }}
QHeaderView::section {{ background: {c.window}; {_RAISED} }}
QToolTip {{ background: #ffffe1; color: #000000; border: 1px solid #000000; border-radius: 0; }}
"""
    )


# --- Windows XP: warm beige, rounded blue glossy parts --------------------------------------------

_XP_BLUE = (
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2f8cf2, stop:0.12 #0a5fe0,"
    " stop:0.9 #0453d6, stop:1 #0343b0);"
)
_XP_BAR = "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fbfaf5, stop:1 #e3dfcd);"
_XP_BUTTON = "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 #e6e3d6);"
_XP_SCROLL = (
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e4ecfd, stop:1 #bdd0f7);"
    " border: 1px solid #8ca8e6; border-radius: 2px;"
)


def _winxp(c: ThemeColors) -> str:
    return (
        _arrows()
        + _scroll_bars(
            16, "#f4f3ec", f"{_XP_SCROLL} min-height: 20px; min-width: 20px;", _XP_SCROLL
        )
        + _spin_buttons(_XP_SCROLL)
        + f"""
QMainWindow::separator {{ background: {c.window}; }}
QToolBar {{ {_XP_BAR} }}
QToolBar#toolbox {{ background: {c.window}; }}
QToolButton {{ border-radius: 3px; border: 1px solid transparent; padding: 3px; }}
QToolButton:hover {{ background: #fdf4d8; border: 1px solid #e1a53a; }}
QToolButton:pressed {{ background: #f5dfa8; border: 1px solid #b47f1f; }}
QToolButton:checked {{ background: #ffffff; border: 1px solid #7f9db9; }}
QMenuBar {{ background: {c.window}; border-bottom: 1px solid #aca899; }}
QMenuBar::item {{ border-radius: 0; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{ background: {c.highlight};
    color: {c.accent_text}; }}
QMenu {{ background: #ffffff; border: 1px solid #aca899; border-radius: 0; padding: 2px; }}
QMenu::item {{ border-radius: 0; }}
QMenu::separator {{ background: #aca899; }}
QStatusBar {{ background: {c.window}; border-top: 1px solid #aca899; }}
QDockWidget::title {{ {_XP_BLUE} color: #ffffff; }}
DockTitleBar {{ {_XP_BLUE} }}
DockTitleBar QLabel {{ color: #ffffff; font-weight: bold; }}
DockTitleBar QToolButton {{ background: transparent; color: #ffffff;
    border: 1px solid #ffffff; border-radius: 3px; }}
QTabBar::tab {{ background: #f0eee2; color: {c.text}; margin: 2px 0 0 1px; padding: 3px 9px;
    border: 1px solid #919b9c; border-bottom: none; border-radius: 0;
    border-top-left-radius: 3px; border-top-right-radius: 3px; }}
QTabBar::tab:selected {{ background: #ffffff; color: {c.text}; margin-top: 0;
    border: 1px solid #919b9c; border-top: 2px solid #e68b2c; border-bottom: none; }}
QTabBar::tab:hover:!selected {{ background: #ffffff; border-top: 2px solid #ffc73c; }}
QGroupBox {{ border: 1px solid #d0d0bf; border-radius: 4px; background: {c.window}; }}
QGroupBox::title {{ color: #0046d5; font-weight: normal; }}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{ background: #ffffff;
    border: 1px solid #7f9db9; border-radius: 0; padding: 2px 4px; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1px solid {c.accent}; padding: 2px 4px; }}
QComboBox::drop-down {{ {_XP_SCROLL} width: 15px; subcontrol-origin: padding;
    subcontrol-position: center right; }}
QComboBox QAbstractItemView {{ background: #ffffff; border: 1px solid #000000;
    border-radius: 0; }}
QPushButton {{ {_XP_BUTTON} border: 1px solid #003c74; border-radius: 3px; padding: 3px 12px; }}
QPushButton:hover {{ border: 1px solid #e1a53a; }}
QPushButton:pressed {{ background: #e3dfcd; border: 1px solid #003c74; }}
QPushButton:checked {{ background: #e3dfcd; border: 2px solid #316ac5; padding: 2px 11px; }}
QPushButton:default {{ {_XP_BUTTON} color: {c.text}; border: 2px solid #9db7e6;
    padding: 2px 11px; }}
QHeaderView::section {{ background: {c.window}; border-bottom: 2px solid #d6d2c2; }}
QToolTip {{ background: #ffffe1; color: #000000; border: 1px solid #000000; border-radius: 0; }}
"""
    )


# --- Windows 7: cool glass bars, soft blue highlights ---------------------------------------------

_W7_GLASS = (
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f7fbff, stop:0.5 #e4eef8,"
    " stop:0.51 #d6e4f2, stop:1 #dce9f6);"
)
_W7_BUTTON = (
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f6f6f6, stop:0.5 #ebebeb,"
    " stop:0.51 #dddddd, stop:1 #cfcfcf);"
)
_W7_HOT = (
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #eaf6fd, stop:0.5 #d9f0fc,"
    " stop:0.51 #bee6fd, stop:1 #a7d9f5);"
)
_W7_SELECTED = (
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f1f7fe, stop:1 #cfe4fb);"
    " border: 1px solid #84acdd;"
)
_W7_SCROLL = (
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f5f5f5, stop:1 #d9d9d9);"
    " border: 1px solid #979797; border-radius: 2px;"
)


def _win7(c: ThemeColors) -> str:
    return (
        _arrows()
        + _scroll_bars(
            17, "#f0f0f0", f"{_W7_SCROLL} min-height: 20px; min-width: 20px;", _W7_SCROLL
        )
        + _spin_buttons(_W7_SCROLL)
        + f"""
QMainWindow::separator {{ background: {c.window}; }}
QToolBar {{ {_W7_GLASS} }}
QToolBar#toolbox {{ background: #e9f0f8; }}
QToolButton {{ border-radius: 3px; border: 1px solid transparent; padding: 3px; }}
QToolButton:hover {{ {_W7_HOT} border: 1px solid #3c7fb1; }}
QToolButton:pressed {{ background: #c2e4f6; border: 1px solid #2c628b; }}
QToolButton:checked {{ {_W7_SELECTED} }}
QMenuBar {{ {_W7_GLASS} border-bottom: 1px solid #b6bcc6; }}
QMenuBar::item {{ border-radius: 3px; border: 1px solid transparent; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{ {_W7_SELECTED} color: {c.text}; }}
QMenu {{ background: #f5f5f5; border: 1px solid #979797; border-radius: 0; padding: 2px; }}
QMenu::item {{ border: 1px solid transparent; border-radius: 3px; }}
QMenu::item:selected {{ {_W7_SELECTED} color: {c.text}; }}
QMenu::separator {{ background: #d7d7d7; margin: 3px 2px 3px 26px; }}
QStatusBar {{ background: #f0f0f0; border-top: 1px solid #b6bcc6; }}
QDockWidget::title {{ {_W7_GLASS} color: {c.text}; }}
DockTitleBar {{ {_W7_GLASS} border-bottom: 1px solid #b6bcc6; }}
DockTitleBar QLabel {{ color: {c.text}; }}
QTabBar::tab {{ background: #e6e6e6; color: {c.text}; margin: 2px 0 0 1px; padding: 3px 9px;
    border: 1px solid #898c95; border-bottom: none; border-radius: 0;
    border-top-left-radius: 2px; border-top-right-radius: 2px; }}
QTabBar::tab:selected {{ background: #ffffff; color: {c.text}; margin-top: 0;
    border: 1px solid #898c95; border-bottom: none; }}
QTabBar::tab:hover:!selected {{ {_W7_HOT} }}
QGroupBox {{ border: 1px solid #d5dfe5; border-radius: 3px; background: {c.window}; }}
QGroupBox::title {{ color: {c.text}; font-weight: normal; }}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{ background: #ffffff;
    border: 1px solid #abadb3; border-radius: 2px; padding: 2px 4px; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1px solid #3d7bad; padding: 2px 4px; }}
QComboBox {{ {_W7_BUTTON} border: 1px solid #707070; }}
QComboBox::drop-down {{ border: none; width: 16px; subcontrol-origin: padding;
    subcontrol-position: center right; }}
QComboBox QAbstractItemView {{ background: #ffffff; border: 1px solid #646464;
    border-radius: 0; }}
QPushButton {{ {_W7_BUTTON} border: 1px solid #707070; border-radius: 3px; padding: 3px 12px; }}
QPushButton:hover {{ {_W7_HOT} border: 1px solid #3c7fb1; }}
QPushButton:pressed {{ background: #c2e4f6; border: 1px solid #2c628b; }}
QPushButton:checked {{ background: #c2e4f6; border: 1px solid #2c628b; }}
QPushButton:default {{ {_W7_BUTTON} color: {c.text}; border: 2px solid #3399ff; }}
QHeaderView::section {{ background: #ffffff; border-right: 1px solid #e3e6eb;
    border-bottom: 1px solid #d5d5d5; }}
QTreeView::item:selected, QListView::item:selected {{ {_W7_SELECTED} color: {c.text}; }}
QToolTip {{ background: #ffffff; color: #4c4c4c; border: 1px solid #767676; border-radius: 2px; }}
"""
    )


# --- macOS Big Sur: light, airy, very round, no lines where space will do -------------------------


def _bigsur(c: ThemeColors) -> str:
    return (
        _arrows()
        + f"""
QMainWindow::separator {{ background: {c.separator}; width: 1px; height: 1px; }}
QToolBar#commands_bar, QToolBar#tool_controls {{ border-bottom: none; padding: 5px; }}
QToolBar#toolbox {{ background: #e8e8ed; border-right: 1px solid {c.separator}; padding: 6px; }}
QToolButton {{ border-radius: 7px; padding: 5px; }}
QToolButton:checked {{ background: {c.checked}; }}
QMenuBar {{ background: {c.chrome}; border-bottom: 1px solid {c.separator}; padding: 2px 6px; }}
QMenuBar::item {{ border-radius: 6px; }}
QMenu {{ background: #fbfbfd; border: 1px solid #d1d1d6; border-radius: 10px; padding: 6px; }}
QMenu::item {{ border-radius: 5px; }}
QDockWidget::title {{ background: {c.chrome}; border-bottom: none; }}
DockTitleBar {{ background: {c.chrome}; }}
DockTitleBar QLabel {{ color: {c.secondary_text}; font-weight: 600; }}
QTabBar::tab {{ border-radius: 7px; padding: 4px 12px; }}
QTabBar::tab:selected {{ background: #ffffff; color: {c.text}; border: 1px solid #d9d9de; }}
QGroupBox {{ border: none; border-radius: 12px; background: #ffffff; margin-top: 18px;
    padding: 10px 8px 8px; }}
QGroupBox::title {{ left: 12px; color: {c.secondary_text}; }}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{ background: #ffffff;
    border: 1px solid #d1d1d6; border-radius: 7px; padding: 3px 7px; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 2px solid {c.accent}; padding: 2px 6px; }}
QComboBox::drop-down {{ border: none; width: 18px; subcontrol-origin: padding;
    subcontrol-position: center right; }}
QComboBox QAbstractItemView {{ background: #fbfbfd; border: 1px solid #d1d1d6;
    border-radius: 10px; }}
QPushButton {{ background: #ffffff; border: 1px solid #d1d1d6; border-radius: 7px;
    padding: 4px 14px; }}
QPushButton:hover {{ background: #f5f5f7; border: 1px solid #d1d1d6; }}
QPushButton:pressed {{ background: #e8e8ed; }}
QPushButton:checked {{ background: {c.checked}; border: 1px solid {c.accent}; }}
QPushButton:default {{ background: {c.highlight}; color: {c.accent_text}; border: none; }}
QScrollBar:vertical {{ width: 9px; }}
QScrollBar:horizontal {{ height: 9px; }}
QScrollBar::handle {{ background: rgba(0, 0, 0, 0.28); border-radius: 3px; }}
QScrollBar::handle:hover {{ background: rgba(0, 0, 0, 0.45); }}
QToolTip {{ background: #fbfbfd; border: 1px solid #d1d1d6; border-radius: 7px; }}
"""
    )


@dataclass(frozen=True, slots=True)
class Look:
    """What a theme adds to its colours: its font, and the shape of its controls."""

    fonts: tuple[str, ...]
    point_size: float
    sheet: Callable[[ThemeColors], str]


LOOKS = {
    "win95": Look(("Microsoft Sans Serif", "MS Sans Serif", "Tahoma", "Arial"), 8.5, _win95),
    "winxp": Look(("Tahoma", "Verdana", "Arial"), 8.5, _winxp),
    "win7": Look(("Segoe UI", "Tahoma", "Arial"), 9.0, _win7),
    "bigsur": Look(
        ("SF Pro Text", "Helvetica Neue", "Segoe UI Variable Text", "Segoe UI"), 9.5, _bigsur
    ),
}
