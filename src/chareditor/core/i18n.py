"""The language of the interface.

``tr("Group")`` gives the text in the current language, falling back to the English it is given,
so the English text is its own key. ``N_("Group")`` only marks a text for translation: it is for
module-level constants, which are read before the language is known, and whose users call ``tr``.

Catalogs are ``i18n_data/<code>.json``, ``{english: translation}``. What an AI or a build pipeline
reads (``api/``, ``cli/``) stays in English.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

CATALOG_DIR = Path(__file__).parent / "i18n_data"
DEFAULT_LANGUAGE = "en"
# Each language under its own name, as a person who only reads that language looks for it.
LANGUAGES: dict[str, str] = {
    "en": "English",
    "es": "Español",
    "pt": "Português",
    "it": "Italiano",
    "fr": "Français",
    "de": "Deutsch",
    "el": "Ελληνικά",
    "nl": "Nederlands",
    "da": "Dansk",
    "no": "Norsk",
    "pl": "Polski",
    "cs": "Čeština",
    "ro": "Română",
    "ru": "Русский",
    "ja": "日本語",
    "ko": "한국어",
}

_language = DEFAULT_LANGUAGE
_catalog: dict[str, str] = {}


def load_catalog(code: str) -> dict[str, str]:
    """The translations of a language; none if it has no catalog."""
    path = CATALOG_DIR / f"{code}.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def set_language(code: str) -> None:
    """Use this language from now on. Widgets already built keep their text."""
    global _language, _catalog
    _language = code if code in LANGUAGES else DEFAULT_LANGUAGE
    _catalog = {} if _language == DEFAULT_LANGUAGE else load_catalog(_language)


def current_language() -> str:
    return _language


def tr(text: str) -> str:
    return _catalog.get(text, text)


def N_(text: str) -> str:
    return text


def without_mnemonic(text: str) -> str:
    """A menu text as a plain label: no "&", nor the "(&B)" that Asian menus append."""
    return re.sub(r"\(&.\)", "", text).replace("&", "")
