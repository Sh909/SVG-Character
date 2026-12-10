import os

# Headless Qt for every test (must be set before any Qt application exists).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtGui import QFontDatabase

from chareditor.core.document import Document
from chareditor.core.session import Session


@pytest.fixture
def session() -> Session:
    return Session(Document.new(200, 200))


# The offscreen platform has no font database on Windows: register a system
# font family (regular and bold) so text gets real glyphs.
_FONT_FAMILIES = (
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
)


@pytest.fixture(autouse=True, scope="session")
def _shared_qapp(qapp):
    """Create pytest-qt's QApplication first so headless helpers reuse it."""
    if not QFontDatabase.families():
        for files in _FONT_FAMILIES:
            if all(os.path.exists(f) for f in files):
                for f in files:
                    QFontDatabase.addApplicationFont(f)
                break
    return qapp


@pytest.fixture
def fonts():
    """Skip tests that need real glyph outlines when no font is available."""
    if not QFontDatabase.families():
        pytest.skip("no font available for text outlines")


@pytest.fixture(autouse=True)
def _isolated_settings(tmp_path):
    """Keep QSettings (window state, preferences) in a temporary INI file per test
    instead of the user's registry."""
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))
    yield
