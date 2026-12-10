"""The fitness character in the chosen flat iOS style: art, skeleton and bindings.

Every exercise builds this same character and adds its own animation (see
``jumping_jacks.py``). The style rules are in ``docs/character-style.md``: keep both in step.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from chareditor.api.editor import EditorApi

PAGE_WIDTH, PAGE_HEIGHT = 400, 480

# Palette: iOS system colours, solid, no gradients or transparency.
SKIN = "#f5c5a3"
SKIN_SHADE = "#e3a986"  # neck, ears
HAIR = "#2c2c2e"
TOP = "#0a84ff"  # system blue
TOP_SHADE = "#0068d6"  # the right side of the tank top
SHORTS = "#3a3a3c"  # graphite
ACCENT = "#30d158"  # system green: shorts stripes, soles
SHOE = "#ffffff"
LIGHT_GREY = "#e5e5ea"  # toe caps, floor shadow

Point = tuple[float, float]

# Joints at rest (page units), left and right as seen on screen.
L_SHOULDER, L_ELBOW, L_WRIST = (171, 142), (163, 196), (159, 244)
R_SHOULDER, R_ELBOW, R_WRIST = (229, 142), (237, 196), (241, 244)
L_HIP, L_KNEE, L_ANKLE = (186, 262), (184, 350), (183, 418)
R_HIP, R_KNEE, R_ANKLE = (214, 262), (216, 350), (217, 418)

ARM_WIDTH, FOREARM_WIDTH, LEG_WIDTH = 21, 20, 24


@dataclass(frozen=True)
class Character:
    """Ids of the pieces an animation may key besides the bones."""

    shadow: str


def _fill(color: str) -> dict[str, Any]:
    return {"fill": color, "stroke": "none"}


def _limb(api: EditorApi, name: str, a: Point, b: Point, width: float, color: str = SKIN) -> str:
    """A capsule: a round-capped stroke, so a joint turning around its centre shows no seam."""
    style = {"fill": "none", "stroke": color, "stroke_width": width, "stroke_linecap": "round"}
    return api.create_path(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", name=name, style=style)["id"]


def _path(api: EditorApi, name: str, d: str, color: str) -> str:
    return api.create_path(d, name=name, style=_fill(color))["id"]


def _pill(api: EditorApi, name: str, x: float, y: float, w: float, h: float, color: str) -> str:
    r = min(w, h) / 2
    return api.create_rect(x, y, w, h, rx=r, ry=r, name=name, style=_fill(color))["id"]


def _ellipse(api: EditorApi, name: str, cx: float, cy: float, rx: float, ry: float,
             color: str) -> str:  # fmt: skip
    return api.create_ellipse(cx, cy, rx, ry, name=name, style=_fill(color))["id"]


def build_character(api: EditorApi) -> Character:
    """Start a new project with the character at rest, rigged and bound."""
    api.new_project(PAGE_WIDTH, PAGE_HEIGHT, discard_changes=True)

    # Art, back to front.
    shadow = _ellipse(api, "shadow", 200, 440, 52, 8, LIGHT_GREY)

    thigh_l = _limb(api, "thigh_l", L_HIP, L_KNEE, LEG_WIDTH)
    shin_l = _limb(api, "shin_l", L_KNEE, L_ANKLE, LEG_WIDTH)
    thigh_r = _limb(api, "thigh_r", R_HIP, R_KNEE, LEG_WIDTH)
    shin_r = _limb(api, "shin_r", R_KNEE, R_ANKLE, LEG_WIDTH)

    shoe_l = _pill(api, "shoe_l", 166, 406, 33, 27, SHOE)
    shoe_r = _pill(api, "shoe_r", 201, 406, 33, 27, SHOE)
    toe_l = _pill(api, "toe_l", 166, 420, 33, 9, LIGHT_GREY)
    sole_l = _pill(api, "sole_l", 165, 427, 35, 8, ACCENT)
    toe_r = _pill(api, "toe_r", 201, 420, 33, 9, LIGHT_GREY)
    sole_r = _pill(api, "sole_r", 200, 427, 35, 8, ACCENT)

    shorts_leg_l = _path(api, "shorts_leg_l",
                         "M 169,250 L 202,258 L 201,303 Q 184,308 167,302 Z", SHORTS)  # fmt: skip
    shorts_leg_r = _path(api, "shorts_leg_r",
                         "M 231,250 L 198,258 L 199,303 Q 216,308 233,302 Z", SHORTS)  # fmt: skip
    stripe_l = _limb(api, "stripe_l", (171, 262), (170, 297), 3, ACCENT)
    stripe_r = _limb(api, "stripe_r", (229, 262), (230, 297), 3, ACCENT)
    shorts = _path(
        api,
        "shorts",
        "M 172,234 L 228,234 C 230,246 232,256 233,266 L 200,275 L 167,266 "
        "C 168,256 170,246 172,234 Z",
        SHORTS,
    )

    neck = _pill(api, "neck", 190, 98, 20, 34, SKIN_SHADE)
    chest = _path(api, "chest", "M 184,120 L 216,120 L 234,140 L 232,172 L 168,172 L 166,140 Z",
                  SKIN)  # fmt: skip
    top = _path(
        api,
        "tank_top",
        "M 177,126 L 187,126 Q 200,146 213,126 L 223,126 C 226,140 231,150 234,162 L 230,232 "
        "C 230,241 224,245 216,245 L 184,245 C 176,245 170,241 170,232 L 166,162 "
        "C 169,150 174,140 177,126 Z",
        TOP,
    )
    top_shade = _path(
        api,
        "tank_top_shade",
        "M 223,126 C 226,140 231,150 234,162 L 230,232 C 230,241 224,245 216,245 L 214,245 "
        "C 220,240 222,234 222,226 L 224,160 C 222,148 220,138 218,128 Z",
        TOP_SHADE,
    )

    ear_l = _ellipse(api, "ear_l", 172, 82, 5, 7, SKIN_SHADE)
    ear_r = _ellipse(api, "ear_r", 228, 82, 5, 7, SKIN_SHADE)
    face = _ellipse(api, "face", 200, 78, 28, 30, SKIN)  # no features, on purpose
    hair = _path(
        api,
        "hair",
        "M 172,76 C 170,52 184,45 200,45 C 216,45 230,52 228,76 "
        "C 224,64 214,59 200,59 C 186,59 176,64 172,76 Z",
        HAIR,
    )

    upper_l = _limb(api, "upper_arm_l", L_SHOULDER, L_ELBOW, ARM_WIDTH)
    fore_l = _limb(api, "forearm_l", L_ELBOW, L_WRIST, FOREARM_WIDTH)
    hand_l = _ellipse(api, "hand_l", 158, 250, 12, 12, SKIN)
    upper_r = _limb(api, "upper_arm_r", R_SHOULDER, R_ELBOW, ARM_WIDTH)
    fore_r = _limb(api, "forearm_r", R_ELBOW, R_WRIST, FOREARM_WIDTH)
    hand_r = _ellipse(api, "hand_r", 242, 250, 12, 12, SKIN)

    # Skeleton: hips is the root (move it to jump or crouch).
    api.create_skeleton("Body")
    api.add_bone("hips", start=[200, 262], end=[200, 226])
    api.add_bone("spine", parent="hips", end=[200, 132])
    api.add_bone("head", parent="spine", end=[200, 48])
    api.add_bone("upper_arm_l", parent="spine", start=list(L_SHOULDER), end=list(L_ELBOW))
    api.add_bone("forearm_l", parent="upper_arm_l", end=list(L_WRIST))
    api.add_bone("upper_arm_r", parent="spine", start=list(R_SHOULDER), end=list(R_ELBOW))
    api.add_bone("forearm_r", parent="upper_arm_r", end=list(R_WRIST))
    api.add_bone("thigh_l", parent="hips", start=list(L_HIP), end=list(L_KNEE))
    api.add_bone("shin_l", parent="thigh_l", end=list(L_ANKLE))
    api.add_bone("thigh_r", parent="hips", start=list(R_HIP), end=list(R_KNEE))
    api.add_bone("shin_r", parent="thigh_r", end=list(R_ANKLE))

    api.bind([shorts], "hips")
    api.bind([chest, top, top_shade, neck], "spine")
    api.bind([face, hair, ear_l, ear_r], "head")
    api.bind([upper_l], "upper_arm_l")
    api.bind([fore_l, hand_l], "forearm_l")
    api.bind([upper_r], "upper_arm_r")
    api.bind([fore_r, hand_r], "forearm_r")
    api.bind([thigh_l, shorts_leg_l, stripe_l], "thigh_l")
    api.bind([shin_l, shoe_l, toe_l, sole_l], "shin_l")
    api.bind([thigh_r, shorts_leg_r, stripe_r], "thigh_r")
    api.bind([shin_r, shoe_r, toe_r, sole_r], "shin_r")
    return Character(shadow=shadow)


def symmetric_pose(
    arm: float = 0, forearm: float = 0, leg: float = 0, shin: float = 0, hips_y: float = 0
) -> dict[str, dict[str, float]]:
    """Bone offsets for a mirrored pose. Positive ``arm`` / ``leg`` swing the limbs outwards
    (``arm`` 150 puts the hands over the head); ``hips_y`` < 0 lifts the whole body."""
    return {
        "hips": {"y": hips_y},
        "upper_arm_l": {"rotation": arm},
        "forearm_l": {"rotation": forearm},
        "upper_arm_r": {"rotation": -arm},
        "forearm_r": {"rotation": -forearm},
        "thigh_l": {"rotation": leg},
        "shin_l": {"rotation": -shin},
        "thigh_r": {"rotation": -leg},
        "shin_r": {"rotation": shin},
    }
