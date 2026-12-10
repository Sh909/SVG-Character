"""User preferences: which editor settings are remembered between sessions.

The values live in ``EditorSettings`` (core, Qt-free); this module lists the
ones shown in Edit ▸ Preferences and loads / saves them with ``QSettings``
under ``preferences/``.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import reduce

from PySide6.QtCore import QSettings

from chareditor.core.i18n import N_
from chareditor.core.session import EditorSettings

GROUP = "preferences"


@dataclass(frozen=True, slots=True)
class Preference:
    attr: str  # dotted path inside EditorSettings, e.g. "snap.tolerance_px"
    section: str
    label: str
    minimum: float = 0.0  # numbers only
    maximum: float = 1.0
    step: float = 1.0
    decimals: int = 1
    suffix: str = ""
    tooltip: str = ""
    is_bool: bool = False  # a check box instead of a number

    @property
    def key(self) -> str:
        return f"{GROUP}/{self.attr}"

    def _owner(self, settings: EditorSettings) -> tuple[object, str]:
        *path, name = self.attr.split(".")
        return reduce(getattr, path, settings), name

    def get(self, settings: EditorSettings) -> float | bool:
        owner, name = self._owner(settings)
        value = getattr(owner, name)
        return bool(value) if self.is_bool else float(value)

    def set(self, settings: EditorSettings, value: object) -> None:
        """Set from a number, a bool or the text QSettings gives back; raises
        ``ValueError`` / ``TypeError`` on invalid values."""
        owner, name = self._owner(settings)
        if self.is_bool:
            if isinstance(value, str):
                if value.lower() not in ("true", "false", "1", "0"):
                    raise ValueError(value)
                value = value.lower() in ("true", "1")
            setattr(owner, name, bool(value))
            return
        number = float(value)  # type: ignore[arg-type]
        setattr(owner, name, min(max(number, self.minimum), self.maximum))


PREFERENCES: tuple[Preference, ...] = (
    Preference(
        "snap.tolerance_px", N_("Snapping"), N_("Snap distance"), 1, 50, suffix=" px",
        tooltip=N_("How close (in screen pixels) the pointer must be to snap"),
    ),
    Preference(
        "shapes.pencil_smoothing", N_("Tools"), N_("Pencil smoothing"), 0.5, 100, 0.5, suffix=" px",
        tooltip=N_("Maximum deviation of the fitted curve from the stroke, in screen pixels"),
    ),
    Preference(
        "shapes.eraser_width", N_("Tools"), N_("Eraser width"), 1, 500, suffix=" px",
        tooltip=N_("Eraser brush width in screen pixels"),
    ),
    Preference(
        "simplify_threshold", N_("Behavior"), N_("Simplification threshold"),
        0.0001, 0.1, 0.0005, 4,
        tooltip=N_("Path ▸ Simplify tolerance as a fraction of the selection size"),
    ),
    Preference(
        "paste_offset", N_("Behavior"), N_("Paste offset"), 0, 1000, suffix=" px",
        tooltip=N_("Distance each successive paste (Ctrl+V) is moved"),
    ),
    Preference(
        "arrow_step", N_("Behavior"), N_("Arrow key step"), 0.01, 1000, decimals=2, suffix=" px",
        tooltip=N_("Distance the arrow keys move the selection (Shift: ten times as far)"),
    ),
    Preference(
        "svg_text_to_path", N_("Export"), N_("Export text as paths"), is_bool=True,
        tooltip=N_("Write texts as glyph outlines in exported SVG, so they look the same "
        "where the font is not installed (the text can no longer be edited there)"),
    ),
)  # fmt: skip


def load_preferences(settings: EditorSettings, store: QSettings | None = None) -> None:
    """Apply the saved preferences to ``settings`` (missing or invalid ones are kept)."""
    store = store or QSettings()
    for pref in PREFERENCES:
        value = store.value(pref.key)
        if value is None:
            continue
        try:
            pref.set(settings, value)
        except (TypeError, ValueError):
            continue


def save_preferences(settings: EditorSettings, store: QSettings | None = None) -> None:
    store = store or QSettings()
    for pref in PREFERENCES:
        store.setValue(pref.key, pref.get(settings))


def reset_preferences(settings: EditorSettings) -> None:
    """Put the listed preferences back to their defaults."""
    defaults = EditorSettings()
    for pref in PREFERENCES:
        pref.set(settings, pref.get(defaults))
