"""The translated documentation: same pages as the English ones, and the interface's own words."""

import re
from collections import Counter

import pytest
from PySide6.QtWidgets import QCheckBox, QGroupBox, QLabel, QPushButton, QToolButton
from test_documentation import TOOL_PAGES

from chareditor.core.i18n import DEFAULT_LANGUAGE, LANGUAGES, set_language, tr
from chareditor.ui import documentation_window as docs
from chareditor.ui.documentation_window import (
    TOPICS,
    DocumentationWindow,
    page_slugs,
    page_text,
)
from chareditor.ui.main_window import MainWindow
from chareditor.ui.motion_dialog import LABELS
from chareditor.ui.toolbar import TOOLS

TRANSLATED = [code for code in LANGUAGES if code != DEFAULT_LANGUAGE]
SLUGS = page_slugs()


def clean(text: str) -> str:
    """A label as a reader sees it: without its mnemonic, also the "(&F)" form of Asian menus."""
    return re.sub(r"\(&.\)", "", text).replace("&", "")


def menu_entries(window: MainWindow) -> list[tuple[str, str, str]]:
    """Each menu entry as (its top menu, its text, its shortcut), without mnemonics."""
    found: list[tuple[str, str, str]] = []

    def walk(menu, title: str) -> None:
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


def shape(text: str) -> dict[str, object]:
    """What a translation must keep: the page's structure, links, keys and commands."""
    fences = re.findall(r"```.*?```", text, re.S)
    plain = re.sub(r"```.*?```", "", text, flags=re.S)
    lines = plain.splitlines()
    return {
        "headings": [len(line) - len(line.lstrip("#")) for line in lines if line.startswith("#")],
        "table cells": [line.count("|") for line in lines if line.startswith("|")],
        "bullets": sum(bool(re.match(r"\s*- ", line)) for line in lines),
        "numbered": sum(bool(re.match(r"\s*\d+\. ", line)) for line in lines),
        "links": Counter(re.findall(r"\]\(([^)]+)\)", plain)),
        "code": Counter(re.findall(r"`[^`]+`", plain)),
        "fences": fences,
    }


def page_titles() -> dict[str, str]:
    titles: dict[str, str] = {}
    for title, content in TOPICS:
        if isinstance(content, str):
            titles[content] = title
        else:
            titles.update({slug: name for name, slug in content})
    return titles


@pytest.fixture(params=TRANSLATED)
def language(request) -> str:
    set_language(request.param)
    yield request.param
    set_language(DEFAULT_LANGUAGE)


@pytest.fixture
def window(qtbot, language) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    return win


def page(language: str, slug: str) -> str:
    return page_text(slug, language)


@pytest.mark.parametrize("code", TRANSLATED)
def test_a_language_has_exactly_the_english_pages(code):
    folder = docs.DOCS_DIR / code
    assert {p.stem for p in folder.glob("*.md")} == set(SLUGS)


@pytest.mark.parametrize("code", TRANSLATED)
def test_every_page_keeps_the_structure_links_keys_and_commands(code):
    for slug in SLUGS:
        assert shape(page_text(slug, code)) == shape(page_text(slug, DEFAULT_LANGUAGE)), slug


@pytest.mark.parametrize("code", TRANSLATED)
def test_a_page_is_really_translated(code):
    for slug in SLUGS:
        english = page_text(slug, DEFAULT_LANGUAGE)
        assert page_text(slug, code) != english, slug


def test_every_page_is_titled_as_in_the_contents_tree(language):
    for slug, title in page_titles().items():
        assert page(language, slug).split("\n", 1)[0] == f"# {tr(title)}", slug


def test_every_tool_is_on_its_page_and_the_shortcuts_page(language):
    shortcuts = page(language, "shortcuts")
    for spec in TOOLS:
        label = tr(spec.label)
        assert label in page(language, TOOL_PAGES[spec.name]), label
        assert label in shortcuts, label


def test_every_tool_control_is_on_its_page(window, language):
    bar = window.tool_controls
    for name, group in bar._groups.items():
        text_of_page = page(language, TOOL_PAGES[name])
        for entry in group:
            widget = bar.widgetForAction(entry)
            text = clean(widget.text() if isinstance(widget, QLabel) else entry.text()).strip()
            if text:
                assert text in text_of_page, (name, text)


def test_every_menu_entry_is_under_its_menu_with_its_shortcut(window, language):
    sections = re.split(r"^## ", page(language, "menus"), flags=re.M)[1:]
    by_menu = {section.split("\n", 1)[0]: section for section in sections}
    entries = menu_entries(window)
    assert len(entries) > 90
    for menu, entry, shortcut in entries:
        section = by_menu[menu]
        assert entry in section, (menu, entry)
        if shortcut:
            assert f"`{shortcut}`" in section, (menu, entry, shortcut)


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
def test_every_option_of_a_panel_is_on_its_page(window, language, panel, slug):
    text = page(language, slug).lower()
    widget = getattr(window, panel)
    words = [box.title() for box in widget.findChildren(QGroupBox)]
    words += [button.text() for button in widget.findChildren(QPushButton)]
    words += [box.text() for box in widget.findChildren(QCheckBox)]
    words += [
        label.text()
        for label in widget.findChildren(QLabel)
        if label.text() and len(label.text()) < 30
    ]
    for word in words:
        word = clean(word).strip().rstrip(":Ff1a").lower()
        if word:
            assert word in text, (panel, word)


def test_the_export_formats_are_on_their_page(window, language):
    text = page(language, "panel-export")
    panel = window.export_panel
    for combo in (panel.image_format, panel.animation_format, panel.animation_background):
        for i in range(combo.count()):
            assert combo.itemText(i) in text, combo.itemText(i)


def test_the_motions_are_on_their_page(language):
    text = page(language, "guide-motion")
    for label in LABELS.values():
        assert tr(label) in text, label
    for option in ("Amount", "Cycles", "Waves", "Direction", "One side stays still", "Key every"):
        assert tr(option) in text, option


def test_the_timeline_controls_are_on_their_page(window, language):
    text = page(language, "panel-timeline").lower()
    timeline = window.timeline_panel
    for control in [*timeline.findChildren(QCheckBox), *timeline.findChildren(QToolButton)]:
        word = clean(control.text()).lower()
        if any(c.isalpha() for c in word):
            assert word in text, control.text()


def test_the_search_finds_a_page_by_its_translated_words(qtbot, language):
    win = DocumentationWindow()
    qtbot.addWidget(win)
    title = page(language, "tool-eraser").splitlines()[0][2:]
    win.search.setText(title)
    shown = [slug for slug, item in win._items.items() if not item.isHidden()]
    assert "tool-eraser" in shown
    assert win.result.text() == tr("Pages: {0}").format(len(shown))
    win.search.setText("zzzzqqqq")
    assert win.result.text() == tr("Nothing found")
