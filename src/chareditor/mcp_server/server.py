"""MCP server over stdio: publishes the tools of ``EditorApi``.

Tools work on a project in memory, or on the project open in the running app
after ``connect_to_app`` (see ``api/live.py``).

The handlers are async on purpose. The SDK runs sync tools on worker threads,
but Qt GUI objects and the ``Session`` must stay on the thread that made them;
async handlers run one at a time on the main thread's event loop.
"""

from __future__ import annotations

import functools
import sys
from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from chareditor.api import EditorApi, PngImage
from chareditor.api.live import LiveClient, LiveError

INSTRUCTIONS = """\
Character Editor: vector art for games, animated with 2D bones. You work on one project, kept \
in memory until `save_project`. Nothing appears in the desktop app until it opens the saved file, \
unless you use `connect_to_app`: then you edit the project open in the app and the user watches.

Conventions:
- Page and bone positions are in page coordinates: document units, x right, y down. Angles are \
degrees, clockwise on screen. Colours are #rrggbb or #rrggbbaa; "none" means no paint.
- `ref` / `refs` / `parent` / `bone` / `animation` take an id or a name only one object has. \
Give objects and bones clear names and refer to them by name.
- Bone poses and keys are offsets from the rest pose: {"rotation": 30} turns a bone 30 degrees \
from where it was built.

Typical order: `get_summary`; draw or `open_project` an SVG; `create_skeleton`, `add_bone` from \
parent to child; `bind` parts to bones; `create_animation`; `key_bones` per frame; \
`render_animation` to look at all of it; `export_sprites`; `save_project`.

To bend one shape across a joint use `bind_smooth`; to deform it freely, or to animate that \
such as a flag or a squash, use `create_mesh` and `key_mesh`. To shape its outline, with points \
the shape passes through exactly, use `create_contour_mesh` and `key_mesh`. For a wave, a float, \
a pulse or a sway use `generate_motion` rather than keying each point.

Use `batch` for many edits in a row: it is one undo step and much faster. Check your work with \
`render_preview` (`show_bones` helps when rigging) and `render_animation`, since you cannot see \
the canvas. Look at the rendered result before saying that it is right.

When connected to the app, the document is the user's: `undo` may undo their own last edit, and \
you cannot drop their unsaved changes. Use `show_in_app` to show them an animation frame. Give \
absolute file paths: relative ones would start from the app's folder, not yours.
"""


class Router:
    """Sends tool calls to the project in memory or to the connected app."""

    def __init__(self, api: EditorApi) -> None:
        self.api = api
        self.client: LiveClient | None = None

    def connect_to_app(self) -> dict[str, Any]:
        """Work on the project open in the desktop app: the user sees your edits on the canvas
        and can undo them with Ctrl+Z. The user must have Edit > Allow AI Connection on. The
        project in memory is kept and comes back with `disconnect_from_app`."""
        if self.client is not None:
            self.client.close()
            self.client = None
        self.client = LiveClient()
        return {"connected": True, **self.client.hello}

    def disconnect_from_app(self) -> dict[str, Any]:
        """Go back to the project in memory. The app keeps the project and its changes, unsaved
        unless you called `save_project`."""
        if self.client is None:
            raise LiveError("Not connected to the app")
        self.client.close()
        self.client = None
        return {"connected": False, "modified_in_memory": self.api.session.is_modified()}


def _content(result: Any) -> Any:
    if isinstance(result, PngImage):
        return Image(data=result.data, format="png")
    return result


def _guarded[**P](call: Callable[P, Any]) -> Callable[P, Any]:
    """An async handler with the name, schema and description of ``call``."""

    @functools.wraps(call)
    async def handler(*args: P.args, **kwargs: P.kwargs) -> Any:
        try:
            return _content(call(*args, **kwargs))
        except (ValueError, OSError) as exc:
            # The SDK hides the text of other exceptions; the AI needs this one.
            raise ToolError(str(exc)) from exc

    return handler


def _routed(router: Router, name: str) -> Callable[..., Any]:
    """Tool ``name``: run here, or in the app while connected (never silently
    here after losing the app: those edits would go to the wrong project)."""
    method = router.api.tool_method(name)

    @functools.wraps(method)
    def call(**kwargs: Any) -> Any:
        if router.client is not None:
            return router.client.call(name, kwargs)
        return method(**kwargs)

    return call


def build_server(api: EditorApi | None = None) -> MCPServer:
    router = Router(api or EditorApi())
    server = MCPServer("chareditor", instructions=INSTRUCTIONS)
    for name in router.api.tool_names():
        server.add_tool(_guarded(_routed(router, name)), name=name, structured_output=False)
    for method in (router.connect_to_app, router.disconnect_from_app):
        server.add_tool(_guarded(method), name=method.__name__, structured_output=False)
    return server


def main() -> int:
    build_server().run("stdio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
