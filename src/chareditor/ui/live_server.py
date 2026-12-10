"""The running app's side of the live AI connection (see ``api/live.py``).

Calls run on the Qt main thread through the app's own ``Session``, so edits show
on the canvas and join the undo history. They wait while the user is dragging or
has a dialog open, because tools and dialogs hold on to objects meanwhile.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

from chareditor.api import EditorApi
from chareditor.api.live import (
    CONNECT_TIMEOUT_MS,
    HELLO,
    PROTOCOL_VERSION,
    LiveError,
    encode_line,
    encode_result,
    socket_name,
)

BUSY_RETRY_MS = 50
BUSY_TIMEOUT_S = 30.0
MAX_LINE_BYTES = 16 * 1024 * 1024

log = logging.getLogger(__name__)


def user_is_busy() -> bool:
    """A drag is under way or a dialog is open."""
    pressed = QGuiApplication.mouseButtons().value != 0
    return pressed or QApplication.activeModalWidget() is not None


@dataclass
class _Call:
    socket: QLocalSocket
    tool: str
    args: dict
    deadline: float


class LiveServer(QObject):
    # A tool started running (its name), for the status bar.
    tool_called = Signal(str)

    def __init__(self, api: EditorApi, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.api = api
        self._server: QLocalServer | None = None
        self._buffers: dict[QLocalSocket, bytes] = {}
        self._queue: list[_Call] = []
        self._retry = QTimer(self)
        self._retry.setSingleShot(True)
        self._retry.setInterval(BUSY_RETRY_MS)
        self._retry.timeout.connect(self._run_queue)

    def is_listening(self) -> bool:
        return self._server is not None

    def start(self) -> None:
        """Accept connections; raises ``LiveError`` if that is not possible."""
        if self._server is not None:
            return
        name = socket_name()
        # On Windows two processes can listen on one name: ask if anyone answers.
        probe = QLocalSocket()
        probe.connectToServer(name)
        if probe.waitForConnected(CONNECT_TIMEOUT_MS // 10):
            probe.abort()
            raise LiveError("Another Character Editor window already accepts the AI connection")
        QLocalServer.removeServer(name)  # a socket file left by a crash (not on Windows)
        server = QLocalServer(self)
        server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        if not server.listen(name):
            raise LiveError(f"Could not open the AI connection: {server.errorString()}")
        server.newConnection.connect(self._on_new_connection)
        self._server = server

    def stop(self) -> None:
        self._retry.stop()
        self._queue.clear()
        for socket in list(self._buffers):
            socket.abort()
        if self._server is not None:
            self._server.close()
            self._server.deleteLater()
            self._server = None

    def _on_new_connection(self) -> None:
        assert self._server is not None
        while (socket := self._server.nextPendingConnection()) is not None:
            self._buffers[socket] = b""
            socket.readyRead.connect(lambda s=socket: self._on_ready_read(s))
            socket.disconnected.connect(lambda s=socket: self._on_disconnected(s))
            if socket.bytesAvailable():  # arrived before the signal was connected
                self._on_ready_read(socket)

    def _on_disconnected(self, socket: QLocalSocket) -> None:
        self._queue = [c for c in self._queue if c.socket is not socket]
        self._buffers.pop(socket, None)
        socket.deleteLater()

    def _on_ready_read(self, socket: QLocalSocket) -> None:
        if socket not in self._buffers:
            return
        data = self._buffers[socket] + bytes(socket.readAll().data())
        *lines, rest = data.split(b"\n")
        self._buffers[socket] = rest
        for line in lines:
            self._enqueue(socket, line)
        if len(rest) > MAX_LINE_BYTES:
            socket.abort()
            return
        self._run_queue()

    def _enqueue(self, socket: QLocalSocket, line: bytes) -> None:
        try:
            request = json.loads(line)
            tool, args = str(request["tool"]), dict(request.get("args") or {})
        except (ValueError, KeyError, TypeError):
            self._reply(socket, {"error": "Not a valid request"})
            return
        self._queue.append(_Call(socket, tool, args, time.monotonic() + BUSY_TIMEOUT_S))

    def _run_queue(self) -> None:
        while self._queue:
            if user_is_busy():
                if self._queue[0].deadline > time.monotonic():
                    self._retry.start()
                    return
                busy = self._queue.pop(0)
                error = "The user is busy in the app (a dialog is open or a drag is under way)"
                self._reply(busy.socket, {"error": f"{error}: try again in a moment"})
                continue
            call = self._queue.pop(0)
            self._reply(call.socket, self._run(call))

    def _run(self, call: _Call) -> dict:
        session = self.api.session
        if call.tool == HELLO:
            path = str(session.path) if session.path is not None else None
            result = {"protocol": PROTOCOL_VERSION, "path": path, "modified": session.is_modified()}
            return {"result": result}
        self.tool_called.emit(call.tool)
        try:
            return encode_result(self.api.call(call.tool, call.args))
        except (ValueError, OSError) as exc:
            return {"error": str(exc)}
        except Exception as exc:
            # A bug in a tool must not take the user's open document down with it.
            log.exception("AI tool %s failed", call.tool)
            return {"error": f"Internal error in {call.tool}: {exc}"}

    def _reply(self, socket: QLocalSocket, reply: dict) -> None:
        if socket in self._buffers:
            socket.write(encode_line(reply))
            socket.flush()
