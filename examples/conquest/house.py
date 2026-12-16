"""The house: produces foot soldiers. Three levels in one switch group.

Spec: ``docs/conquest-game-style.md`` (sections 2, 3, 5.1 and 6). Canvas 256 x 256 design px,
anchor at the middle of the plot, (128, 208). Level 1: wooden cottage with a thatch roof and a
small flag. Level 2: stone base, timber upper wall, faction tile roof, shutters. Level 3: two
storeys, gold trim and ridge, a dormer and the big banner. A neutral house keeps thatch on every
level and flies a white rag.

    from house import build_house
    build_house(api, "blue")
"""

from __future__ import annotations

from typing import Any

from palette import (
    FACTIONS,
    GOLD,
    METAL,
    OPENING,
    ROAD,
    SIGNS,
    STONE,
    THATCH,
    WOOD,
    Point,
    Tones,
    fill,
    line,
    outlined,
    rounded,
    shadow,
    sign_path,
    solid,
)

WIDTH = HEIGHT = 256
ANCHOR = (128.0, 208.0)
CX = 128.0
LEVELS = ("level_1", "level_2", "level_3")
PLASTER = "#f6eedd"
RAG = "#f4f1ea"


class _Draw:
    """Shape helpers that collect the ids of one level."""

    def __init__(self, api: Any) -> None:
        self.api = api
        self.ids: list[str] = []

    def path(self, name: str, d: str, style: dict[str, Any]) -> str:
        node = self.api.create_path(d, name=name, style=style)["id"]
        self.ids.append(node)
        return node

    def poly(self, name: str, points: list[Point], style: dict[str, Any], r: float = 5) -> str:
        return self.path(name, rounded(points, r), style)

    def rect(
        self, name: str, x: float, y: float, w: float, h: float, style: dict[str, Any], r: float = 2
    ) -> str:
        node = self.api.create_rect(x, y, w, h, rx=r, name=name, style=style)["id"]
        self.ids.append(node)
        return node

    def circle(self, name: str, cx: float, cy: float, r: float, style: dict[str, Any]) -> str:
        node = self.api.create_ellipse(cx, cy, r, r, name=name, style=style)["id"]
        self.ids.append(node)
        return node

    # Building parts -------------------------------------------------------------------------

    def wall(
        self,
        name: str,
        top: float,
        bottom: float,
        top_hw: float,
        bottom_hw: float,
        tones: Tones,
        color: str | None = None,
    ) -> None:
        """A slightly tapered front wall with a lit left edge and a shaded right edge."""
        self.poly(
            name,
            [
                (CX - bottom_hw, bottom),
                (CX + bottom_hw, bottom),
                (CX + top_hw, top),
                (CX - top_hw, top),
            ],
            outlined(color or tones.base, tones.outline),
            4,
        )
        inset = 2.5
        self.poly(
            f"{name}_light",
            [
                (CX - bottom_hw + inset, bottom - inset),
                (CX - bottom_hw + 12, bottom - inset),
                (CX - top_hw + 11, top + inset),
                (CX - top_hw + inset, top + inset),
            ],
            fill(tones.light),
            1.5,
        )
        self.poly(
            f"{name}_shade",
            [
                (CX + bottom_hw - 13, bottom - inset),
                (CX + bottom_hw - inset, bottom - inset),
                (CX + top_hw - inset, top + inset),
                (CX + top_hw - 11, top + inset),
            ],
            fill(tones.shade),
            1.5,
        )

    def roof(
        self,
        name: str,
        top: float,
        bottom: float,
        top_hw: float,
        bottom_hw: float,
        tones: Tones,
        tiles: bool,
    ) -> None:
        """The front slope seen from above: a trapezoid, eave band, tiles or thatch strokes."""
        corners = [
            (CX - bottom_hw, bottom),
            (CX + bottom_hw, bottom),
            (CX + top_hw, top),
            (CX - top_hw, top),
        ]
        self.poly(name, corners, solid(tones), 7)

        def left(y: float) -> float:
            return CX - top_hw - (CX - top_hw - (CX - bottom_hw)) * (y - top) / (bottom - top)

        self.poly(
            f"{name}_light",
            [
                (left(top + 3) + 3, top + 3),
                (CX - top_hw * 0.45, top + 3),
                (CX - bottom_hw * 0.55, bottom - 10),
                (left(bottom - 10) + 4, bottom - 10),
            ],
            fill(tones.light),
            3,
        )
        rows = int((bottom - top - 16) // 13)
        for i in range(rows):
            y = top + 13 + i * 13
            x0, x1 = left(y) + 6, 2 * CX - left(y) - 6
            if tiles:
                count = max(1, round((x1 - x0) / 12))
                step = (x1 - x0) / count
                d = f"M {x0:.1f},{y:.1f} " + " ".join(
                    f"a {step / 2:.2f},4.5 0 0 0 {step:.2f},0" for _ in range(count)
                )
                self.path(f"{name}_tiles_{i}", d, line(tones.shade))
            else:
                for j, x in enumerate(range(int(x0 + 8), int(x1 - 6), 17)):
                    off = 6 if i % 2 else 0
                    self.path(
                        f"{name}_straw_{i}_{j}",
                        f"M {x + off:.1f},{y - 4:.1f} q 2,5 0,9",
                        line(tones.shade),
                    )
        self.poly(
            f"{name}_eave",
            [
                (CX - bottom_hw + 2, bottom - 7),
                (CX + bottom_hw - 2, bottom - 7),
                (CX + bottom_hw - 1, bottom - 1.5),
                (CX - bottom_hw + 1, bottom - 1.5),
            ],
            fill(tones.shade),
            2.5,
        )

    def window(
        self, name: str, x: float, y: float, w: float, h: float, shutters: Tones | None = None
    ) -> None:
        if shutters is not None:
            self.rect(f"{name}_shutter_l", x - 7, y - 1, 7, h + 2, solid(shutters, 2), 1.5)
            self.rect(f"{name}_shutter_r", x + w, y - 1, 7, h + 2, solid(shutters, 2), 1.5)
        self.rect(name, x, y, w, h, outlined(OPENING, WOOD.outline, 2.5), 3)
        self.rect(f"{name}_glint", x + 2.5, y + 2.5, 3, h * 0.45, fill("#ffffff40"), 1.5)
        self.rect(f"{name}_sill", x - 2, y + h - 1, w + 4, 4, solid(WOOD, 2), 2)

    def door(self, name: str, x: float, bottom: float, w: float, h: float, tones: Tones) -> None:
        r = w / 2
        self.path(
            name,
            f"M {x:g},{bottom:g} V {bottom - h + r:g} A {r:g},{r:g} 0 0 1 {x + w:g},"
            f"{bottom - h + r:g} V {bottom:g} Z",
            outlined(tones.shade, tones.outline),
        )
        self.path(
            f"{name}_plank", f"M {x + r:g},{bottom - h + 3:g} V {bottom - 2:g}", line(tones.outline)
        )
        self.circle(f"{name}_knob", x + w - 5, bottom - h * 0.42, 1.9, fill(GOLD.base))

    def chimney(self, name: str, x: float, top: float, bottom: float, w: float = 15) -> None:
        self.rect(name, x, top, w, bottom - top, solid(STONE), 2)
        self.rect(f"{name}_shade", x + w - 5, top + 2, 3.5, bottom - top - 4, fill(STONE.shade), 1)
        self.rect(f"{name}_cap", x - 3, top - 5, w + 6, 7, outlined(STONE.light, STONE.outline), 3)

    def flag(
        self,
        name: str,
        pole_x: float,
        foot: float,
        top: float,
        w: float,
        h: float,
        tones: Tones,
        sign: str | None,
    ) -> None:
        self.rect(f"{name}_pole", pole_x - 2, top, 4, foot - top, solid(WOOD, 1.5), 2)
        self.circle(f"{name}_knob", pole_x, top - 1, 3.2, solid(GOLD, 1.5))
        x0, y0 = pole_x + 2, top + 3
        if sign is None:  # neutral: a white rag with a torn edge
            self.path(
                f"{name}_rag",
                f"M {x0:g},{y0:g} L {x0 + w * 0.95:g},{y0 + 3:g} L {x0 + w * 0.72:g},"
                f"{y0 + h * 0.45:g} L {x0 + w:g},{y0 + h * 0.85:g} L {x0:g},{y0 + h:g} Z",
                outlined(RAG, tones.outline, 2.5),
            )
            return
        q = w / 4
        self.path(
            f"{name}_flag",
            f"M {x0:g},{y0:g} Q {x0 + q:g},{y0 - 4:g} {x0 + 2 * q:g},{y0:g} "
            f"Q {x0 + 3 * q:g},{y0 + 4:g} {x0 + w:g},{y0:g} "
            f"L {x0 + w - 6:g},{y0 + h / 2:g} L {x0 + w:g},{y0 + h:g} "
            f"Q {x0 + 3 * q:g},{y0 + h + 4:g} {x0 + 2 * q:g},{y0 + h:g} "
            f"Q {x0 + q:g},{y0 + h - 4:g} {x0:g},{y0 + h:g} Z",
            solid(tones, 2.5),
        )
        self.path(
            f"{name}_flag_light",
            f"M {x0 + 2:g},{y0 + 3:g} Q {x0 + q:g},{y0:g} {x0 + 2 * q - 2:g},{y0 + 3:g} "
            f"L {x0 + 2 * q - 2:g},{y0 + h * 0.35:g} L {x0 + 2:g},{y0 + h * 0.35:g} Z",
            fill(tones.light),
        )
        self.path(
            f"{name}_sign",
            sign_path(sign, x0 + w * 0.45, y0 + h / 2, min(w, h) * 0.22),
            fill("#ffffff"),
        )

    def stones(self, name: str, spots: list[tuple[float, float, float]]) -> None:
        for i, (x, y, w) in enumerate(spots):
            self.rect(f"{name}_{i}", x, y, w, 6, fill(STONE.shade), 3)


def _level_1(api: Any, tint: Tones, sign: str | None) -> list[str]:
    d = _Draw(api)
    d.roof("roof_1", 106, 160, 30, 54, THATCH, tiles=False)
    # The owner shows on the thatch too: a ridge in the faction colour (thatch when neutral).
    d.rect("ridge_1", 94, 98, 68, 13, solid(THATCH if sign is None else tint, 2.5), 4.5)
    d.chimney("chimney_1", 142, 92, 118)
    d.flag("flag_1", 104, 112, 58, 30, 20, tint, sign)
    d.wall("wall_1", 152, 204, 33, 38, WOOD)
    for i, x in enumerate((112.0, 144.0)):
        d.path(f"plank_1_{i}", f"M {x:g},162 V 201", line(WOOD.shade))
    d.window("window_1_l", 97, 168, 14, 13)
    d.window("window_1_r", 145, 168, 14, 13)
    d.door("door_1", 117, 204, 22, 30, WOOD)
    d.roof("eave_1", 148, 160, 51, 54, THATCH, tiles=False)
    return d.ids


def _level_2(api: Any, tint: Tones, sign: str | None) -> list[str]:
    d = _Draw(api)
    roof = THATCH if sign is None else tint
    d.roof("roof_2", 82, 146, 30, 56, roof, tiles=sign is not None)
    d.chimney("chimney_2", 146, 62, 96)
    d.flag("flag_2", 108, 88, 28, 36, 24, tint, sign)
    d.wall("upper_2", 136, 176, 33, 36, WOOD, PLASTER)
    for i, (x0, x1) in enumerate(((95.0, 128.0), (128.0, 161.0))):
        d.path(f"beam_2_{i}", f"M {x0:g},140 L {x1:g},174", line(WOOD.base, 4))
    shutters = None if sign is None else tint
    d.window("window_2_l", 100, 151, 15, 14, shutters)
    d.window("window_2_r", 141, 151, 15, 14, shutters)
    d.rect("beam_2_top", 92, 134, 72, 6, solid(WOOD, 2), 2)
    d.wall("base_2", 176, 204, 38, 40, STONE)
    d.stones("stone_2", [(94, 182, 12), (150, 186, 10), (100, 195, 9), (146, 196, 13)])
    d.rect("beam_2_mid", 89, 172, 78, 7, solid(WOOD, 2), 2)
    d.door("door_2", 116, 204, 24, 26, WOOD)
    d.roof("eave_2", 137, 146, 54, 56, roof, tiles=False)
    return d.ids


def _level_3(api: Any, tint: Tones, sign: str | None) -> list[str]:
    d = _Draw(api)
    roof = THATCH if sign is None else tint
    d.roof("roof_3", 68, 136, 32, 60, roof, tiles=sign is not None)
    d.chimney("chimney_3", 154, 48, 86)
    d.flag("flag_3", 128, 66, 6, 44, 30, tint, sign)
    # Dormer on the roof.
    d.poly("dormer_3", [(114, 116), (142, 116), (142, 98), (128, 86), (114, 98)], solid(roof), 3)
    d.window("dormer_window_3", 121, 100, 14, 13)
    d.wall("upper_3", 128, 168, 36, 39, WOOD, PLASTER)
    for i, x in enumerate((110.0, 146.0)):
        d.path(f"post_3_{i}", f"M {x:g},136 V 166", line(WOOD.base, 4))
    shutters = None if sign is None else tint
    for i, x in enumerate((95.0, 121.0, 147.0)):
        d.window(f"window_3_up_{i}", x, 141, 14, 14, shutters if i != 1 else None)
    d.rect("beam_3_top", 90, 126, 76, 6, solid(WOOD, 2), 2)
    d.wall("base_3", 168, 204, 42, 44, STONE)
    d.stones("stone_3", [(90, 186, 12), (156, 180, 11), (96, 196, 9), (150, 195, 13)])
    d.window("window_3_l", 100, 176, 14, 13)
    d.window("window_3_r", 142, 176, 14, 13)
    d.door("door_3", 115, 204, 26, 30, WOOD)
    d.rect("trim_3", 84, 164, 88, 7, solid(GOLD, 2), 3.5)
    d.roof("eave_3", 127, 136, 58, 60, roof, tiles=False)
    d.rect("ridge_3", 92, 62, 72, 9, solid(GOLD, 2), 4.5)
    for i, x in enumerate((92.0, 164.0)):
        d.circle(f"finial_3_{i}", x, 62, 4, solid(GOLD, 2))
    # A lantern by the door.
    d.rect("lantern_3", 145, 182, 7, 10, outlined("#ffd45a", METAL.outline, 2), 2)
    return d.ids


def build_house(api: Any, faction: str = "blue") -> dict[str, str]:
    """Draw and rig the house on a new page; returns the ids of the plot, shadow and levels."""
    tint = FACTIONS[faction]
    sign = SIGNS.get(faction)  # None for neutral
    api.new_project(WIDTH, HEIGHT, discard_changes=True)
    plot = api.create_ellipse(
        128, 206, 82, 36, name="plot", style=outlined(ROAD.base, ROAD.shade, 3)
    )["id"]
    api.create_ellipse(128, 200, 70, 22, name="plot_light", style=fill(ROAD.light))
    shade = api.create_ellipse(134, 207, 62, 19, name="shadow", style=shadow())["id"]
    levels = [
        api.group(build(api, tint, sign), name=name)["id"]
        for name, build in zip(LEVELS, (_level_1, _level_2, _level_3), strict=True)
    ]
    group = api.group(levels, name="levels")["id"]
    api.make_switch([group])
    api.show_switch_child(LEVELS[0])
    api.create_rect(126, 2, 4, 4, name="fx_anchor", style={"fill": "none", "stroke": "none"})

    api.create_skeleton("House")
    api.add_bone("root", start=list(ANCHOR), end=[128, 120])
    api.bind([group], "root")
    return {"plot": plot, "shadow": shade, "levels": group}


def add_house_animations(api: Any) -> None:
    """`produce`: a soft squash and stretch when a soldier comes out (6 frames, once)."""
    api.create_animation("produce", fps=12, length=6, loop=False)
    for frame, along, across in ((0, 1, 1), (1, 0.93, 1.04), (3, 1.05, 0.97), (5, 1, 1)):
        api.key_bones("produce", frame, {"root": {"scale_x": along, "scale_y": across}})
