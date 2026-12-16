"""The live connection: a client in another process drives a real MainWindow."""

import base64
import gc
import json
import os
import subprocess
import sys
import threading
import uuid
from pathlib import Path

import anyio
import pytest
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters
from PySide6.QtCore import QSettings
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QDialog

from chareditor.api.live import SOCKET_ENV, LiveClient, LiveError, decode_reply
from chareditor.ui import live_server
from chareditor.ui.main_window import MainWindow

RECT = {"x": 10, "y": 10, "width": 50, "height": 50, "name": "box"}


@pytest.fixture(autouse=True)
def _own_socket(monkeypatch):
    monkeypatch.setenv(SOCKET_ENV, f"chareditor-test-{uuid.uuid4().hex}")


@pytest.fixture
def window(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    yield win
    win.live_server.stop()


@pytest.fixture
def live(window):
    window.acts.allow_ai.setChecked(True)
    assert window.live_server.is_listening()
    return window


def in_thread(qtbot, work):
    """Run blocking client code while the Qt main thread keeps serving it.

    Python's cyclic garbage collector runs in whichever thread happens to allocate. If it ran in
    the helper thread it could destroy Qt objects left over from earlier tests (sockets, windows)
    away from the thread that owns them: Qt cannot stop their timers from there, and a timer
    later fires on freed memory (a segfault on Linux). So the collector is off while the helper
    thread runs, and leftovers are collected here, on the main thread, before and after."""
    box = {}

    def run():
        try:
            box["result"] = work()
        except BaseException as exc:
            box["error"] = exc

    gc.collect()
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        thread = threading.Thread(target=run)
        thread.start()
        qtbot.waitUntil(lambda: not thread.is_alive(), timeout=30000)
    finally:
        if was_enabled:
            gc.enable()
        gc.collect()
    if "error" in box:
        raise box["error"]
    return box["result"]


class Remote:
    """A client in its own process (``live_client_process.py``)."""

    def __init__(self) -> None:
        self.process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("live_client_process.py"))],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            env=dict(os.environ),
        )

    def request(self, message):
        """Blocks: call it off the Qt thread, which has to answer."""
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        reply = json.loads(self.process.stdout.readline())
        if reply.get("kind") == "LiveError":
            raise LiveError(reply["error"])
        return decode_reply(reply) if "connected" not in reply else reply

    def close(self) -> None:
        self.process.stdin.close()
        self.process.wait(10)
        self.process.stdout.close()


@pytest.fixture
def remote(_own_socket):
    client = Remote()
    yield client
    client.close()


def client_call(qtbot, remote, tool, args=None):
    message = {"tool": tool, "args": args or {}}
    return in_thread(qtbot, lambda: remote.request(message))


def names(window):
    return [c.name for c in window.session.document.layers()[0].children]


def test_off_by_default(window):
    assert not window.acts.allow_ai.isChecked()
    assert not window.live_server.is_listening()
    with pytest.raises(LiveError, match="Allow AI Connection"):
        LiveClient()


def test_the_choice_is_remembered(qtbot, window):
    window.acts.allow_ai.setChecked(True)
    window.live_server.stop()
    other = MainWindow()
    qtbot.addWidget(other)
    assert other.acts.allow_ai.isChecked()
    assert other.live_server.is_listening()
    other.acts.allow_ai.setChecked(False)
    assert not other.live_server.is_listening()
    assert QSettings().value("ai/allow_connection", False, bool) is False


def test_a_second_window_is_refused_without_forgetting_the_choice(qtbot, live):
    other = MainWindow()
    qtbot.addWidget(other)
    assert not other.acts.allow_ai.isChecked()
    assert not other.live_server.is_listening()
    assert QSettings().value("ai/allow_connection", False, bool) is True


def test_edits_reach_the_open_document_and_ctrl_z_undoes_them(qtbot, live, remote):
    result = client_call(qtbot, remote, "create_rect", RECT)
    assert result["name"] == "box"
    assert names(live) == ["box"]
    assert live.acts.undo.isEnabled()
    assert live.session.is_modified()
    live.acts.undo.trigger()
    assert names(live) == []


def test_ai_and_user_share_one_history(qtbot, live, remote):
    client_call(qtbot, remote, "create_rect", RECT)
    live.acts.undo.trigger()
    state = client_call(qtbot, remote, "redo")
    assert state["can_undo"] == "Create rect"
    assert names(live) == ["box"]


def test_a_batch_is_one_ctrl_z(qtbot, live, remote):
    calls = [
        {"tool": "create_rect", "args": RECT},
        {"tool": "create_ellipse", "args": {"cx": 5, "cy": 5, "rx": 2, "ry": 2, "name": "dot"}},
    ]
    client_call(qtbot, remote, "batch", {"calls": calls})
    assert names(live) == ["box", "dot"]
    live.acts.undo.trigger()
    assert names(live) == []


def test_errors_are_relayed(qtbot, live, remote):
    with pytest.raises(ValueError, match="ghost"):
        client_call(qtbot, remote, "delete", {"refs": ["ghost"]})
    with pytest.raises(ValueError, match="Unknown tool"):
        client_call(qtbot, remote, "format_disk")
    with pytest.raises(ValueError, match=r"invalid arguments|unexpected keyword|missing"):
        client_call(qtbot, remote, "create_rect", {"width": 3})


def test_a_tool_bug_does_not_escape_into_qt(qtbot, live, remote, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("bug")

    monkeypatch.setattr(live.live_server.api, "call", boom)
    with pytest.raises(ValueError, match="Internal error"):
        client_call(qtbot, remote, "get_summary")


def test_preview_travels_as_an_image(qtbot, live, remote):
    client_call(
        qtbot, remote, "create_rect", RECT | {"style": {"fill": "#ff0000", "stroke": "none"}}
    )
    png = client_call(
        qtbot, remote, "render_preview", {"region": [0, 0, 100, 100], "max_size": 100}
    )
    image = QImage()
    assert image.loadFromData(png.data, "PNG")
    assert image.pixelColor(30, 30).red() == 255


def test_unsaved_work_cannot_be_discarded_from_outside(qtbot, live, remote):
    client_call(qtbot, remote, "create_rect", RECT)
    with pytest.raises(ValueError, match="user's unsaved"):
        client_call(qtbot, remote, "new_project", {"discard_changes": True})
    assert names(live) == ["box"]


def test_replacing_a_saved_project_updates_the_window(qtbot, live, remote, tmp_path):
    client_call(qtbot, remote, "create_rect", RECT)
    path = tmp_path / "hero.chrproj"
    state = client_call(qtbot, remote, "save_project", {"path": str(path)})
    assert state["modified"] is False
    assert live.session.path == path
    client_call(qtbot, remote, "new_project", {"width": 64, "height": 64})
    assert live.session.document.width == 64
    assert live.session.path is None


def test_show_in_app_moves_the_timeline(qtbot, live, remote):
    client_call(qtbot, remote, "create_skeleton", {"name": "Hero"})
    client_call(qtbot, remote, "create_animation", {"name": "walk", "length": 10})
    client_call(qtbot, remote, "show_in_app", {"animation": "walk", "frame": 4})
    rig = live.session.rig
    assert rig.pose_mode
    assert rig.frame == 4
    assert rig.animation(live.session.document).name == "walk"
    assert live.acts.pose_mode.isChecked()
    with pytest.raises(ValueError, match="outside"):
        client_call(qtbot, remote, "show_in_app", {"animation": "walk", "frame": 99})
    client_call(qtbot, remote, "show_in_app")
    assert not rig.pose_mode


def test_calls_wait_while_the_user_is_busy(qtbot, live, remote, monkeypatch):
    busy = {"on": True}
    monkeypatch.setattr(live_server, "user_is_busy", lambda: busy["on"])
    done = []
    message = {"tool": "create_rect", "args": RECT}
    thread = threading.Thread(target=lambda: done.append(remote.request(message)))
    thread.start()
    qtbot.wait(300)
    assert names(live) == []
    busy["on"] = False
    qtbot.waitUntil(lambda: bool(done), timeout=10000)
    thread.join()
    assert names(live) == ["box"]


def test_a_real_dialog_makes_the_user_busy(qtbot, live):
    assert not live_server.user_is_busy()
    dialog = QDialog(live)
    qtbot.addWidget(dialog)
    dialog.setModal(True)
    dialog.show()
    assert live_server.user_is_busy()
    dialog.close()
    assert not live_server.user_is_busy()


def test_a_long_busy_user_gets_a_clear_answer(qtbot, live, remote, monkeypatch):
    monkeypatch.setattr(live_server, "user_is_busy", lambda: True)
    monkeypatch.setattr(live_server, "BUSY_TIMEOUT_S", 0.1)
    with pytest.raises(ValueError, match="busy"):
        client_call(qtbot, remote, "get_summary")


def test_turning_it_off_loses_the_client_without_editing(qtbot, live, remote):
    assert in_thread(qtbot, lambda: remote.request({}))["connected"]
    live.acts.allow_ai.setChecked(False)
    qtbot.wait(100)
    with pytest.raises(LiveError, match="lost"):
        client_call(qtbot, remote, "create_rect", RECT)
    assert names(live) == []


def test_closing_the_window_stops_listening(qtbot, live):
    live.close()
    assert not live.live_server.is_listening()


def test_through_the_real_mcp_server(qtbot, live):
    """chareditor-mcp as a client launches it: memory, then the app, then memory."""

    def text(result):
        assert result.is_error is not True, result
        return json.loads(result.content[0].text)

    async def session():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "chareditor.mcp_server.server"],
            env={**os.environ},
        )
        async with Client(params) as client:
            tools = {t.name for t in (await client.list_tools()).tools}
            assert {
                "connect_to_app",
                "disconnect_from_app",
                "show_in_app",
                "render_animation",
            } <= tools

            shown = await client.call_tool("show_in_app", {})
            assert shown.is_error and "connect_to_app" in shown.content[0].text

            await client.call_tool("create_rect", RECT | {"name": "in_memory"})
            hello = text(await client.call_tool("connect_to_app", {}))
            assert hello["connected"] is True
            assert hello["modified"] is False

            summary = text(await client.call_tool("get_summary", {}))
            assert summary["nodes"][0]["children"] == []
            text(await client.call_tool("create_rect", RECT))
            preview = await client.call_tool("render_preview", {"max_size": 32})
            assert preview.content[0].type == "image"
            assert base64.b64decode(preview.content[0].data)
            failed = await client.call_tool("delete", {"refs": ["ghost"]})
            assert failed.is_error and "ghost" in failed.content[0].text

            back = text(await client.call_tool("disconnect_from_app", {}))
            assert back["modified_in_memory"] is True
            summary = text(await client.call_tool("get_summary", {}))
            assert summary["nodes"][0]["children"][0]["name"] == "in_memory"

    in_thread(qtbot, lambda: anyio.run(session))
    assert names(live) == ["box"]
