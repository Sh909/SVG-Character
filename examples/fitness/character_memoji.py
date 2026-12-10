"""A Memoji-like variant of the fitness character: big head, expressive face, soft 3D shading.

An experiment beside the chosen flat style (``character.py``, ``docs/character-style.md``),
which stays the one the app uses. Same outfit and the same bone names, so ``symmetric_pose``
and the exercise animations work on both.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from chareditor.api.editor import EditorApi

PAGE_WIDTH, PAGE_HEIGHT = 400, 440

Point = tuple[float, float]

# Light comes from the upper left: each colour has a lit, a base and a shaded tone.
SKIN = ("#ffd9bf", "#f5c5a3", "#dc9f7b")
HAIR = ("#7a5238", "#4e3222", "#2e1c12")
TOP = ("#5cb2ff", "#0a84ff", "#0060c4")
SHORTS = ("#606064", "#3a3a3c", "#1f1f21")
SHOE = ("#ffffff", "#f2f2f7", "#c7c7cc")
ACCENT = "#30d158"
IRIS = ("#8a5a33", "#4a2c16")
LIP = "#a33a3f"

L_SHOULDER, L_ELBOW, L_WRIST = (170, 190), (164, 230), (161, 266)
R_SHOULDER, R_ELBOW, R_WRIST = (230, 190), (236, 230), (239, 266)
L_HIP, L_KNEE, L_ANKLE = (185, 288), (183, 345), (181, 392)
R_HIP, R_KNEE, R_ANKLE = (215, 288), (217, 345), (219, 392)


@dataclass(frozen=True)
class MemojiCharacter:
    """Ids an animation may key besides the bones."""

    shadow: str
    closed_eyes: list[str]  # hidden at rest; shown for a blink


def _stops(*colors: str) -> list[list[Any]]:
    return [[i / (len(colors) - 1), c] for i, c in enumerate(colors)]


def _linear(x1: float, y1: float, x2: float, y2: float, *colors: str) -> dict[str, Any]:
    return {"type": "linear", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "stops": _stops(*colors)}


def _radial(cx: float, cy: float, r: float, *colors: str, sx: float = 1.0,
            sy: float = 1.0) -> dict[str, Any]:  # fmt: skip
    transform = [sx, 0, 0, sy, cx - sx * cx, cy - sy * cy]
    return {"type": "radial", "cx": cx, "cy": cy, "r": r, "stops": _stops(*colors),
            "transform": transform}  # fmt: skip


def _fill(paint: str | dict[str, Any]) -> dict[str, Any]:
    return {"fill": paint, "stroke": "none"}


def _line(width: float, color: str | dict[str, Any]) -> dict[str, Any]:
    return {"fill": "none", "stroke": color, "stroke_width": width, "stroke_linecap": "round"}


def _across(a: Point, b: Point, width: float, tones: tuple[str, str, str]) -> dict[str, Any]:
    """A gradient across a limb from its lit side to its shaded side: it reads as a cylinder."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    nx, ny = (b[1] - a[1]) / length, -(b[0] - a[0]) / length
    if nx > 0:  # the lit side faces left
        nx, ny = -nx, -ny
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    half = width / 2
    return _linear(mx + nx * half, my + ny * half, mx - nx * half, my - ny * half,
                   tones[0], tones[1], tones[1], tones[2])  # fmt: skip


def build_memoji_character(api: EditorApi) -> MemojiCharacter:
    """Start a new project with the Memoji-like character at rest, rigged and bound."""
    api.new_project(PAGE_WIDTH, PAGE_HEIGHT, discard_changes=True)

    def path(name: str, d: str, style: dict[str, Any]) -> str:
        return api.create_path(d, name=name, style=style)["id"]

    def ellipse(name: str, cx: float, cy: float, rx: float, ry: float,
                style: dict[str, Any]) -> str:  # fmt: skip
        return api.create_ellipse(cx, cy, rx, ry, name=name, style=style)["id"]

    def pill(name: str, x: float, y: float, w: float, h: float, style: dict[str, Any]) -> str:
        r = min(w, h) / 2
        return api.create_rect(x, y, w, h, rx=r, ry=r, name=name, style=style)["id"]

    def limb(name: str, a: Point, b: Point, width: float, tones: tuple[str, str, str]) -> str:
        d = f"M {a[0]},{a[1]} L {b[0]},{b[1]}"
        return path(name, d, {**_line(width, _across(a, b, width, tones))})

    # Soft contact shadow.
    shadow = ellipse(
        "shadow", 200, 418, 54, 9, _fill(_radial(200, 418, 54, "#00000038", "#00000000", sy=9 / 54))
    )

    # Legs and sneakers.
    thigh_l = limb("thigh_l", L_HIP, L_KNEE, 22, SKIN)
    shin_l = limb("shin_l", L_KNEE, L_ANKLE, 21, SKIN)
    thigh_r = limb("thigh_r", R_HIP, R_KNEE, 22, SKIN)
    shin_r = limb("shin_r", R_KNEE, R_ANKLE, 21, SKIN)
    shoe_paint = _fill(_linear(0, 384, 0, 414, *SHOE))
    shoe_l = [pill("shoe_l", 164, 384, 34, 30, shoe_paint),
              pill("sole_l", 163, 408, 36, 9, _fill(ACCENT)),
              path("laces_l", "M 173,392 L 185,390", _line(2.5, "#c7c7cc"))]  # fmt: skip
    shoe_r = [pill("shoe_r", 202, 384, 34, 30, shoe_paint),
              pill("sole_r", 201, 408, 36, 9, _fill(ACCENT)),
              path("laces_r", "M 215,390 L 227,392", _line(2.5, "#c7c7cc"))]  # fmt: skip

    # Shorts.
    shorts_paint = _fill(_linear(164, 0, 236, 0, *SHORTS))
    leg_l = [path("shorts_leg_l", "M 166,276 L 202,282 L 201,318 Q 184,322 164,316 Z",
                  shorts_paint),
             path("stripe_l", "M 169,286 L 167,312", _line(3, ACCENT))]  # fmt: skip
    leg_r = [path("shorts_leg_r", "M 234,276 L 198,282 L 199,318 Q 216,322 236,316 Z",
                  shorts_paint),
             path("stripe_r", "M 231,286 L 233,312", _line(3, ACCENT))]  # fmt: skip
    shorts = path("shorts", "M 170,258 L 230,258 C 232,268 234,278 235,290 L 200,298 "
                  "L 165,290 C 166,278 168,268 170,258 Z", shorts_paint)  # fmt: skip

    # Neck, shoulders and tank top.
    neck = pill("neck", 189, 158, 22, 30, _fill(_linear(189, 0, 211, 0, "#e9b08b", "#cf926c")))
    chest = path(
        "chest",
        "M 184,176 L 216,176 L 236,194 L 234,216 L 166,216 L 164,194 Z",
        _fill(_linear(164, 0, 236, 0, *SKIN)),
    )
    top = path(
        "tank_top",
        "M 176,182 L 187,182 Q 200,198 213,182 L 224,182 C 228,194 233,202 235,212 "
        "L 231,256 C 231,264 225,268 217,268 L 183,268 C 175,268 169,264 169,256 "
        "L 165,212 C 167,202 172,194 176,182 Z",
        _fill(_linear(165, 0, 235, 0, TOP[0], TOP[1], TOP[1], TOP[2])),
    )
    collar = path("collar", "M 187,182 Q 200,198 213,182", _line(3, "#3d9dff"))

    # Head: ears, face, features, hair.
    ear_l = ellipse("ear_l", 150, 120, 9, 13, _fill(_radial(147, 116, 14, *SKIN)))
    ear_r = ellipse("ear_r", 250, 120, 9, 13, _fill(_radial(247, 116, 14, *SKIN)))
    face = ellipse("face", 200, 112, 51, 57, _fill(_radial(184, 92, 82, *SKIN)))
    cheeks = [ellipse(f"cheek_{s}", x, 142, 12, 7,
                      _fill(_radial(x, 142, 12, "#ff7f8a59", "#ff7f8a00", sy=7 / 12)))
              for s, x in (("l", 167), ("r", 233))]  # fmt: skip

    eyes: list[str] = []
    for side, x in (("l", 181), ("r", 219)):
        eyes += [
            ellipse(f"eye_{side}", x, 117, 10.5, 12.5, _fill("#ffffff")),
            ellipse(
                f"iris_{side}", x + 1, 119, 7.5, 8, _fill(_radial(x + 1, 117, 8, IRIS[0], IRIS[1]))
            ),
            ellipse(f"pupil_{side}", x + 1, 119, 3.6, 3.8, _fill("#1a1a1a")),
            ellipse(f"catchlight_{side}", x + 4, 115, 2.4, 2.4, _fill("#ffffff")),
            path(
                f"lid_{side}", f"M {x - 11},{114} Q {x},{101} {x + 11},{114}", _line(2.6, "#3b2618")
            ),
        ]
    brows = [path("brow_l", "M 168,98 Q 179,90 192,95", _line(5, HAIR[1])),
             path("brow_r", "M 208,95 Q 221,90 232,98", _line(5, HAIR[1]))]  # fmt: skip
    nose = [ellipse("nose", 200, 135, 7, 5, _fill(_radial(200, 137, 8, SKIN[2], "#dc9f7b00"))),
            ellipse("nose_light", 198, 131, 3, 2, _fill("#ffffff80"))]  # fmt: skip
    mouth = [path("mouth", "M 183,147 C 189,163 211,163 217,147 C 206,151 194,151 183,147 Z",
                  _fill(LIP)),
             path("teeth", "M 186,148.6 C 194,151.5 206,151.5 214,148.6 L 213,152 "
                  "C 205,154 195,154 187,152 Z", _fill("#ffffff"))]  # fmt: skip

    closed_eyes = [
        path(f"closed_eye_{side}", f"M {x - 12},{105} Q {x},{99} {x + 12},{105} L {x + 12},{121} "
             f"Q {x},{126} {x - 12},{121} Z", _fill(SKIN[1]))
        for side, x in (("l", 181), ("r", 219))
    ] + [
        path(f"closed_lash_{side}", f"M {x - 11},{118} Q {x},{125} {x + 11},{118}",
             _line(2.6, "#3b2618"))
        for side, x in (("l", 181), ("r", 219))
    ]  # fmt: skip
    for piece in closed_eyes:
        api.set_node(piece, visible=False)

    hair = path("hair",
                "M 148,116 C 140,66 168,38 202,38 C 238,38 264,64 252,116 "
                "C 249,98 243,86 234,79 C 224,90 206,86 196,78 C 186,88 168,88 160,84 "
                "C 154,92 150,102 148,116 Z",
                _fill(_linear(150, 40, 250, 116, *HAIR)))  # fmt: skip
    shine = _linear(176, 0, 218, 0, "#a5795a00", "#a5795acc", "#a5795a00")
    hair_shine = path("hair_shine", "M 176,52 Q 196,44 218,50", _line(5, shine))

    # Arms on top.
    upper_l = limb("upper_arm_l", L_SHOULDER, L_ELBOW, 18, SKIN)
    fore_l = limb("forearm_l", L_ELBOW, L_WRIST, 17, SKIN)
    hand_l = ellipse("hand_l", 160, 272, 11, 11, _fill(_radial(156, 267, 15, *SKIN)))
    upper_r = limb("upper_arm_r", R_SHOULDER, R_ELBOW, 18, SKIN)
    fore_r = limb("forearm_r", R_ELBOW, R_WRIST, 17, SKIN)
    hand_r = ellipse("hand_r", 240, 272, 11, 11, _fill(_radial(236, 267, 15, *SKIN)))

    # Skeleton: the same bone names as the flat character.
    api.create_skeleton("Body")
    api.add_bone("hips", start=[200, 288], end=[200, 258])
    api.add_bone("spine", parent="hips", end=[200, 180])
    api.add_bone("head", parent="spine", end=[200, 52])
    api.add_bone("upper_arm_l", parent="spine", start=list(L_SHOULDER), end=list(L_ELBOW))
    api.add_bone("forearm_l", parent="upper_arm_l", end=list(L_WRIST))
    api.add_bone("upper_arm_r", parent="spine", start=list(R_SHOULDER), end=list(R_ELBOW))
    api.add_bone("forearm_r", parent="upper_arm_r", end=list(R_WRIST))
    api.add_bone("thigh_l", parent="hips", start=list(L_HIP), end=list(L_KNEE))
    api.add_bone("shin_l", parent="thigh_l", end=list(L_ANKLE))
    api.add_bone("thigh_r", parent="hips", start=list(R_HIP), end=list(R_KNEE))
    api.add_bone("shin_r", parent="thigh_r", end=list(R_ANKLE))

    api.bind([shorts], "hips")
    api.bind([chest, top, collar, neck], "spine")
    api.bind([ear_l, ear_r, face, *cheeks, *eyes, *brows, *nose, *mouth, *closed_eyes, hair,
              hair_shine], "head")  # fmt: skip
    api.bind([upper_l], "upper_arm_l")
    api.bind([fore_l, hand_l], "forearm_l")
    api.bind([upper_r], "upper_arm_r")
    api.bind([fore_r, hand_r], "forearm_r")
    api.bind([thigh_l, *leg_l], "thigh_l")
    api.bind([shin_l, *shoe_l], "shin_l")
    api.bind([thigh_r, *leg_r], "thigh_r")
    api.bind([shin_r, *shoe_r], "shin_r")
    return MemojiCharacter(shadow=shadow, closed_eyes=closed_eyes)
