"""``EditorApi``: every tool an AI or a script can call, around one ``Session``."""

from __future__ import annotations

import inspect
import typing
from collections.abc import Callable
from functools import cache
from typing import Any, NotRequired, TypedDict

from pydantic import ConfigDict, TypeAdapter, ValidationError, with_config

from chareditor.api.animation_tools import AnimationTools
from chareditor.api.art_tools import ArtTools
from chareditor.api.base import ApiError, tool
from chareditor.api.project_tools import ProjectTools
from chareditor.api.rig_tools import RigTools

# Replace the document, cannot be rolled back, or give no JSON result.
_NOT_IN_BATCH = frozenset(
    {
        "new_project",
        "open_project",
        "save_project",
        "undo",
        "redo",
        "batch",
        "render_preview",
        "render_animation",
        "show_in_app",
        "export_svg",
        "export_png",
        "export_sprites",
    }
)


@with_config(ConfigDict(extra="forbid"))
class ToolCall(TypedDict):
    """One call of a ``batch``: the tool's name and its arguments."""

    tool: str
    args: NotRequired[dict[str, Any]]


@cache
def _validators(fn: Callable[..., Any]) -> dict[str, TypeAdapter[Any]]:
    """Checks for a tool's arguments from its type hints, the same the MCP schema makes. ``call``
    needs them because the calls inside a ``batch`` do not go through that schema."""
    hints = typing.get_type_hints(fn)
    return {name: TypeAdapter(hint) for name, hint in hints.items() if name != "return"}


class EditorApi(ProjectTools, ArtTools, RigTools, AnimationTools):
    @classmethod
    def tool_names(cls) -> list[str]:
        names: list[str] = []
        for klass in reversed(cls.__mro__):
            for name, member in vars(klass).items():
                if getattr(member, "is_tool", False) and name not in names:
                    names.append(name)
        return names

    def tool_method(self, name: str) -> Callable[..., Any]:
        if name not in self.tool_names():
            raise ApiError(f"Unknown tool {name!r}")
        return getattr(self, name)

    def call(self, name: str, args: dict[str, Any] | None = None) -> Any:
        """Call a tool by name with arguments that may not have been validated."""
        method = self.tool_method(name)
        args = args or {}
        try:
            inspect.signature(method).bind(**args)
        except TypeError as exc:
            raise ApiError(f"{name}: {exc}") from exc
        validators = _validators(method.__func__)  # type: ignore[attr-defined]
        checked: dict[str, Any] = {}
        for param, value in args.items():
            try:
                checked[param] = validators[param].validate_python(value)
            except ValidationError as exc:
                error = exc.errors()[0]
                where = ".".join(str(part) for part in (param, *error["loc"]))
                raise ApiError(f"{name}: {where}: {error['msg']}") from exc
        try:
            return method(**checked)
        except (AttributeError, KeyError, TypeError) as exc:
            raise ApiError(f"{name}: invalid arguments ({exc})") from exc

    @tool
    def batch(self, calls: list[ToolCall]) -> dict[str, Any]:
        """Run many tool calls in order as one undo step, for example
        `[{"tool": "create_rect", "args": {"x": 0, "y": 0, "width": 9, "height": 9, "name":
        "torso"}}, {"tool": "bind", "args": {"refs": ["torso"], "bone": "spine"}}]`. Later calls
        can use the names given by earlier ones. At the first error everything is undone and
        the error says which call failed. `new_project`, `open_project`, `save_project`, `undo`,
        `redo`, `render_preview`, `render_animation`, `show_in_app` and the exports cannot be
        batched."""
        results = []
        with self.session.history.transaction("Batch"):
            for index, call in enumerate(calls):
                name = call.get("tool", "")
                if name in _NOT_IN_BATCH:
                    raise ApiError(f"Call {index}: {name} cannot be used in a batch")
                try:
                    results.append(self.call(name, call.get("args")))
                except ValueError as exc:
                    raise ApiError(
                        f"Call {index} ({name}) failed, nothing was changed: {exc}"
                    ) from exc
        return {"results": results}
