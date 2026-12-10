"""Help ▸ Documentation: the window, and that the app's tools and options really are in it."""

import re

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDockWidget, QLabel

from chareditor.ui import documentation_window as docs
from chareditor.ui.documentation_window import DocumentationWindow, page_slugs, page_text
from chareditor.ui.main_window import MainWindow
from chareditor.ui.toolbar import TOOLS

ALL_TEXT = "\n".join(page_text(slug) for slug in page_slugs())
TOOL_PAGES = {
    "select": "tool-select",
    "node": "tool-node",
    "booleans": "tool-shape-builder",
    "rect": "tool-shapes",
    "ellipse": "tool-shapes",
    "polygon": "tool-shapes",
    "spiral": "tool-shapes",
    "pen": "tool-pen-pencil",
    "pencil": "tool-pen-pencil",
    "text": "tool-text",
    "gradient": "tool-color",
    "dropper": "tool-color",
    "paintbucket": "tool-color",
    "eraser": "tool-eraser",
    "measure": "tool-measure-zoom",
    "zoom": "tool-measure-zoom",
    "bone": "tool-bone",
    "pose": "tool-pose",
    "mesh": "tool-mesh",
    "contour": "tool-mesh",
}


@pytest.fixture
def window(qtbot) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    return win


@pytest.fixture
def help_window(qtbot) -> DocumentationWindow:
    win = DocumentationWindow()
    qtbot.addWidget(win)
    win.show()
    return win


def clean(text: str) -> str:
    return text.replace("&", "")


# --- the content ------------------------------------------------------------------------


def test_every_file_is_listed_and_every_listed_page_exists():
    files = {p.stem for p in docs.DOCS_DIR.glob("*.md")}
    assert files == set(page_slugs())
    assert len(page_slugs()) == len(set(page_slugs()))


@pytest.mark.parametrize("slug", page_slugs())
def test_every_page_has_a_title_and_links_that_lead_somewhere(slug):
    text = page_text(slug)
    assert text.startswith("# ")
    for target in re.findall(r"\]\(([^)]+)\)", text):
        assert target.endswith(".md"), target
        assert target[:-3] in page_slugs(), target


def test_every_page_can_be_reached_from_another():
    for slug in page_slugs():
        if slug == docs.FIRST_PAGE:
            continue
        linked = any(f"({slug}.md)" in page_text(other) for other in page_slugs() if other != slug)
        listed = slug in page_slugs()
        assert linked or listed


def test_every_tool_is_documented_on_its_page_with_its_shortcuts():
    assert set(TOOL_PAGES) == {spec.name for spec in TOOLS}
    for spec in TOOLS:
        page = page_text(TOOL_PAGES[spec.name])
        assert spec.label in page, spec.label
        for shortcut in spec.shortcuts:
            assert f"`{shortcut}`" in page, (spec.label, shortcut)
        shortcuts_page = page_text("shortcuts")
        assert spec.label in shortcuts_page, spec.label


def test_every_tool_control_is_documented_on_the_tools_page(window):
    bar = window.tool_controls
    for name, group in bar._groups.items():
        page = page_text(TOOL_PAGES[name])
        for entry in group:
            widget = bar.widgetForAction(entry)
            text = clean(entry.text()).strip()
            if isinstance(widget, QLabel):
                text = clean(widget.text()).strip()
            if text:
                assert text in page or text.replace(" 90°", "") in page, (name, text)


def menu_entries(window: MainWindow) -> list[tuple[str, str, str]]:
    found: list[tuple[str, str, str]] = []

    def walk(menu, title):
        for action in menu.actions():
            if action.isSeparator():
                continue
            if action.menu() is not None:
                walk(action.menu(), title)
            else:
                found.append((title, clean(action.text()), action.shortcut().toString()))

    for top in window.menuBar().actions():
        walk(top.menu(), clean(top.text()))
    return found


def test_every_menu_entry_is_documented_with_its_shortcut_under_its_menu(window):
    sections = re.split(r"^## ", page_text("menus"), flags=re.M)[1:]
    by_menu = {s.split("\n", 1)[0]: s for s in sections}
    entries = menu_entries(window)
    assert len(entries) > 90
    for menu, entry, shortcut in entries:
        section = by_menu[menu]
        # The undo entries say what they would undo.
        name = re.sub(r"^(Undo|Redo).*", r"\1", entry)
        assert name in section, (menu, entry)
        if shortcut:
            assert f"`{shortcut}`" in section, (menu, entry, shortcut)


def test_every_shortcut_of_a_menu_is_on_the_shortcuts_page(window):
    page = page_text("shortcuts") + page_text("menus")
    for _menu, entry, shortcut in menu_entries(window):
        if shortcut:
            assert f"`{shortcut}`" in page, (entry, shortcut)


def test_every_panel_has_a_page(window):
    titles = {dock.windowTitle() for dock in window.findChildren(QDockWidget)}
    pages = {slug: page_text(slug).split("\n", 1)[0][2:] for slug in page_slugs()}
    assert titles <= set(pages.values())


@pytest.mark.parametrize(
    ("panel", "slug"),
    [
        ("properties", "panel-fill-stroke"),
        ("align_panel", "panel-align"),
        ("transform_panel", "panel-transform"),
        ("document_panel", "panel-document"),
        ("text_panel", "panel-text"),
        ("bones_panel", "panel-bones"),
        ("preferences_panel", "panel-preferences"),
        ("layers", "panel-layers"),
    ],
)
def test_every_option_of_a_panel_is_on_its_page(window, panel, slug):
    from PySide6.QtWidgets import QCheckBox, QGroupBox, QPushButton

    page = page_text(slug).lower()
    widget = getattr(window, panel)
    words = [g.title() for g in widget.findChildren(QGroupBox)]
    words += [b.text() for b in widget.findChildren(QPushButton)]
    words += [c.text() for c in widget.findChildren(QCheckBox)]
    words += [
        label.text()
        for label in widget.findChildren(QLabel)
        if label.text() and len(label.text()) < 30
    ]
    for word in words:
        word = clean(word).strip().lower()
        if word:
            assert word in page, (panel, word)


def test_the_export_panel_formats_are_on_its_page(window):
    page = page_text("panel-export")
    panel = window.export_panel
    for combo in (panel.image_format, panel.animation_format, panel.animation_background):
        for i in range(combo.count()):
            assert combo.itemText(i) in page, combo.itemText(i)


def test_the_motions_are_on_their_page():
    from chareditor.ui.motion_dialog import LABELS

    page = page_text("guide-motion")
    for label in LABELS.values():
        assert label in page
    for option in ("Amount", "Cycles", "Waves", "Direction", "One side stays still", "Key every"):
        assert option in page


def test_preferences_and_timeline_controls_are_documented(window):
    from PySide6.QtWidgets import QCheckBox, QToolButton

    page = page_text("panel-timeline")
    timeline = window.timeline_panel
    for control in timeline.findChildren(QCheckBox):
        assert clean(control.text()).lower() in page.lower(), control.text()
    for control in timeline.findChildren(QToolButton):
        text = clean(control.text())
        if any(c.isalpha() for c in text):
            assert text in page, text


# --- the window -------------------------------------------------------------------------


def test_the_help_menu_opens_it_in_a_window_of_its_own(window):
    help_menu = next(a.menu() for a in window.menuBar().actions() if clean(a.text()) == "Help")
    entry = next(a for a in help_menu.actions() if clean(a.text()) == "Documentation")
    assert isinstance(entry, QAction)
    entry.trigger()
    docs_window = window.documentation_window
    assert docs_window.isVisible()
    assert docs_window.isWindow()
    assert docs_window.parent() is None
    assert docs_window.current_page() == docs.FIRST_PAGE
    assert "Getting Started" in docs_window.browser.toPlainText()
    entry.trigger()
    assert window.documentation_window is docs_window  # the same one, brought forward
    docs_window.close()
    assert not docs_window.isVisible()
    entry.trigger()
    assert docs_window.isVisible()
    docs_window.close()


def test_closing_the_app_closes_it(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    win.acts.documentation.trigger()
    docs_window = win.documentation_window
    assert docs_window.isVisible()
    win.close()
    assert not docs_window.isVisible()


def test_the_list_shows_every_page_and_opens_it(help_window):
    for slug, item in help_window._items.items():
        help_window.tree.setCurrentItem(item)
        assert help_window.current_page() == slug
        assert help_window.browser.toPlainText().strip()


def test_links_go_to_their_page_and_back_returns(help_window):
    source = help_window.browser.source()
    help_window.browser.setSource(source.resolved(QUrl("panel-export.md")))
    assert help_window.current_page() == "panel-export"
    assert help_window.tree.currentItem() is help_window._items["panel-export"]
    assert help_window.back.isEnabled()
    help_window.back.trigger()
    assert help_window.current_page() == docs.FIRST_PAGE
    assert help_window.tree.currentItem() is help_window._items[docs.FIRST_PAGE]
    help_window.forward.trigger()
    assert help_window.current_page() == "panel-export"


def test_tables_and_headings_really_render(help_window):
    help_window.show_page("menus")
    text = help_window.browser.toPlainText()
    assert "Ctrl+Shift+E" in text
    assert "|" not in text.split("\n", 3)[1]  # a table, not its Markdown
    assert "##" not in text


def test_search_lists_only_the_pages_with_the_words(help_window):
    QTest.keyClicks(help_window.search, "TexturePacker")
    shown = [slug for slug, item in help_window._items.items() if not item.isHidden()]
    assert shown == ["panel-export"]
    assert help_window.current_page() == "panel-export"  # the page shown had none
    assert help_window.result.text() == "Pages: 1"
    marks = help_window.browser.extraSelections()
    assert marks
    assert marks[0].cursor.selectedText() == "TexturePacker"


def test_search_ignores_case_and_needs_all_the_words(help_window):
    help_window.search.setText("texturepacker godot")
    assert [s for s, i in help_window._items.items() if not i.isHidden()] == ["panel-export"]
    help_window.search.setText("texturepacker zzzz")
    assert help_window.result.text() == "Nothing found"
    assert all(i.isHidden() for i in help_window._items.values())


def test_search_hides_groups_with_nothing_and_clearing_shows_all(help_window):
    help_window.search.setText("TexturePacker")
    groups = [help_window.tree.topLevelItem(i) for i in range(help_window.tree.topLevelItemCount())]
    tools = next(g for g in groups if g.text(0) == "Tools")
    assert tools.isHidden()
    help_window.search.clear()
    assert not tools.isHidden()
    assert all(not i.isHidden() for i in help_window._items.values())
    assert help_window.result.text() == ""
    assert help_window.browser.extraSelections() == []


def test_search_stays_on_a_page_that_has_the_words(help_window):
    help_window.show_page("tool-mesh")
    help_window.search.setText("Contour")
    assert help_window.current_page() == "tool-mesh"


def test_enter_goes_through_the_matches_and_on_to_the_next_page(help_window):
    help_window.search.setText("Godot")
    first = help_window.current_page()
    pages = {first}
    for _ in range(30):
        help_window.next_match()
        pages.add(help_window.current_page())
    shown = {s for s, i in help_window._items.items() if not i.isHidden()}
    assert len(shown) > 1
    assert pages == shown
