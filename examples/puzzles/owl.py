"""Athena's owl: the Memoji-like blue owl mascot of the science puzzle game.

Original design in the Memoji-like look of ``examples/fitness/character_memoji.py``: big
expressive eyes with catchlights, soft 3D shading (lit, base and shaded tones; light from the
upper left), rounded shapes. Blue feathers, a white facial disc, golden beak and feet, and an olive
sprig on the head as Athena's sign. Spec: ``docs/owl-style.md``.

    from owl import build_owl
    owl = build_owl(api)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Protocol

PAGE_WIDTH, PAGE_HEIGHT = 400, 440
FLOOR = 410

Point = tuple[float, float]
Tones = tuple[str, str, str]

# Lit, base and shaded tone of each material.
FEATHER = ("#74bcff", "#2f86f0", "#1a52b0")
WING = ("#4b98f2", "#236bd0", "#153f90")
TUFT = ("#5aa8f8", "#2a78e0", "#17469c")
DISC = ("#ffffff", "#e6f1ff", "#b9d4f6")
GOLD = ("#ffe08a", "#f5b93a", "#c98516")
IRIS = ("#ffd24f", "#e3870f")
PUPIL = "#1b1d33"
LINE = "#123a80"  # brows, lids, lashes
CHEVRON = "#a8c7f0"
OLIVE_LEAF = ("#a9c95a", "#7d9c35", "#56701f")
OLIVE_STEM = "#5f7a27"
OLIVE_FRUIT = ("#7d8f45", "#4d5e26")

EYE_L, EYE_R = (166.0, 182.0), (234.0, 182.0)


class Api(Protocol):
    """The part of ``chareditor.api.editor.EditorApi`` this module uses."""

    def new_project(self, width: float, height: float, discard_changes: bool) -> Any: ...
    def create_path(self, d: str, name: str, style: dict[str, Any]) -> dict[str, Any]: ...
    def create_ellipse(
        self, cx: float, cy: float, rx: float, ry: float, name: str, style: dict[str, Any]
    ) -> dict[str, Any]: ...
    def set_node(self, ref: str, visible: bool) -> Any: ...
    def create_skeleton(self, name: str) -> Any: ...
    def add_bone(
        self,
        name: str,
        end: list[float],
        start: list[float] | None = None,
        parent: str | None = None,
    ) -> Any: ...
    def bind(self, refs: list[str], bone: str) -> Any: ...


@dataclass(frozen=True)
class Owl:
    """Ids an animation may key besides the bones."""

    shadow: str
    closed_eyes: list[str]  # hidden at rest; shown for a blink
    happy_eyes: list[str]  # hidden at rest; ^ ^ eyes for a celebration


def _stops(*colors: str) -> list[list[Any]]:
    return [[i / (len(colors) - 1), c] for i, c in enumerate(colors)]


def _linear(x1: float, y1: float, x2: float, y2: float, *colors: str) -> dict[str, Any]:
    return {"type": "linear", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "stops": _stops(*colors)}


def _radial(
    cx: float, cy: float, r: float, *colors: str, sx: float = 1.0, sy: float = 1.0
) -> dict[str, Any]:
    transform = [sx, 0, 0, sy, cx - sx * cx, cy - sy * cy]
    return {
        "type": "radial",
        "cx": cx,
        "cy": cy,
        "r": r,
        "stops": _stops(*colors),
        "transform": transform,
    }


def _fill(paint: str | dict[str, Any]) -> dict[str, Any]:
    return {"fill": paint, "stroke": "none"}


def _line(width: float, color: str | dict[str, Any]) -> dict[str, Any]:
    return {"fill": "none", "stroke": color, "stroke_width": width, "stroke_linecap": "round"}


def _mirror(d: str) -> str:
    """Mirror path data with absolute x, y pairs around the page centre (x -> 400 - x)."""
    out: list[str] = []
    for token in d.split():
        if "," in token:
            x, y = token.split(",")
            out.append(f"{PAGE_WIDTH - float(x):g},{y}")
        else:
            out.append(token)
    return " ".join(out)


def _leaf(base: Point, angle: float, length: float, width: float) -> str:
    """A pointed leaf from `base` towards `angle` (degrees, screen)."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    tip = (base[0] + ux * length, base[1] + uy * length)
    mid = (base[0] + ux * length * 0.5, base[1] + uy * length * 0.5)
    c1 = (mid[0] + nx * width, mid[1] + ny * width)
    c2 = (mid[0] - nx * width, mid[1] - ny * width)
    return (
        f"M {base[0]:.1f},{base[1]:.1f} Q {c1[0]:.1f},{c1[1]:.1f} {tip[0]:.1f},{tip[1]:.1f} "
        f"Q {c2[0]:.1f},{c2[1]:.1f} {base[0]:.1f},{base[1]:.1f} Z"
    )


BODY = (
    "M 200,236 C 252,236 276,290 274,336 C 272,382 240,406 200,406 "
    "C 160,406 128,382 126,336 C 124,290 148,236 200,236 Z"
)
BELLY = (
    "M 200,272 C 236,272 250,308 248,342 C 246,378 226,396 200,396 "
    "C 174,396 154,378 152,342 C 150,308 164,272 200,272 Z"
)
WING_L = "M 142,262 C 112,272 102,324 118,366 C 125,382 141,379 147,360 C 157,326 161,288 142,262 Z"
WING_LINES_L = ("M 121,346 Q 131,354 141,343", "M 117,326 Q 129,334 143,322")
TUFT_L = (
    "M 124,132 C 108,112 98,88 98,58 C 108,68 114,72 119,75 C 121,68 124,63 129,58 "
    "C 139,78 153,96 170,106 Z"
)
DISC_PATH = (
    "M 200,146 C 186,128 164,126 146,132 C 118,142 110,180 122,206 "
    "C 134,232 168,242 200,228 C 232,242 266,232 278,206 C 290,180 282,142 254,132 "
    "C 236,126 214,128 200,146 Z"
)
BEAK = "M 189,207 Q 200,201 211,207 Q 208,221 202,232 Q 200,235 198,232 Q 192,221 189,207 Z"
BROW_L = "M 138,141 Q 158,125 187,137"


def build_owl(api: Api) -> Owl:
    """Start a new project with the owl at rest, rigged and bound."""
    api.new_project(PAGE_WIDTH, PAGE_HEIGHT, discard_changes=True)

    def path(name: str, d: str, style: dict[str, Any]) -> str:
        return api.create_path(d, name=name, style=style)["id"]

    def ellipse(
        name: str, cx: float, cy: float, rx: float, ry: float, style: dict[str, Any]
    ) -> str:
        return api.create_ellipse(cx, cy, rx, ry, name=name, style=style)["id"]

    shadow = ellipse(
        "shadow",
        200,
        FLOOR + 2,
        72,
        10,
        _fill(_radial(200, FLOOR + 2, 72, "#00000038", "#00000000", sy=10 / 72)),
    )

    # Body, belly with feather chevrons.
    body = path("body", BODY, _fill(_radial(172, 286, 150, *FEATHER)))
    belly = path("belly", BELLY, _fill(_radial(186, 310, 110, *DISC)))
    chevrons: list[str] = []
    rows = ((302, (186, 214)), (324, (174, 200, 226)), (346, (186, 214)), (368, (174, 200, 226)))
    for row, (y, xs) in enumerate(rows):
        for i, x in enumerate(xs):
            chevrons.append(
                path(
                    f"chevron_{row}{i}",
                    f"M {x - 6},{y} Q {x},{y + 7} {x + 6},{y}",
                    _line(2.6, CHEVRON),
                )
            )

    # Feet: three round toes each, half under the body.
    feet: list[str] = []
    for side, x in (("l", 178), ("r", 222)):
        for i, dx in enumerate((-10, 0, 10)):
            feet.append(
                ellipse(
                    f"toe_{side}{i}",
                    x + dx,
                    FLOOR - 7,
                    7,
                    8.5,
                    _fill(_linear(0, FLOOR - 19, 0, FLOOR, *GOLD)),
                )
            )

    # Wings at the sides, over the body.
    wings: dict[str, list[str]] = {}
    for side, d, lines, light_x in (
        ("l", WING_L, WING_LINES_L, 124),
        ("r", _mirror(WING_L), tuple(map(_mirror, WING_LINES_L)), 262),
    ):
        parts = [path(f"wing_{side}", d, _fill(_radial(light_x, 290, 100, *WING)))]
        parts += [
            path(f"wing_line_{side}{i}", line, _line(2.6, WING[2])) for i, line in enumerate(lines)
        ]
        wings[side] = parts

    # Ear tufts behind the head.
    tuft_l = path("tuft_l", TUFT_L, _fill(_linear(110, 50, 160, 120, *TUFT)))
    tuft_r = path("tuft_r", _mirror(TUFT_L), _fill(_linear(250, 50, 300, 120, *TUFT)))

    # Head, facial disc, cheeks.
    head = ellipse("head", 200, 170, 97, 85, _fill(_radial(168, 128, 160, *FEATHER)))
    head_shine = path(
        "head_shine",
        "M 138,114 Q 166,94 200,91",
        _line(6, _linear(138, 0, 200, 0, "#ffffff00", "#ffffff99", "#ffffff00")),
    )
    disc = path("facial_disc", DISC_PATH, _fill(_radial(184, 160, 120, *DISC)))
    disc_rim = path("facial_disc_rim", DISC_PATH, _line(3, "#9cc0ee"))
    cheeks = [
        ellipse(
            f"cheek_{s}",
            x,
            216,
            13,
            7,
            _fill(_radial(x, 216, 13, "#ff7f9a66", "#ff7f9a00", sy=7 / 13)),
        )
        for s, x in (("l", 136), ("r", 264))
    ]

    # Eyes: the sclera and lid stay on the head; iris, pupil and catchlights follow the gaze.
    whites: list[str] = []
    looking: list[str] = []
    for side, (x, y) in (("l", EYE_L), ("r", EYE_R)):
        whites += [
            ellipse(f"eye_ring_{side}", x, y, 30, 32, _fill(_radial(x - 6, y - 8, 40, *TUFT))),
            ellipse(
                f"eye_{side}",
                x,
                y,
                26,
                28,
                _fill(_radial(x - 6, y - 8, 34, "#ffffff", "#f6f9ff", "#d3e0f2")),
            ),
        ]
        looking += [
            ellipse(
                f"iris_{side}",
                x + 1,
                y + 3,
                20,
                21,
                _fill(_radial(x - 2, y - 2, 21, IRIS[0], IRIS[1])),
            ),
            ellipse(f"pupil_{side}", x + 1, y + 3, 11.5, 12, _fill(PUPIL)),
            ellipse(f"catchlight_{side}", x + 8, y - 6, 5.6, 5.6, _fill("#ffffff")),
            ellipse(f"catchlight_small_{side}", x - 5, y + 9, 2.2, 2.2, _fill("#ffffffcc")),
        ]
    lids = [
        path(f"lid_{side}", f"M {x - 25},{y - 8} Q {x},{y - 48} {x + 25},{y - 8}", _line(3.4, LINE))
        for side, (x, y) in (("l", EYE_L), ("r", EYE_R))
    ]

    beak = path("beak", BEAK, _fill(_radial(196, 210, 26, *GOLD)))
    beak_shine = ellipse("beak_shine", 196, 211, 3.4, 2, _fill("#ffffffaa"))

    def eye_cover(side: str, x: float, y: float) -> str:
        return path(
            f"{side}_cover",
            f"M {x - 31},{y - 12} Q {x},{y - 46} {x + 31},{y - 12} "
            f"L {x + 31},{y + 14} Q {x},{y + 48} {x - 31},{y + 14} Z",
            _fill(_radial(x - 6, y - 10, 40, *DISC)),
        )

    closed_eyes: list[str] = []
    happy_eyes: list[str] = []
    for side, (x, y) in (("l", EYE_L), ("r", EYE_R)):
        closed_eyes += [
            eye_cover(f"closed_eye_{side}", x, y),
            path(
                f"closed_lash_{side}",
                f"M {x - 23},{y + 4} Q {x},{y + 16} {x + 23},{y + 4}",
                _line(3.4, LINE),
            ),
        ]
        happy_eyes += [
            eye_cover(f"happy_eye_{side}", x, y),
            path(
                f"happy_arc_{side}",
                f"M {x - 19},{y + 8} Q {x},{y - 16} {x + 19},{y + 8}",
                _line(5, LINE),
            ),
        ]
    for piece in closed_eyes + happy_eyes:
        api.set_node(piece, visible=False)

    brow_l = path("brow_l", BROW_L, _line(7, LINE))
    brow_r = path("brow_r", _mirror(BROW_L), _line(7, LINE))

    # Athena's olive sprig, tucked on the right of the head.
    sprig = [path("olive_stem", "M 220,98 Q 240,80 266,74", _line(3, OLIVE_STEM))]
    for i, (base, angle) in enumerate(
        (((228, 90), -95), ((236, 84), -20), ((246, 79), -110), ((254, 76), -30), ((262, 75), -75))
    ):
        sprig.append(
            path(
                f"olive_leaf_{i}",
                _leaf(base, angle, 21, 6.5),
                _fill(_linear(base[0] - 6, base[1] - 12, base[0] + 6, base[1] + 4, *OLIVE_LEAF)),
            )
        )
    sprig += [
        ellipse(f"olive_{i}", x, y, 4.6, 5.6, _fill(_radial(x - 1.5, y - 2, 6, *OLIVE_FRUIT)))
        for i, (x, y) in enumerate(((242, 93), (252, 89)))
    ]

    # Skeleton.
    api.create_skeleton("Owl")
    api.add_bone("root", start=[200, FLOOR], end=[200, FLOOR - 30])
    api.add_bone("body", parent="root", start=[200, 400], end=[200, 250])
    api.add_bone("head", parent="body", start=[200, 250], end=[200, 90])
    api.add_bone("gaze", parent="head", start=[200, 182], end=[200, 168])
    api.add_bone("brow_l", parent="head", start=[187, 137], end=[138, 141])
    api.add_bone("brow_r", parent="head", start=[213, 137], end=[262, 141])
    api.add_bone("tuft_l", parent="head", start=[142, 112], end=[114, 50])
    api.add_bone("tuft_r", parent="head", start=[258, 112], end=[286, 50])
    api.add_bone("wing_l", parent="body", start=[142, 266], end=[124, 362])
    api.add_bone("wing_r", parent="body", start=[258, 266], end=[276, 362])

    api.bind(feet, "root")
    api.bind([body, belly, *chevrons], "body")
    api.bind(
        [
            head,
            head_shine,
            disc,
            disc_rim,
            *cheeks,
            *whites,
            *lids,
            beak,
            beak_shine,
            *closed_eyes,
            *happy_eyes,
            *sprig,
        ],
        "head",
    )
    api.bind(looking, "gaze")
    api.bind([brow_l], "brow_l")
    api.bind([brow_r], "brow_r")
    api.bind([tuft_l], "tuft_l")
    api.bind([tuft_r], "tuft_r")
    api.bind(wings["l"], "wing_l")
    api.bind(wings["r"], "wing_r")
    return Owl(shadow=shadow, closed_eyes=closed_eyes, happy_eyes=happy_eyes)
