"""A ``LiveClient`` in its own process, as in real use (see ``test_live.py``).

Reads one JSON request per line from stdin and answers each on stdout. In a thread
of the test process the client would starve the Qt thread: Qt's blocking socket
waits keep Python's GIL.
"""

import json
import sys

from PySide6.QtCore import QCoreApplication

from chareditor.api.live import LiveClient, encode_result


def main() -> None:
    _app = QCoreApplication([])
    client = None
    for line in sys.stdin:
        request = json.loads(line)
        try:
            client = client or LiveClient()
            result = {"connected": True}
            if "tool" in request:
                result = encode_result(client.call(request["tool"], request["args"]))
        except ValueError as exc:
            result = {"error": str(exc), "kind": type(exc).__name__}
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
