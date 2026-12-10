import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QMessageBox


@pytest.fixture(autouse=True)
def message_box_answers(monkeypatch):
    """Answer modal message boxes automatically so tests never block.

    Tests can change ``answers["warning"]`` to simulate another choice.
    """
    answers = {"warning": QMessageBox.StandardButton.Discard, "calls": 0}

    def fake_warning(*_args, **_kwargs):
        answers["calls"] += 1
        return answers["warning"]

    monkeypatch.setattr(QMessageBox, "warning", fake_warning)
    monkeypatch.setattr(QMessageBox, "critical", lambda *a, **k: QMessageBox.StandardButton.Ok)
    return answers


@pytest.fixture(autouse=True)
def _delete_closed_windows(qapp):
    """Delete the windows earlier tests closed before this test starts.

    pytest-qt closes them with a deferred delete, which runs at the next spin of the event loop.
    A file that opens a window per language leaves dozens; without this their deletion would
    land inside the next test's ``waitUntil`` and use up its timeout.
    """
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)


@pytest.fixture(autouse=True)
def _clear_clipboard(qapp):
    """Qt's offscreen platform crashes at exit if the clipboard still owns QMimeData."""
    yield
    qapp.clipboard().clear()
