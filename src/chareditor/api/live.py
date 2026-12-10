"""Live connection to a running app: the wire format and the client side.

One JSON object per line over a ``QLocalSocket``. A request is ``{"tool", "args"}``
and a reply is ``{"result"}``, ``{"png", "width", "height"}`` or ``{"error"}``. The
local socket only accepts connections from the same user, so it needs no token.
The app side is ``ui/live_server.py``.
"""

from __future__ import annotations

import base64
import getpass
import json
import os
import re
import time
from typing import Any

from PySide6.QtNetwork import QLocalSocket

from chareditor.api.project_tools import PngImage

PROTOCOL_VERSION = 1
HELLO = "__hello__"
SOCKET_ENV = "CHAREDITOR_LIVE_SOCKET"  # tests use their own socket
CONNECT_TIMEOUT_MS = 1000
CALL_TIMEOUT_S = 600.0  # exports can take a while
POLL_MS = 500


class LiveError(ValueError):
    """The connection failed or was lost (message for the AI or the user)."""


def socket_name() -> str:
    override = os.environ.get(SOCKET_ENV)
    if override:
        return override
    user = re.sub(r"[^A-Za-z0-9_-]", "_", getpass.getuser())
    return f"chareditor-live-{user}"


def encode_line(message: dict[str, Any]) -> bytes:
    return json.dumps(message).encode() + b"\n"


def encode_result(result: Any) -> dict[str, Any]:
    if isinstance(result, PngImage):
        png = base64.b64encode(result.data).decode()
        return {"png": png, "width": result.width, "height": result.height}
    return {"result": result}


def decode_reply(reply: dict[str, Any]) -> Any:
    if "error" in reply:
        raise ValueError(reply["error"])
    if "png" in reply:
        return PngImage(base64.b64decode(reply["png"]), reply["width"], reply["height"])
    return reply["result"]


class LiveClient:
    """Blocking client (no event loop needed): one call at a time."""

    def __init__(self) -> None:
        self._socket = QLocalSocket()
        self._buffer = b""
        self._socket.connectToServer(socket_name())
        if not self._socket.waitForConnected(CONNECT_TIMEOUT_MS):
            raise LiveError(
                "Could not reach the app: it must be running, with Edit > Allow AI Connection on"
            )
        self.hello: dict[str, Any] = self.call(HELLO)
        if self.hello.get("protocol") != PROTOCOL_VERSION:
            self.close()
            raise LiveError("The app is a different version of Character Editor: restart both")

    def is_connected(self) -> bool:
        return self._socket.state() == QLocalSocket.LocalSocketState.ConnectedState

    def close(self) -> None:
        self._socket.abort()

    def call(self, tool: str, args: dict[str, Any] | None = None) -> Any:
        if not self.is_connected():
            raise self._lost()
        self._socket.write(encode_line({"tool": tool, "args": args or {}}))
        # Without an event loop, pending bytes only leave while waiting for them.
        while self._socket.bytesToWrite() and self.is_connected():
            self._socket.waitForBytesWritten(POLL_MS)
        line = self._read_line()
        try:
            reply = json.loads(line)
        except json.JSONDecodeError as exc:
            self.close()
            raise LiveError(f"Bad reply from the app: {exc}") from exc
        return decode_reply(reply)

    @staticmethod
    def _lost() -> LiveError:
        return LiveError(
            "The connection to the app was lost. The last edit may or may not have been applied. "
            "Call connect_to_app when the app is back and check with get_summary, or "
            "disconnect_from_app to work in memory."
        )

    def _read_line(self) -> bytes:
        deadline = time.monotonic() + CALL_TIMEOUT_S
        while b"\n" not in self._buffer:
            if self._socket.bytesAvailable() or self._socket.waitForReadyRead(POLL_MS):
                self._buffer += bytes(self._socket.readAll().data())
            elif not self.is_connected():
                raise self._lost()
            elif time.monotonic() > deadline:
                # A late reply would be taken for the next call's: drop the connection.
                self.close()
                raise LiveError("The app did not answer in time")
        line, _, self._buffer = self._buffer.partition(b"\n")
        return line
