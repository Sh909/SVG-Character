"""Themes and languages through the real window."""

import re
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QSettings, qInstallMessageHandler
from PySide6.QtGui import QColor, QImage, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDockWidget,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabBar,
    QVBoxLayout,
    QWidget,
)

from chareditor.app import main as app_main
from chareditor.core import i18n
from chareditor.core.i18n import DEFAULT_LANGUAGE, LANGUAGES, set_language
from chareditor.ui import appearance, theme, theme_retro
from chareditor.ui.documentation_window import DOCS_DIR, DocumentationWindow, page_slugs, page_text
from chareditor.ui.main_window import MainWindow
from chareditor.ui.panels.preferences_panel import PreferencesPanel

TRANSLATED = [code for code in LANGUAGES if code != DEFAULT_LANGUAGE]


@pytest.fixture(autouse=True)
def back_to_defaults():
    app = QApplication.instance()
    font = app.font()
    yield
    set_language(DEFAULT_LANGUAGE)
    theme.set_theme(None)
    # Closed windows live on until their deferred delete; repainting them all at every test
    # would make each test slower than the one before.
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    theme.refresh(app)
    app.setFont(font)  # the other test files share this application


@pytest.fixture
def window(qtbot) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    win.show()
    return win


def _luminance(color: str) -> float:
    c = QColor(color)

    def channel(v: float) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(c.red()) + 0.7152 * channel(c.green()) + 0.0722 * channel(c.blue())


def contrast(a: str, b: str) -> float:
    la, lb = _luminance(a), _luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# --- themes -----------------------------------------------------------------------------


def test_there_are_eight_themes_with_a_label_each():
    assert len(theme.THEMES) == 8
    assert set(theme.THEME_LABELS) == set(theme.THEMES)
    assert len({c.window for c in theme.THEMES.values()}) == 8


@pytest.mark.parametrize("key", list(theme_retro.LOOKS))
def test_a_desktop_look_changes_shape_and_font_not_only_colours(key):
    c = theme.THEMES[key]
    assert theme.build_style_sheet(c, key) != theme.build_style_sheet(c)
    theme.set_theme(key)
    assert theme._font().pointSizeF() == theme_retro.LOOKS[key].point_size


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_qt_understands_the_style_sheet_of_every_theme(qtbot, key):
    """Qt only logs a sheet it cannot parse, and then ignores all of it."""
    messages = []
    previous = qInstallMessageHandler(lambda _kind, _context, text: messages.append(text))
    try:
        theme.set_theme(key)
        theme.refresh(QApplication.instance())
        win = MainWindow()
        qtbot.addWidget(win)
        win.show()
        qtbot.wait(20)
        win.session.history.mark_clean()
    finally:
        qInstallMessageHandler(previous)
    assert not [m for m in messages if "style sheet" in m.lower() or "stylesheet" in m.lower()]


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_every_glyph_a_theme_names_exists(key):
    sheet = theme.build_style_sheet(theme.THEMES[key], key)
    names = re.findall(r'url\("([^"]+)"\)', sheet)
    assert names
    for name in names:
        assert Path(name).is_file(), name
        assert not QImage(name).isNull(), name


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_combo_and_spin_boxes_show_their_arrows(key):
    """Styling a drop-down or a spin button makes Qt drop its arrow unless the sheet names one."""
    sheet = theme.build_style_sheet(theme.THEMES[key], key)
    for part in ("QComboBox::down-arrow", "QSpinBox::up-arrow", "QSpinBox::down-arrow"):
        assert re.search(re.escape(part) + r"[^{]*\{[^}]*image:", sheet), part


def _shown(qtbot, widget: QWidget) -> tuple[QWidget, QImage]:
    """The widget's image in a shown window, and the window, which keeps it alive."""
    holder = QWidget()
    qtbot.addWidget(holder)
    QVBoxLayout(holder).addWidget(widget)
    holder.show()
    qtbot.wait(10)
    return holder, widget.grab().toImage()


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_a_checked_push_button_looks_checked(qtbot, key):
    """The export areas are checkable push buttons: the chosen one has to stand out."""
    theme.set_theme(key)
    theme.refresh(QApplication.instance())
    images = []
    for checked in (False, True):
        button = QPushButton("Selection")
        button.setCheckable(True)
        button.setAutoDefault(False)
        button.setChecked(checked)
        images.append(_shown(qtbot, button)[1])
    assert images[0] != images[1]


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_an_unchecked_box_can_be_seen(qtbot, key):
    theme.set_theme(key)
    theme.refresh(QApplication.instance())
    box = QCheckBox("")
    _holder, image = _shown(qtbot, box)
    background = QColor(theme.colors().window)
    darkest = max(
        abs(QColor(image.pixel(x, y)).lightness() - background.lightness())
        for x in range(min(image.width(), 24))
        for y in range(image.height())
    )
    assert darkest > 60
    box.setChecked(True)
    assert box.grab().toImage() != image


@pytest.mark.parametrize("code", [DEFAULT_LANGUAGE, *TRANSLATED])
def test_the_preferences_page_names_every_theme(code):
    set_language(code)
    text = page_text("panel-preferences", code)
    for label in theme.THEME_LABELS.values():
        assert i18n.tr(label) in text, label


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_the_preferences_panel_fits_its_dock_in_every_theme(qtbot, key):
    theme.set_theme(key)
    theme.refresh(QApplication.instance())
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1300, 820)
    win.show()
    qtbot.wait(20)
    win.show_preferences()
    qtbot.wait(20)
    scroll = win.preferences_dock.widget()
    assert not scroll.horizontalScrollBar().isVisible()
    win.session.history.mark_clean()


def test_a_theme_saved_by_name_comes_back_with_its_font():
    QSettings().setValue(appearance.THEME_KEY, "win95")
    app = QApplication.instance()
    appearance.load_appearance(app)
    theme.refresh(app)  # as apply_theme does at start, after loading what was saved
    assert theme.current_theme() == "win95"
    assert app.font().pointSizeF() == theme_retro.LOOKS["win95"].point_size


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_every_theme_can_be_read(key):
    c = theme.THEMES[key]
    for ground in (c.window, c.base, c.chrome):
        assert contrast(c.text, ground) >= 7, ground
        assert contrast(c.secondary_text, ground) >= 3, ground
    assert contrast(c.accent_text, c.accent) >= 3
    # Selected list items, menu entries and the default button carry text: WCAG AA.
    assert contrast(c.accent_text, c.highlight) >= 4.5
    assert contrast(c.disabled_text, c.window) >= 1.5


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_selections_use_the_highlight_and_links_the_accent(key):
    theme.set_theme(key)
    palette = theme.build_palette(theme.colors())
    assert palette.color(QPalette.ColorRole.Highlight).name() == theme.colors().highlight
    assert palette.color(QPalette.ColorRole.Link).name() == theme.colors().accent
    sheet = theme.build_style_sheet(theme.colors(), key)
    assert f"QMenu::item:selected {{ background: {theme.colors().highlight};" in sheet


def test_until_chosen_it_goes_by_the_system():
    theme.set_theme(None)
    assert theme.current_theme() == ("dark" if theme.is_dark() else "light")


def test_an_unknown_saved_theme_goes_by_the_system():
    theme.set_theme("nope")
    assert theme.current_theme() in ("dark", "light")


@pytest.mark.parametrize("key", list(theme.THEMES))
def test_choosing_a_theme_shows_at_once_and_is_remembered(window, key):
    app = QApplication.instance()
    appearance.choose_theme(app, key)
    assert theme.current_theme() == key
    assert theme.colors() is theme.THEMES[key]
    assert app.palette().window().color().name() == theme.THEMES[key].window
    assert theme.THEMES[key].chrome in app.styleSheet()
    assert QSettings().value(appearance.THEME_KEY) == key


def test_the_saved_theme_comes_back_when_the_app_starts():
    app = QApplication.instance()
    QSettings().setValue(appearance.THEME_KEY, "sand")
    theme.set_theme(None)
    appearance.load_appearance(app)
    assert theme.current_theme() == "sand"


def test_the_preferences_combo_chooses_the_theme(window):
    panel = window.preferences_panel
    index = panel.theme.findData("midnight")
    panel.theme.setCurrentIndex(index)
    panel.theme.activated.emit(index)
    assert theme.current_theme() == "midnight"
    assert panel.theme.count() == len(theme.THEMES)


def test_custom_painting_reads_the_theme(window):
    """The canvas desk, painted by hand, must change with the theme."""
    app = QApplication.instance()
    for key in theme.THEMES:
        appearance.choose_theme(app, key)
        picture = window.view.viewport().grab().toImage()
        assert picture.pixelColor(3, 3).name() == theme.THEMES[key].desk


# --- languages --------------------------------------------------------------------------


def test_the_preferences_combo_lists_every_language_by_its_own_name(window):
    combo: QComboBox = window.preferences_panel.language
    assert [combo.itemData(i) for i in range(combo.count())] == list(LANGUAGES)
    assert combo.itemText(combo.findData("ja")) == "日本語"
    assert combo.itemText(combo.findData("es")) == "Español"
    assert combo.currentData() == "en"


def test_choosing_a_language_saves_it_and_asks_in_that_language(window, monkeypatch):
    panel: PreferencesPanel = window.preferences_panel
    asked = []

    def question(_parent, title, text):
        asked.append((title, text))
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", question)
    relaunched = []
    monkeypatch.setattr(window, "_restart", lambda: relaunched.append(True))
    index = panel.language.findData("es")
    panel.language.setCurrentIndex(index)
    panel.language.activated.emit(index)
    assert QSettings().value(appearance.LANGUAGE_KEY) == "es"
    assert asked == [
        ("Idioma", "El idioma cambia al volver a iniciar la aplicación. ¿Reiniciar ahora?")
    ]
    assert not relaunched


def test_saying_yes_restarts_and_no_question_for_the_same_language(window, monkeypatch):
    panel = window.preferences_panel
    calls = []
    monkeypatch.setattr(QMessageBox, "question", lambda *_a: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(appearance, "relaunch", lambda _p=None: calls.append("relaunch") or True)
    monkeypatch.setattr(
        "chareditor.ui.main_window.relaunch", lambda _p=None: calls.append("relaunch")
    )
    window.session.history.mark_clean()
    panel.language.activated.emit(panel.language.findData("en"))  # already this one
    assert calls == []
    index = panel.language.findData("fr")
    panel.language.setCurrentIndex(index)
    panel.language.activated.emit(index)
    assert calls == ["relaunch"]
    assert not window.isVisible()


def test_restarting_is_called_off_if_the_user_keeps_the_window(window, monkeypatch):
    calls = []
    monkeypatch.setattr("chareditor.ui.main_window.relaunch", lambda _p=None: calls.append(1))
    monkeypatch.setattr(window, "maybe_save", lambda: False)
    window._restart()
    assert calls == []
    assert window.isVisible()


def test_restarting_opens_the_project_again(window, monkeypatch, tmp_path):
    started = []
    monkeypatch.setattr(
        appearance.QProcess, "startDetached", lambda program, args: started.append(args) or True
    )
    monkeypatch.setattr("chareditor.ui.main_window.relaunch", appearance.relaunch)
    path = tmp_path / "hero.chrproj"
    window.session.path = path
    window.session.history.mark_clean()
    window._restart()
    assert started == [["-m", "chareditor", str(path)]]


def test_restarting_an_unsaved_project_opens_an_empty_one(window, monkeypatch):
    started = []
    monkeypatch.setattr(
        appearance.QProcess, "startDetached", lambda program, args: started.append(args) or True
    )
    monkeypatch.setattr("chareditor.ui.main_window.relaunch", appearance.relaunch)
    window.session.history.mark_clean()
    window._restart()
    assert started == [["-m", "chareditor"]]


def test_the_saved_language_is_applied_at_start():
    app = QApplication.instance()
    QSettings().setValue(appearance.LANGUAGE_KEY, "de")
    appearance.load_appearance(app)
    assert i18n.current_language() == "de"
    QSettings().setValue(appearance.LANGUAGE_KEY, "klingon")
    appearance.load_appearance(app)
    assert i18n.current_language() == "en"


def menu_titles(window: MainWindow) -> list[str]:
    return [a.text().replace("&", "") for a in window.menuBar().actions()]


@pytest.mark.parametrize("code", TRANSLATED)
def test_the_window_comes_up_in_every_language(qtbot, code):
    """It builds, menus and tools have the catalog's words, and everything still works."""
    set_language(code)
    win = MainWindow()
    qtbot.addWidget(win)
    win.show()
    catalog = i18n.load_catalog(code)
    assert menu_titles(win)[0] == catalog["&File"].replace("&", "")
    assert win.acts.group.text() == catalog["&Group"]
    assert win.acts.group.shortcut().toString() == "Ctrl+G"  # shortcuts do not change
    assert win.toolbox.actions_by_name["select"].text() == catalog["Selector"]
    dock_titles = {d.windowTitle() for d in win.findChildren(QDockWidget)}
    assert catalog["Fill and Stroke"] in dock_titles
    win.session.history.mark_clean()
    win.close()


@pytest.mark.parametrize("code", [DEFAULT_LANGUAGE, *TRANSLATED])
def test_at_first_start_every_side_panel_fits_in_every_language(qtbot, code):
    """Clicking a tab shows another panel at the column's width, so the column fits the widest
    of them; in French Fill and Stroke used to hide behind a horizontal scroll bar."""
    set_language(code)
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1400, 900)
    win.show()
    qtbot.wait(20)
    bar = next(
        b
        for b in win.findChildren(QTabBar)
        if b.isVisible() and catalog_title(code, "Fill and Stroke") in tab_texts(b)
    )
    for index in range(bar.count()):
        bar.setCurrentIndex(index)
        qtbot.wait(10)
        dock = next(
            d for d in win.findChildren(QDockWidget) if d.windowTitle() == bar.tabText(index)
        )
        scroll = dock.widget()
        assert isinstance(scroll, QScrollArea)
        assert not scroll.horizontalScrollBar().isVisible(), dock.windowTitle()
    win.session.history.mark_clean()


def catalog_title(code: str, text: str) -> str:
    return i18n.load_catalog(code).get(text, text) if code != DEFAULT_LANGUAGE else text


def tab_texts(bar: QTabBar) -> list[str]:
    return [bar.tabText(i) for i in range(bar.count())]


@pytest.mark.parametrize("code", TRANSLATED)
def test_what_depends_on_a_combo_box_works_in_every_language(qtbot, code):
    """Fill kinds and enums read a fixed word: translating the item must not break them."""
    from chareditor.core.commands.document_cmds import InsertNode
    from chareditor.core.elements import Rect
    from chareditor.core.style import FillRule, LinearGradient, LineCap

    set_language(code)
    win = MainWindow()
    qtbot.addWidget(win)
    session = win.session
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="r", x=0, y=0, width=50, height=50), "add"))
    session.selection.set(["r"])
    panel = win.properties
    panel.fill_kind.setCurrentIndex(panel.fill_kind.findData("Linear"))
    assert isinstance(session.document.get("r").style.fill, LinearGradient)
    assert panel.fill_kind.currentText() == i18n.tr("Linear")
    panel.fill_rule.setCurrentIndex(panel.fill_rule.findData("evenodd"))
    assert session.document.get("r").style.fill_rule == FillRule.EVENODD
    panel.linecap.setCurrentIndex(panel.linecap.findData("round"))
    assert session.document.get("r").style.stroke_linecap == LineCap.ROUND
    session.selection.set([])
    session.selection.set(["r"])  # and the panel reads it back
    assert panel.linecap.currentData() == "round"
    session.history.mark_clean()
    win.close()


@pytest.mark.parametrize("code", TRANSLATED)
def test_every_format_string_in_the_catalog_can_be_filled(code):
    """A broken {0} would raise in front of the user, only in that language."""
    for source, text in i18n.load_catalog(code).items():
        if "{" not in source:
            continue
        try:
            source.format(1.0, 2.0, 3.0, 4.0)
        except ValueError:  # hex formats want integers
            args = (1, 2, 3, 4)
        else:
            args = (1.0, 2.0, 3.0, 4.0)
        text.format(*args)


def test_undo_names_the_step_only_in_english(window):
    from chareditor.core.commands.document_cmds import InsertNode
    from chareditor.core.elements import Rect

    session = window.session
    layer = session.document.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="a"), "Add thing"))
    assert window.acts.undo.text() == "&Undo Add thing"
    set_language("es")
    session.execute(InsertNode(layer.id, 0, Rect(id="b"), "Add thing"))
    assert window.acts.undo.text() == "&Deshacer"


def test_status_messages_of_tools_are_translated(qtbot):
    set_language("es")
    win = MainWindow()
    qtbot.addWidget(win)
    win.set_tool("mesh")
    assert win.statusBar().currentMessage().startswith("Haz clic en un objeto")


def test_core_errors_are_translated_where_they_reach_the_user():
    from chareditor.core.commands.mesh_cmds import MeshError, create_mesh
    from chareditor.core.document import Document

    set_language("es")
    with pytest.raises(MeshError, match="Solo los objetos"):
        create_mesh(Document.new(10, 10), "nope")


def test_the_ai_tools_stay_in_english():
    from chareditor.api import ApiError, EditorApi

    set_language("es")
    editor = EditorApi()
    editor.new_project(100, 100)
    with pytest.raises(ApiError, match=r"No animation|animation"):
        editor.animation("nope")


# --- documentation ----------------------------------------------------------------------


def test_documentation_is_read_in_the_chosen_language(qtbot):
    set_language("es")
    docs = DocumentationWindow()
    qtbot.addWidget(docs)
    assert docs.windowTitle() == "Documentación de Character Editor"
    first = docs.tree.topLevelItem(0).text(0)
    assert first == "Primeros pasos"
    assert "/es/" in docs.browser.source().toLocalFile().replace("\\", "/")
    assert docs.browser.toPlainText().startswith("Primeros pasos")


def test_documentation_links_stay_in_the_language(qtbot):
    from PySide6.QtCore import QUrl

    set_language("es")
    docs = DocumentationWindow()
    qtbot.addWidget(docs)
    docs.browser.setSource(docs.browser.source().resolved(QUrl("panel-export.md")))
    assert "/es/" in docs.browser.source().toLocalFile().replace("\\", "/")
    assert docs.current_page() == "panel-export"
    assert docs.tree.currentItem() is docs._items["panel-export"]


def test_a_language_with_no_pages_falls_back_to_english(tmp_path):
    from chareditor.ui import documentation_window as dw

    assert dw.docs_folder("en") == DOCS_DIR
    assert dw.docs_folder("xx") == DOCS_DIR


def test_app_main_loads_appearance_before_building():
    """A window built before the language is loaded would stay in English."""
    import inspect

    source = inspect.getsource(app_main)
    assert source.index("load_appearance(app)") < source.index("MainWindow()")


_ = page_slugs, page_text


def test_relaunch_runs_python_from_source_and_the_executable_when_packaged(monkeypatch, tmp_path):
    started = []
    monkeypatch.setattr(
        appearance.QProcess, "startDetached", lambda exe, args: started.append((exe, args)) or True
    )
    project = tmp_path / "a.chrproj"
    monkeypatch.delattr(appearance.sys, "frozen", raising=False)
    appearance.relaunch(project)
    monkeypatch.setattr(appearance.sys, "frozen", True, raising=False)
    appearance.relaunch(project)
    exe = appearance.sys.executable
    assert started == [(exe, ["-m", "chareditor", str(project)]), (exe, [str(project)])]
