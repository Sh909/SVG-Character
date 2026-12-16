"""Colours and style helpers of the conquest game art. Spec: ``docs/conquest-game-style.md``.

Every material is a ``Tones`` (light, base, shade, outline). Faction parts take a ``Tones`` as an
argument, so one drawing makes every faction.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Tones:
    light: str
    base: str
    shade: str
    outline: str


# Factions (section 4 of the spec).
BLUE = Tones("#7fb8ff", "#3a7ee8", "#2556b0", "#173a78")
RED = Tones("#ff8f7a", "#e2483a", "#a92f27", "#6e1d18")
ORANGE = Tones("#ffc07a", "#f08a2a", "#b85f14", "#6e3608")
PURPLE = Tones("#c7a1ff", "#8a58d8", "#5e37a3", "#3c2169")
NEUTRAL = Tones("#eae6dc", "#c9c2b2", "#9a917f", "#5c5546")
FACTIONS = {
    "blue": BLUE,
    "red": RED,
    "orange": ORANGE,
    "purple": PURPLE,
    "neutral": NEUTRAL,
}
SIGNS = {"blue": "circle", "red": "triangle", "orange": "square", "purple": "diamond"}

# Materials.
STONE = Tones("#eee7d8", "#cfc4ad", "#a1957d", "#5f5646")
WOOD = Tones("#e3ac70", "#b97a42", "#87552b", "#4d301a")
THATCH = Tones("#f3d98a", "#d9b45a", "#a9843a", "#634a1c")
METAL = Tones("#f1f5f8", "#bcc7cf", "#84939e", "#46525c")
GOLD = Tones("#ffe58c", "#f4b937", "#c27f14", "#7a4d08")
SKIN = Tones("#ffd9b8", "#f0b48a", "#c88761", "#7a4a33")
LEATHER = Tones("#c98f5e", "#9c6338", "#6e4222", "#40250f")
SMOKE = Tones("#ffffff", "#e8e3da", "#bdb5a8", "none")
OPENING = "#3a3040"  # windows and doorways
ROAD = Tones("#e8cf9f", "#cdaa74", "#a3824f", "#6e5532")
MEADOW = Tones("#b6e07a", "#86c450", "#5f9d38", "#3b6b22")

SHADOW = "#1b2430"
SHADOW_OPACITY = 0.25
OUTLINE_WIDTH = 3.0
DETAIL_WIDTH = 2.0


def fill(color: str) -> dict[str, Any]:
    """A shape with no outline (light and shade patches, details)."""
    return {"fill": color, "stroke": "none"}


def solid(tones: Tones, width: float = OUTLINE_WIDTH) -> dict[str, Any]:
    """A silhouette: base colour with the material's own dark outline."""
    return {
        "fill": tones.base,
        "stroke": tones.outline,
        "stroke_width": width,
        "stroke_linejoin": "round",
        "stroke_linecap": "round",
    }


def outlined(color: str, outline: str, width: float = OUTLINE_WIDTH) -> dict[str, Any]:
    return {
        "fill": color,
        "stroke": outline,
        "stroke_width": width,
        "stroke_linejoin": "round",
        "stroke_linecap": "round",
    }


def line(color: str, width: float = DETAIL_WIDTH) -> dict[str, Any]:
    return {
        "fill": "none",
        "stroke": color,
        "stroke_width": width,
        "stroke_linecap": "round",
        "stroke_linejoin": "round",
    }


def shadow() -> dict[str, Any]:
    return {"fill": SHADOW, "stroke": "none", "opacity": SHADOW_OPACITY}


def sign_path(sign: str, cx: float, cy: float, r: float) -> str:
    """The faction's flag sign, white, centred on (cx, cy) with radius about `r`."""
    if sign == "circle":
        return (
            f"M {cx - r:g},{cy:g} A {r:g},{r:g} 0 1 0 {cx + r:g},{cy:g} "
            f"A {r:g},{r:g} 0 1 0 {cx - r:g},{cy:g} Z"
        )
    if sign == "triangle":
        return f"M {cx:g},{cy - r:g} L {cx + r:g},{cy + r * 0.8:g} L {cx - r:g},{cy + r * 0.8:g} Z"
    if sign == "square":
        s = r * 0.85
        return f"M {cx - s:g},{cy - s:g} H {cx + s:g} V {cy + s:g} H {cx - s:g} Z"
    if sign == "diamond":
        return f"M {cx:g},{cy - r:g} L {cx + r:g},{cy:g} L {cx:g},{cy + r:g} L {cx - r:g},{cy:g} Z"
    raise ValueError(f"Unknown sign {sign!r}")


Point = tuple[float, float]


def rounded(points: list[Point], radius: float = 5.0) -> str:
    """Closed path data through `points` with every corner rounded by about `radius`."""
    count = len(points)
    parts: list[str] = []
    for i, (px, py) in enumerate(points):
        ax, ay = points[i - 1]
        bx, by = points[(i + 1) % count]
        da = max(((ax - px) ** 2 + (ay - py) ** 2) ** 0.5, 1e-9)
        db = max(((bx - px) ** 2 + (by - py) ** 2) ** 0.5, 1e-9)
        ra, rb = min(radius, da / 2) / da, min(radius, db / 2) / db
        p1 = (px + (ax - px) * ra, py + (ay - py) * ra)
        p2 = (px + (bx - px) * rb, py + (by - py) * rb)
        parts.append(f"{'M' if i == 0 else 'L'} {p1[0]:.2f},{p1[1]:.2f}")
        parts.append(f"Q {px:.2f},{py:.2f} {p2[0]:.2f},{p2[1]:.2f}")
    return " ".join(parts) + " Z"
