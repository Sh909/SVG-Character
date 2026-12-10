"""The flat fitness character seen from the side, facing right (``docs/character-style.md``).

Same palette, proportions and floor as the front view (``character.py``). The far arm and leg
are a shade darker, so the two sides read apart; feet have their own bones so shoes can stay flat
on the floor in squats and lunges. Bones: ``hips`` (root) → ``spine`` → ``head``;
``upper_arm_near/far`` → ``forearm_near/far``; ``thigh_near/far`` → ``shin_near/far`` →
``foot_near/far``.
"""

from __future__ import annotations

from typing import Any

from character import (
    ACCENT,
    HAIR,
    LIGHT_GREY,
    PAGE_HEIGHT,
    PAGE_WIDTH,
    SHOE,
    SHORTS,
    SKIN,
    SKIN_SHADE,
    TOP,
    TOP_SHADE,
    Character,
)

from chareditor.api.editor import EditorApi

Point = tuple[float, float]

SHORTS_FAR = "#2c2c2e"  # the far shorts leg, a shade darker
SHOE_FAR = LIGHT_GREY

HIP = (200, 262)
SHOULDER = (201, 142)
ELBOW, WRIST = (203, 196), (203, 242)
KNEE, ANKLE, TOE = (201, 350), (200, 414), (224, 418)
ARM_WIDTH, FOREARM_WIDTH, LEG_WIDTH = 20, 19, 24


def _fill(color: str) -> dict[str, Any]:
    return {"fill": color, "stroke": "none"}


def build_side_character(api: EditorApi) -> Character:
    """Start a new project with the side-view character at rest, rigged and bound."""
    api.new_project(PAGE_WIDTH, PAGE_HEIGHT, discard_changes=True)

    def limb(name: str, a: Point, b: Point, width: float, color: str) -> str:
        style = {"fill": "none", "stroke": color, "stroke_width": width, "stroke_linecap": "round"}
        return api.create_path(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", name=name, style=style)["id"]

    def path(name: str, d: str, color: str) -> str:
        return api.create_path(d, name=name, style=_fill(color))["id"]

    def pill(name: str, x: float, y: float, w: float, h: float, color: str) -> str:
        r = min(w, h) / 2
        return api.create_rect(x, y, w, h, rx=r, ry=r, name=name, style=_fill(color))["id"]

    def ellipse(name: str, cx: float, cy: float, rx: float, ry: float, color: str) -> str:
        return api.create_ellipse(cx, cy, rx, ry, name=name, style=_fill(color))["id"]

    def shoe(side: str, color: str) -> list[str]:
        return [
            pill(f"shoe_{side}", 186, 404, 46, 27, color),
            pill(f"toe_{side}", 186, 419, 46, 9, LIGHT_GREY if color == SHOE else "#d1d1d6"),
            pill(f"sole_{side}", 185, 426, 48, 8, ACCENT),
        ]

    def shorts_leg(side: str, color: str) -> str:
        return path(f"shorts_leg_{side}",
                    "M 182,250 L 220,250 L 218,304 Q 201,309 184,304 Z", color)  # fmt: skip

    shadow = ellipse("shadow", 205, 440, 52, 8, LIGHT_GREY)

    # Far side, behind the body.
    upper_far = limb("upper_arm_far", SHOULDER, ELBOW, ARM_WIDTH, SKIN_SHADE)
    fore_far = limb("forearm_far", ELBOW, WRIST, FOREARM_WIDTH, SKIN_SHADE)
    hand_far = ellipse("hand_far", 203, 248, 11, 11, SKIN_SHADE)
    thigh_far = limb("thigh_far", HIP, KNEE, LEG_WIDTH, SKIN_SHADE)
    shin_far = limb("shin_far", KNEE, ANKLE, LEG_WIDTH, SKIN_SHADE)
    shoe_far = shoe("far", SHOE_FAR)
    leg_far = shorts_leg("far", SHORTS_FAR)

    # Body.
    neck = pill("neck", 192, 98, 20, 36, SKIN_SHADE)
    top = path(
        "tank_top",
        "M 186,126 L 210,126 C 222,138 228,152 228,172 L 226,236 C 226,243 221,247 214,247 "
        "L 188,247 C 181,247 176,243 176,236 L 175,160 C 175,146 179,134 186,126 Z",
        TOP,
    )
    top_shade = path(
        "tank_top_shade",
        "M 186,126 C 179,134 175,146 175,160 L 176,236 C 176,243 181,247 188,247 L 190,247 "
        "C 186,243 185,238 185,232 L 184,160 C 184,148 186,138 191,128 Z",
        TOP_SHADE,
    )
    strap = path("strap", "M 196,124 L 206,124 L 203,150 L 199,150 Z", TOP)

    # Near leg, then the shorts over its hip.
    thigh_near = limb("thigh_near", HIP, KNEE, LEG_WIDTH, SKIN)
    shin_near = limb("shin_near", KNEE, ANKLE, LEG_WIDTH, SKIN)
    shoe_near = shoe("near", SHOE)
    shorts = path(
        "shorts",
        "M 177,234 L 225,234 C 228,248 229,260 228,272 L 200,278 L 175,272 "
        "C 173,260 174,248 177,234 Z",
        SHORTS,
    )
    leg_near = shorts_leg("near", SHORTS)
    stripe = limb("stripe", (201, 262), (201, 298), 3, ACCENT)

    # Head in profile: no features but the nose's bump and an ear.
    face = ellipse("face", 205, 78, 27, 30, SKIN)
    nose = ellipse("nose", 231, 84, 4.5, 6, SKIN)
    ear = ellipse("ear", 197, 83, 5, 7, SKIN_SHADE)
    hair = path(
        "hair",
        "M 226,62 C 222,50 212,45 200,45 C 184,45 175,58 176,76 C 177,88 181,98 186,104 "
        "C 188,94 190,86 194,78 C 198,68 212,64 226,62 Z",
        HAIR,
    )

    # Near arm on top.
    upper_near = limb("upper_arm_near", SHOULDER, ELBOW, ARM_WIDTH + 1, SKIN)
    fore_near = limb("forearm_near", ELBOW, WRIST, FOREARM_WIDTH + 1, SKIN)
    hand_near = ellipse("hand_near", 203, 248, 12, 12, SKIN)

    api.create_skeleton("Body")
    api.add_bone("hips", start=list(HIP), end=[200, 226])
    api.add_bone("spine", parent="hips", end=[201, 132])
    api.add_bone("head", parent="spine", end=[203, 48])
    for side in ("far", "near"):
        api.add_bone(f"upper_arm_{side}", parent="spine", start=list(SHOULDER), end=list(ELBOW))
        api.add_bone(f"forearm_{side}", parent=f"upper_arm_{side}", end=list(WRIST))
        api.add_bone(f"thigh_{side}", parent="hips", start=list(HIP), end=list(KNEE))
        api.add_bone(f"shin_{side}", parent=f"thigh_{side}", end=list(ANKLE))
        api.add_bone(f"foot_{side}", parent=f"shin_{side}", end=list(TOE))

    api.bind([shorts], "hips")
    api.bind([neck, top, top_shade, strap], "spine")
    api.bind([face, nose, ear, hair], "head")
    api.bind([upper_far], "upper_arm_far")
    api.bind([fore_far, hand_far], "forearm_far")
    api.bind([upper_near], "upper_arm_near")
    api.bind([fore_near, hand_near], "forearm_near")
    api.bind([thigh_far, leg_far], "thigh_far")
    api.bind([shin_far], "shin_far")
    api.bind(shoe_far, "foot_far")
    api.bind([thigh_near, leg_near, stripe], "thigh_near")
    api.bind([shin_near], "shin_near")
    api.bind(shoe_near, "foot_near")
    return Character(shadow=shadow)
