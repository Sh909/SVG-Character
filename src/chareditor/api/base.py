"""Shared plumbing of the API: the tool marker, errors, refs and value parsing.

Everything an API tool takes or returns is JSON-able, so the MCP server and the
CLI are thin layers. All document edits go through ``Session.execute``.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Iterable
from typing import Any, NotRequired, TypedDict

from pydantic import ConfigDict, with_config

from chareditor.core.animation import Animation
from chareditor.core.commands.base import Command
from chareditor.core.document import Container, Document, Node
from chareditor.core.geometry.transform import Point
from chareditor.core.session import Session
from chareditor.core.skeleton import Bone, Skeleton
from chareditor.core.style import Color, Paint, paint_from_data
from chareditor.render.offscreen import ensure_gui_application

NO_PAINT = "none"


class ApiError(ValueError):
    """A tool call that cannot be done (message for the AI or the shell user)."""


@with_config(ConfigDict(extra="forbid"))
class StyleSpec(TypedDict, total=False):
    """Style fields; those left out keep their value (or the default on creation).

    ``fill`` / ``stroke``: ``"#rrggbb"``, ``"#rrggbbaa"``, ``"none"`` or a gradient:
    ``{"type": "linear", "x1", "y1", "x2", "y2", "stops": [[0, "#fff"], [1, "#000"]]}`` or
    ``{"type": "radial", "cx", "cy", "r", "stops": [...]}`` (object coordinates).
    """

    fill: str | dict[str, Any]
    stroke: str | dict[str, Any]
    stroke_width: float
    opacity: float
    stroke_linecap: str
    stroke_linejoin: str
    stroke_miterlimit: float
    fill_rule: str


@with_config(ConfigDict(extra="forbid"))
class BoneOffset(TypedDict, total=False):
    """Offset of a bone from its rest pose; fields left out stay at rest.

    ``rotation`` in degrees (positive is clockwise on screen), ``x`` / ``y`` in
    the parent bone's space, ``scale_x`` / ``scale_y`` as factors.
    """

    x: float
    y: float
    rotation: float
    scale_x: float
    scale_y: float


@with_config(ConfigDict(extra="forbid"))
class MeshPoint(TypedDict):
    """Where a point of a mesh goes: ``x``, ``y`` is its move from where it starts, in page
    units. On a grid ``row`` and ``col`` name it, counting from 0 at the top left; on a contour
    mesh ``index`` does."""

    row: NotRequired[int]
    col: NotRequired[int]
    index: NotRequired[int]
    x: float
    y: float


def _is_finite(value: Any) -> bool:
    """False if a number inside ``value`` is NaN or infinite (they would poison the document:
    bounding boxes and paths fail on them from then on)."""
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_is_finite(v) for v in value.values())
    if isinstance(value, list | tuple):
        return all(_is_finite(v) for v in value)
    return True


def tool[F: Callable[..., Any]](fn: F) -> F:
    """Mark a method as a tool of the API (see ``EditorApi.tool_names``)."""

    @functools.wraps(fn)
    def checked(*args: Any, **kwargs: Any) -> Any:
        for value in (*args, *kwargs.values()):
            if not _is_finite(value):
                raise ApiError(f"{fn.__name__}: numbers must be finite, got {value!r}")
        return fn(*args, **kwargs)

    checked.is_tool = True  # type: ignore[attr-defined]
    return checked  # type: ignore[return-value]


def parse_point(value: Any, what: str = "point") -> Point:
    try:
        x, y = value
        return Point(float(x), float(y))
    except (TypeError, ValueError) as exc:
        raise ApiError(f"{what} must be [x, y], got {value!r}") from exc


def parse_paint(value: Any) -> Paint | None:
    """A paint from its JSON form; ``"none"`` is no paint."""
    if value == NO_PAINT:
        return None
    try:
        return paint_from_data(value)
    except (AttributeError, TypeError, ValueError) as exc:
        raise ApiError(f"Invalid paint {value!r}: use #rrggbb, 'none' or a gradient") from exc


def parse_color(value: Any) -> Color:
    paint = parse_paint(value)
    if not isinstance(paint, Color):
        raise ApiError(f"{value!r} is not a flat colour (#rrggbb or #rrggbbaa)")
    return paint


def rounded(value: float) -> float:
    """Numbers in results: short, and without float noise."""
    return round(value, 2) + 0.0


def rounded_point(point: tuple[float, float]) -> list[float]:
    return [rounded(point[0]), rounded(point[1])]


def _pick[T](ref: str, what: str, items: Iterable[T], id_of: Callable[[T], str],
             name_of: Callable[[T], str]) -> T:  # fmt: skip
    """The item with id ``ref``, or else the only one named ``ref``."""
    named: list[T] = []
    for item in items:
        if id_of(item) == ref:
            return item
        if name_of(item) == ref:
            named.append(item)
    if len(named) > 1:
        ids = ", ".join(id_of(i) for i in named)
        raise ApiError(f"Several {what}s are named {ref!r}: use one of the ids {ids}")
    if not named:
        raise ApiError(f"No {what} with id or name {ref!r}")
    return named[0]


class ApiBase:
    def __init__(self, session: Session | None = None, live: bool = False) -> None:
        # Text outlines and rendering need a Qt application (no window is opened).
        ensure_gui_application()
        self.session = session or Session()
        # True when this is the session open in the user's app.
        self.live = live

    @property
    def doc(self) -> Document:
        return self.session.document

    def execute(self, cmd: Command) -> None:
        self.session.execute(cmd)

    # --- refs: an id, or a name that only one object has ---------------------------

    def node(self, ref: str) -> Node:
        nodes = (n for n in self.doc.walk() if n is not self.doc)
        return _pick(ref, "object", nodes, lambda n: n.id, lambda n: n.name)

    def nodes(self, refs: Iterable[str] | str) -> list[Node]:
        return [self.node(r) for r in ([refs] if isinstance(refs, str) else refs)]

    def node_ids(self, refs: Iterable[str] | str) -> list[str]:
        return [n.id for n in self.nodes(refs)]

    def container(self, ref: str | None) -> Container:
        """The object ``ref``, which must hold children; the current layer for None."""
        if ref is None:
            return self.session.selection.current_layer()
        node = self.node(ref)
        if not isinstance(node, Container):
            raise ApiError(f"{ref!r} is a {node.TYPE}: only layers and groups hold objects")
        return node

    def skeleton(self, ref: str | None) -> Skeleton:
        """The skeleton ``ref``; None is the only skeleton of the document."""
        if ref is not None:
            return _pick(ref, "skeleton", self.doc.skeletons, lambda s: s.id, lambda s: s.name)
        if len(self.doc.skeletons) != 1:
            count = len(self.doc.skeletons)
            raise ApiError(f"The document has {count} skeletons: say which one")
        return self.doc.skeletons[0]

    def bone(self, ref: str) -> tuple[Skeleton, Bone]:
        pairs = [(s, b) for s in self.doc.skeletons for b in s.bones]
        return _pick(ref, "bone", pairs, lambda p: p[1].id, lambda p: p[1].name)

    def animation(self, ref: str) -> Animation:
        return _pick(ref, "animation", self.doc.animations, lambda a: a.id, lambda a: a.name)
