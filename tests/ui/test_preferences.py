from PySide6.QtCore import QSettings

from chareditor.core.elements import Rect
from chareditor.core.session import EditorSettings
from chareditor.ui.main_window import MainWindow
from chareditor.ui.preferences import (
    PREFERENCES,
    load_preferences,
    reset_preferences,
    save_preferences,
)


def test_save_load_and_reset_round_trip():
    settings = EditorSettings()
    settings.snap.tolerance_px = 12
    settings.shapes.pencil_smoothing = 7.5
    settings.simplify_threshold = 0.01
    settings.paste_offset = 0
    save_preferences(settings)
    loaded = EditorSettings()
    load_preferences(loaded)
    assert loaded.snap.tolerance_px == 12
    assert loaded.shapes.pencil_smoothing == 7.5
    assert loaded.simplify_threshold == 0.01
    assert loaded.paste_offset == 0
    reset_preferences(loaded)
    assert all(p.get(loaded) == p.get(EditorSettings()) for p in PREFERENCES)


def test_load_ignores_invalid_and_clamps_values():
    store = QSettings()
    store.setValue("preferences/snap.tolerance_px", "abc")
    store.setValue("preferences/paste_offset", 1e9)
    settings = EditorSettings()
    load_preferences(settings, store)
    assert settings.snap.tolerance_px == EditorSettings().snap.tolerance_px
    assert settings.paste_offset == 1000


def test_panel_edits_settings_saves_and_syncs_tool_controls(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.acts.preferences.isEnabled()
    window.acts.preferences.trigger()
    assert window.preferences_dock.isVisible() or not window.isVisible()
    panel = window.preferences_panel
    panel.spins["shapes.pencil_smoothing"].setValue(9)
    assert window.session.settings.shapes.pencil_smoothing == 9
    assert window.tool_controls.smoothing.value() == 9
    assert float(QSettings().value("preferences/shapes.pencil_smoothing")) == 9
    # A new window starts with the saved value.
    other = MainWindow()
    qtbot.addWidget(other)
    assert other.session.settings.shapes.pencil_smoothing == 9
    panel.reset()
    assert window.tool_controls.smoothing.value() == EditorSettings().shapes.pencil_smoothing


def test_paste_offset_preference(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    session = window.session
    window.preferences_panel.spins["paste_offset"].setValue(25)
    rect = Rect(x=10, y=10, width=20, height=20)
    session.document.layers()[0].append(rect)
    session.selection.set([rect.id])
    window.acts.copy.trigger()
    window.acts.paste.trigger()
    pasted = session.selection.nodes()[0]
    assert pasted is not rect
    assert (pasted.x, pasted.y) == (35, 35)
