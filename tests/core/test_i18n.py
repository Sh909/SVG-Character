"""Languages: every text marked in the code must have a sound translation in every language."""

import ast
import re
from pathlib import Path

import pytest

import chareditor
from chareditor.core import i18n
from chareditor.core.i18n import DEFAULT_LANGUAGE, LANGUAGES, N_, current_language, set_language, tr

ROOT = Path(chareditor.__file__).parent
TRANSLATED = [code for code in LANGUAGES if code != DEFAULT_LANGUAGE]
SCRIPTS = {
    "el": (0x0370, 0x03FF),
    "ru": (0x0400, 0x04FF),
    "ja": (0x3040, 0x9FFF),
    "ko": (0xAC00, 0xD7AF),
}


def source_strings() -> set[str]:
    """Every string given to tr() or N_() in the code."""
    found: set[str] = set()
    for path in ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and getattr(node.func, "id", "") in ("tr", "N_")
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                found.add(node.args[0].value)
    return found


@pytest.fixture(autouse=True)
def back_to_english():
    yield
    set_language(DEFAULT_LANGUAGE)


def test_english_gives_the_text_as_it_is():
    assert tr("&File") == "&File"
    assert N_("anything") == "anything"
    assert current_language() == "en"


def test_a_language_changes_what_tr_gives_and_unknown_texts_stay():
    set_language("es")
    assert current_language() == "es"
    assert tr("&File") != "&File"
    assert tr("nothing like this exists") == "nothing like this exists"
    set_language("en")
    assert tr("&File") == "&File"


def test_an_unknown_language_is_english():
    set_language("xx")
    assert current_language() == "en"


def test_there_are_the_sixteen_languages_asked_for():
    assert set(LANGUAGES) == set(
        [
            "en",
            "es",
            "pt",
            "it",
            "fr",
            "de",
            "el",
            "nl",
            "da",
            "no",
            "pl",
            "cs",
            "ro",
            "ru",
            "ja",
            "ko",
        ]
    )


def test_nothing_goes_through_tr_at_import_time():
    """At import the language is not known yet: a module-level tr() would stay in English."""

    def walk(node, name, in_function=False):
        for child in ast.iter_child_nodes(node):
            inside = in_function or isinstance(
                child, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda
            )
            if not inside and isinstance(child, ast.Call) and getattr(child.func, "id", "") == "tr":
                raise AssertionError(f"{name}:{child.lineno}")
            walk(child, name, inside)

    for path in ROOT.rglob("*.py"):
        walk(ast.parse(path.read_text(encoding="utf-8")), path.name)


@pytest.mark.parametrize("code", TRANSLATED)
def test_every_text_is_translated(code):
    catalog = i18n.load_catalog(code)
    missing = sorted(source_strings() - set(catalog))
    assert not missing, f"{len(missing)} missing, such as {missing[:5]}"


@pytest.mark.parametrize("code", TRANSLATED)
def test_no_translation_is_left_over_from_a_text_that_is_gone(code):
    extra = sorted(set(i18n.load_catalog(code)) - source_strings())
    assert not extra, f"{len(extra)} extra, such as {extra[:5]}"


@pytest.mark.parametrize("code", TRANSLATED)
def test_placeholders_survive_translation(code):
    """A lost {0} would crash or lose information when formatting."""
    for source, text in i18n.load_catalog(code).items():
        want = sorted(re.findall(r"\{[^{}]*\}", source))
        assert sorted(re.findall(r"\{[^{}]*\}", text)) == want, (source, text)
        text.format(*["x"] * (len(want) + 1)) if ":" not in "".join(want) else None


@pytest.mark.parametrize("code", TRANSLATED)
def test_translations_are_not_empty_and_keep_their_shape(code):
    for source, text in i18n.load_catalog(code).items():
        assert text.strip(), source
        assert source.startswith(" ") == text.startswith(" "), (source, text)
        assert ("&" in source) == ("&" in text), (source, text)  # keyboard access to menus
        if source.endswith("…"):
            assert text.endswith("…"), (source, text)


@pytest.mark.parametrize("code", TRANSLATED)
def test_keys_and_shortcuts_named_in_a_text_stay(code):
    """Ctrl+P is Ctrl+P in every language; a translated shortcut would mislead."""
    for source, text in i18n.load_catalog(code).items():
        for shortcut in re.findall(r"\b(?:Ctrl|Shift|Alt)\+[A-Z0-9]b", source):
            assert shortcut in text, (source, text, shortcut)


@pytest.mark.parametrize("code", TRANSLATED)
def test_it_really_is_translated(code):
    """Not a copy of the English: most long texts must differ."""
    catalog = i18n.load_catalog(code)
    long_texts = [s for s in catalog if len(s.split()) >= 3]
    same = [s for s in long_texts if catalog[s] == s]
    assert len(same) <= len(long_texts) * 0.02, same[:5]


@pytest.mark.parametrize(("code", "span"), SCRIPTS.items())
def test_languages_with_their_own_script_use_it(code, span):
    catalog = i18n.load_catalog(code)
    low, high = span
    long_texts = [t for s, t in catalog.items() if len(s.split()) >= 3]
    written = [t for t in long_texts if any(low <= ord(c) <= high for c in t)]
    assert len(written) >= len(long_texts) * 0.95


def test_without_mnemonic_drops_both_forms():
    from chareditor.core.i18n import without_mnemonic

    assert without_mnemonic("Show &Bones") == "Show Bones"
    assert without_mnemonic("ボーンを表示(&B)") == "ボーンを表示"
