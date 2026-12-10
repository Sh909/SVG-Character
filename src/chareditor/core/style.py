"""Fill and stroke styles: colors, gradients, line caps and joins.

A paint is ``None`` (no paint), a ``Color`` or a gradient. Gradients use the
element's local coordinates (like SVG ``gradientUnits="userSpaceOnUse"``) plus
an optional ``transform``; when a transform is baked into an element's
geometry, ``Style.transformed`` moves its gradients along.

The dict format is read by the project serializer; fields missing from old
files take their defaults.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Any, Self

from chareditor.core.geometry.transform import BBox, Point, Transform


@dataclass(frozen=True, slots=True)
class Color:
    """sRGB color with 8-bit channels and alpha."""

    r: int
    g: int
    b: int
    a: int = 255

    def __post_init__(self) -> None:
        for v in (self.r, self.g, self.b, self.a):
            if not 0 <= v <= 255:
                raise ValueError(f"Color channel out of range: {v}")

    @staticmethod
    def from_hex(text: str) -> Color:
        """Parse ``#rgb``, ``#rrggbb`` or ``#rrggbbaa``."""
        s = text.strip().removeprefix("#")
        if len(s) == 3:
            s = "".join(ch * 2 for ch in s)
        if len(s) not in (6, 8):
            raise ValueError(f"Invalid hex color: {text!r}")
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
        a = int(s[6:8], 16) if len(s) == 8 else 255
        return Color(r, g, b, a)

    def to_hex(self, include_alpha: bool | None = None) -> str:
        """``#rrggbb``, plus ``aa`` when not opaque (or when forced)."""
        text = f"#{self.r:02x}{self.g:02x}{self.b:02x}"
        if include_alpha or (include_alpha is None and self.a != 255):
            text += f"{self.a:02x}"
        return text

    @property
    def alpha_f(self) -> float:
        return self.a / 255

    def with_alpha(self, a: int) -> Color:
        return replace(self, a=a)

    def mix(self, other: Color, t: float) -> Color:
        """Linear interpolation of all channels (``t=0`` is ``self``)."""

        def ch(a: int, b: int) -> int:
            return round(a + (b - a) * t)

        return Color(
            ch(self.r, other.r), ch(self.g, other.g), ch(self.b, other.b), ch(self.a, other.a)
        )


BLACK = Color(0, 0, 0)
WHITE = Color(255, 255, 255)


# --- gradients ----------------------------------------------------------------------


class Spread(StrEnum):
    PAD = "pad"
    REFLECT = "reflect"
    REPEAT = "repeat"


@dataclass(frozen=True, slots=True)
class GradientStop:
    offset: float  # 0..1
    color: Color


def _stops_to_list(stops: tuple[GradientStop, ...]) -> list[list[Any]]:
    return [[s.offset, s.color.to_hex(True)] for s in stops]


def _stops_from_list(data: list[Any]) -> tuple[GradientStop, ...]:
    return tuple(GradientStop(float(o), Color.from_hex(c)) for o, c in data)


@dataclass(frozen=True, slots=True)
class _Gradient:
    stops: tuple[GradientStop, ...] = ()
    spread: Spread = Spread.PAD
    transform: Transform = field(default_factory=Transform)

    def sorted_stops(self) -> tuple[GradientStop, ...]:
        return tuple(sorted(self.stops, key=lambda s: s.offset))

    def color_at(self, offset: float) -> Color:
        """Color of the gradient at ``offset`` (pad spread)."""
        stops = self.sorted_stops()
        if not stops:
            return BLACK
        if offset <= stops[0].offset:
            return stops[0].color
        for a, b in itertools.pairwise(stops):
            if offset <= b.offset:
                span = b.offset - a.offset
                return a.color.mix(b.color, (offset - a.offset) / span if span > 0 else 1.0)
        return stops[-1].color

    def first_color(self) -> Color:
        stops = self.sorted_stops()
        return stops[0].color if stops else BLACK

    def transformed(self, t: Transform) -> Self:
        return replace(self, transform=t @ self.transform)

    def with_stops(self, stops: tuple[GradientStop, ...]) -> Self:
        return replace(self, stops=stops)

    def _common_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"stops": _stops_to_list(self.stops), "spread": self.spread.value}
        if not self.transform.is_identity():
            data["transform"] = self.transform.to_list()
        return data


@dataclass(frozen=True, slots=True)
class LinearGradient(_Gradient):
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 1.0
    y2: float = 0.0

    @property
    def start(self) -> Point:
        return Point(self.x1, self.y1)

    @property
    def end(self) -> Point:
        return Point(self.x2, self.y2)

    def to_dict(self) -> dict[str, Any]:
        return {"type": "linear", "x1": self.x1, "y1": self.y1, "x2": self.x2, "y2": self.y2} | (
            self._common_dict()
        )


@dataclass(frozen=True, slots=True)
class RadialGradient(_Gradient):
    cx: float = 0.0
    cy: float = 0.0
    r: float = 1.0
    fx: float = 0.0
    fy: float = 0.0

    @property
    def center(self) -> Point:
        return Point(self.cx, self.cy)

    @property
    def focus(self) -> Point:
        return Point(self.fx, self.fy)

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "radial",
            "cx": self.cx,
            "cy": self.cy,
            "r": self.r,
            "fx": self.fx,
            "fy": self.fy,
        } | self._common_dict()


type Gradient = LinearGradient | RadialGradient
type Paint = Color | LinearGradient | RadialGradient


def default_gradient(kind: str, box: BBox, color: Color) -> Gradient:
    """Inkscape-like default: ``color`` fading to transparent across ``box``."""
    stops = (GradientStop(0.0, color), GradientStop(1.0, color.with_alpha(0)))
    if kind == "radial":
        c = box.center
        r = max(box.width, box.height) / 2 or 1.0
        return RadialGradient(stops=stops, cx=c.x, cy=c.y, r=r, fx=c.x, fy=c.y)
    y = box.center.y
    return LinearGradient(stops=stops, x1=box.left, y1=y, x2=box.right or box.left + 1, y2=y)


def paint_to_data(paint: Paint | None) -> Any:
    if paint is None:
        return None
    if isinstance(paint, Color):
        return paint.to_hex(True)
    return paint.to_dict()


def paint_from_data(data: Any) -> Paint | None:
    if data is None:
        return None
    if isinstance(data, str):
        return Color.from_hex(data)
    common: dict[str, Any] = {
        "stops": _stops_from_list(data.get("stops", [])),
        "spread": Spread(data.get("spread", "pad")),
        "transform": Transform.from_list(data.get("transform", [1, 0, 0, 1, 0, 0])),
    }
    if data.get("type") == "radial":
        cx, cy = float(data.get("cx", 0)), float(data.get("cy", 0))
        return RadialGradient(
            cx=cx,
            cy=cy,
            r=float(data.get("r", 1)),
            fx=float(data.get("fx", cx)),
            fy=float(data.get("fy", cy)),
            **common,
        )
    return LinearGradient(
        x1=float(data.get("x1", 0)),
        y1=float(data.get("y1", 0)),
        x2=float(data.get("x2", 1)),
        y2=float(data.get("y2", 0)),
        **common,
    )


def paint_color(paint: Paint | None) -> Color | None:
    """A representative flat color (first stop of a gradient)."""
    if paint is None or isinstance(paint, Color):
        return paint
    return paint.first_color()


# --- style ----------------------------------------------------------------------------


class LineCap(StrEnum):
    BUTT = "butt"
    ROUND = "round"
    SQUARE = "square"


class LineJoin(StrEnum):
    MITER = "miter"
    ROUND = "round"
    BEVEL = "bevel"


class FillRule(StrEnum):
    NONZERO = "nonzero"
    EVENODD = "evenodd"


@dataclass(frozen=True, slots=True)
class Style:
    """Visual style of an element. ``None`` paint means "no fill" / "no stroke".

    Defaults follow SVG except for the fill and stroke colors.
    """

    fill: Paint | None = Color(0x4A, 0x90, 0xD9)
    stroke: Paint | None = BLACK
    stroke_width: float = 1.0
    opacity: float = 1.0
    stroke_linecap: LineCap = LineCap.BUTT
    stroke_linejoin: LineJoin = LineJoin.MITER
    stroke_miterlimit: float = 4.0
    fill_rule: FillRule = FillRule.NONZERO

    def transformed(self, t: Transform) -> Style:
        """Style after baking ``t`` into the geometry (scales strokes, moves gradients)."""
        factor = math.sqrt(abs(t.determinant()))
        fill = self.fill.transformed(t) if isinstance(self.fill, _Gradient) else self.fill
        stroke = self.stroke.transformed(t) if isinstance(self.stroke, _Gradient) else self.stroke
        return replace(self, fill=fill, stroke=stroke, stroke_width=self.stroke_width * factor)  # type: ignore[arg-type]

    def to_dict(self) -> dict[str, Any]:
        return {
            "fill": paint_to_data(self.fill),
            "stroke": paint_to_data(self.stroke),
            "stroke_width": self.stroke_width,
            "opacity": self.opacity,
            "stroke_linecap": self.stroke_linecap.value,
            "stroke_linejoin": self.stroke_linejoin.value,
            "stroke_miterlimit": self.stroke_miterlimit,
            "fill_rule": self.fill_rule.value,
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Style:
        return Style(
            fill=paint_from_data(data.get("fill")),
            stroke=paint_from_data(data.get("stroke")),
            stroke_width=float(data.get("stroke_width", 1.0)),
            opacity=float(data.get("opacity", 1.0)),
            stroke_linecap=LineCap(data.get("stroke_linecap", "butt")),
            stroke_linejoin=LineJoin(data.get("stroke_linejoin", "miter")),
            stroke_miterlimit=float(data.get("stroke_miterlimit", 4.0)),
            fill_rule=FillRule(data.get("fill_rule", "nonzero")),
        )
