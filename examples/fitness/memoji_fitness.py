"""The Memoji-like fitness character for the exercise animations, front and side views.

The Memoji design (``character_memoji.py``: face, hair, soft 3D shading, outfit) on an athletic
body with real proportions: the wrist hangs at hip height (upper arm 64, forearm 56) and thigh and
shin are about as long (80, 74), so hands reach feet, knees and the floor as a person's do. The
bones have the names of the flat character's (``character.py``, ``character_side.py``), so every
exercise of ``exercises.py`` runs on it. The head is a little bigger than the flat one (34 x 37),
not chibi: a giant head would hit the floor in push-ups and keep the back off the mat.
"""

from __future__ import annotations

from typing import Any

import character as flat
from character import PAGE_HEIGHT, PAGE_WIDTH, Character
from character_memoji import (
    ACCENT,
    HAIR,
    IRIS,
    LIP,
    SHOE,
    SHORTS,
    SKIN,
    TOP,
    _across,
    _fill,
    _line,
    _linear,
    _radial,
)

from chareditor.api.editor import EditorApi

Point = tuple[float, float]
Tones = tuple[str, str, str]

SKIN_FAR: Tones = ("#f0c4a4", "#dfa984", "#c08663")  # the far arm and leg, in shadow
SHORTS_FAR: Tones = ("#4a4a4e", "#2c2c2e", "#18181a")
SHOE_FAR: Tones = ("#f2f2f7", "#dcdce1", "#b5b5bb")
NECK = ("#e9b08b", "#cf926c")
LASH = "#3b2618"

# Front view joints (screen left / right).
L_SHOULDER, L_ELBOW, L_WRIST = (171, 142), (165, 206), (161, 262)
R_SHOULDER, R_ELBOW, R_WRIST = (229, 142), (235, 206), (239, 262)
L_HIP, L_KNEE, L_ANKLE = (186, 262), (185, 342), (184, 416)
R_HIP, R_KNEE, R_ANKLE = (214, 262), (215, 342), (216, 416)
# Side view joints.
SHOULDER, ELBOW, WRIST = (201, 142), (203, 206), (203, 262)
HIP, KNEE, ANKLE, TOE = (200, 262), (201, 342), (200, 414), (224, 418)
ARM_WIDTH, FOREARM_WIDTH, LEG_WIDTH = flat.ARM_WIDTH, flat.FOREARM_WIDTH, flat.LEG_WIDTH


class _Painter:
    """Drawing helpers bound to one project."""

    def __init__(self, api: EditorApi) -> None:
        self.api = api

    def path(self, name: str, d: str, style: dict[str, Any]) -> str:
        return self.api.create_path(d, name=name, style=style)["id"]

    def ellipse(self, name: str, cx: float, cy: float, rx: float, ry: float,
                style: dict[str, Any]) -> str:  # fmt: skip
        return self.api.create_ellipse(cx, cy, rx, ry, name=name, style=style)["id"]

    def pill(self, name: str, x: float, y: float, w: float, h: float,
             style: dict[str, Any]) -> str:  # fmt: skip
        r = min(w, h) / 2
        return self.api.create_rect(x, y, w, h, rx=r, ry=r, name=name, style=style)["id"]

    def limb(self, name: str, a: Point, b: Point, width: float, tones: Tones) -> str:
        """A capsule shaded across like a cylinder (round caps: joints show no seam)."""
        d = f"M {a[0]},{a[1]} L {b[0]},{b[1]}"
        return self.path(name, d, _line(width, _across(a, b, width, tones)))

    def shadow(self, cx: float) -> str:
        paint = _radial(cx, 440, 56, "#00000033", "#00000000", sy=9 / 56)
        return self.ellipse("shadow", cx, 440, 56, 9, _fill(paint))


# --- front view -------------------------------------------------------------------------------


def _front_face(p: _Painter) -> list[str]:
    """Ears, face, features and hair of the front view; the head is centred at (200, 72)."""
    parts = [
        p.ellipse("ear_l", 166, 78, 7, 10, _fill(_radial(163, 74, 12, *SKIN))),
        p.ellipse("ear_r", 234, 78, 7, 10, _fill(_radial(231, 74, 12, *SKIN))),
        p.ellipse("face", 200, 72, 34, 37, _fill(_radial(188, 56, 58, *SKIN))),
    ]
    for side_, x in (("l", 179), ("r", 221)):
        parts.append(
            p.ellipse(
                f"cheek_{side_}",
                x,
                96,
                8,
                5,
                _fill(_radial(x, 96, 8, "#ff7f8a55", "#ff7f8a00", sy=5 / 8)),
            )
        )
    for side_, x in (("l", 187), ("r", 213)):
        parts += [
            p.ellipse(f"eye_{side_}", x, 80, 7, 8.5, _fill("#ffffff")),
            p.ellipse(
                f"iris_{side_}",
                x + 0.7,
                81.5,
                5,
                5.4,
                _fill(_radial(x + 0.7, 80, 5.5, IRIS[0], IRIS[1])),
            ),
            p.ellipse(f"pupil_{side_}", x + 0.7, 81.5, 2.5, 2.6, _fill("#1a1a1a")),
            p.ellipse(f"catchlight_{side_}", x + 3, 78.3, 1.7, 1.7, _fill("#ffffff")),
            p.path(f"lid_{side_}", f"M {x - 8},78 Q {x},70 {x + 8},78", _line(2, LASH)),
        ]
    parts += [
        p.path("brow_l", "M 179,66 Q 186,61 195,64", _line(3.5, HAIR[1])),
        p.path("brow_r", "M 205,64 Q 214,61 221,66", _line(3.5, HAIR[1])),
        p.ellipse("nose", 200, 92, 4.5, 3.5, _fill(_radial(200, 93.5, 5.5, SKIN[2],
                                                           "#dc9f7b00"))),
        p.ellipse("nose_light", 199, 89.6, 2, 1.3, _fill("#ffffff80")),
        p.path("mouth", "M 189,100 C 193,110 207,110 211,100 C 204,103 196,103 189,100 Z",
               _fill(LIP)),
        p.path("teeth", "M 191,101 C 196,103.6 204,103.6 209,101 L 208.3,103.4 "
               "C 203,105 197,105 191.7,103.4 Z", _fill("#ffffff")),
        p.path("hair", "M 166,74 C 160,44 180,33 202,33 C 226,33 242,46 234,74 "
               "C 232,62 226,54 218,49 C 208,56 196,54 189,47 C 180,54 172,58 168,64 "
               "C 167,68 166,71 166,74 Z", _fill(_linear(166, 33, 234, 74, *HAIR))),
        p.path("hair_shine", "M 183,40 Q 198,35 214,39",
               _line(3.5, _linear(183, 0, 214, 0, "#a5795a00", "#a5795acc", "#a5795a00"))),
    ]  # fmt: skip
    return parts


def build_memoji_front(api: EditorApi) -> Character:
    """New project: the Memoji-like character from the front, rigged as ``character.py``."""
    api.new_project(PAGE_WIDTH, PAGE_HEIGHT, discard_changes=True)
    p = _Painter(api)
    shadow = p.shadow(200)

    thigh_l = p.limb("thigh_l", L_HIP, L_KNEE, LEG_WIDTH, SKIN)
    shin_l = p.limb("shin_l", L_KNEE, L_ANKLE, LEG_WIDTH, SKIN)
    thigh_r = p.limb("thigh_r", R_HIP, R_KNEE, LEG_WIDTH, SKIN)
    shin_r = p.limb("shin_r", R_KNEE, R_ANKLE, LEG_WIDTH, SKIN)
    shoe_paint = _fill(_linear(0, 406, 0, 433, *SHOE))
    shoe_l = [p.pill("shoe_l", 166, 406, 33, 27, shoe_paint),
              p.path("laces_l", "M 175,414 L 189,412", _line(2.5, "#c7c7cc")),
              p.pill("sole_l", 165, 427, 35, 8, _fill(ACCENT))]  # fmt: skip
    shoe_r = [p.pill("shoe_r", 201, 406, 33, 27, shoe_paint),
              p.path("laces_r", "M 211,412 L 225,414", _line(2.5, "#c7c7cc")),
              p.pill("sole_r", 200, 427, 35, 8, _fill(ACCENT))]  # fmt: skip

    shorts_paint = _fill(_linear(166, 0, 234, 0, *SHORTS))
    leg_l = [p.path("shorts_leg_l", "M 169,250 L 202,258 L 201,303 Q 184,308 167,302 Z",
                    shorts_paint),
             p.path("stripe_l", "M 171,262 L 170,297", _line(3, ACCENT))]  # fmt: skip
    leg_r = [p.path("shorts_leg_r", "M 231,250 L 198,258 L 199,303 Q 216,308 233,302 Z",
                    shorts_paint),
             p.path("stripe_r", "M 229,262 L 230,297", _line(3, ACCENT))]  # fmt: skip
    shorts = p.path("shorts", "M 172,234 L 228,234 C 230,246 232,256 233,266 L 200,275 "
                    "L 167,266 C 168,256 170,246 172,234 Z", shorts_paint)  # fmt: skip

    neck = p.pill("neck", 190, 100, 20, 34, _fill(_linear(190, 0, 210, 0, *NECK)))
    chest = p.path(
        "chest",
        "M 184,120 L 216,120 L 234,140 L 232,172 L 168,172 L 166,140 Z",
        _fill(_linear(166, 0, 234, 0, *SKIN)),
    )
    top = p.path(
        "tank_top",
        "M 177,126 L 187,126 Q 200,146 213,126 L 223,126 C 226,140 231,150 234,162 L 230,232 "
        "C 230,241 224,245 216,245 L 184,245 C 176,245 170,241 170,232 L 166,162 "
        "C 169,150 174,140 177,126 Z",
        _fill(_linear(166, 0, 234, 0, TOP[0], TOP[1], TOP[1], TOP[2])),
    )
    collar = p.path("collar", "M 187,126 Q 200,146 213,126", _line(3, "#3d9dff"))
    head = _front_face(p)

    upper_l = p.limb("upper_arm_l", L_SHOULDER, L_ELBOW, ARM_WIDTH, SKIN)
    fore_l = p.limb("forearm_l", L_ELBOW, L_WRIST, FOREARM_WIDTH, SKIN)
    hand_l = p.ellipse("hand_l", 160, 268, 12, 12, _fill(_radial(156, 263, 16, *SKIN)))
    upper_r = p.limb("upper_arm_r", R_SHOULDER, R_ELBOW, ARM_WIDTH, SKIN)
    fore_r = p.limb("forearm_r", R_ELBOW, R_WRIST, FOREARM_WIDTH, SKIN)
    hand_r = p.ellipse("hand_r", 240, 268, 12, 12, _fill(_radial(236, 263, 16, *SKIN)))

    api.create_skeleton("Body")
    api.add_bone("hips", start=[200, 262], end=[200, 226])
    api.add_bone("spine", parent="hips", end=[200, 132])
    api.add_bone("head", parent="spine", end=[200, 48])
    api.add_bone("upper_arm_l", parent="spine", start=list(L_SHOULDER),
                 end=list(L_ELBOW))  # fmt: skip
    api.add_bone("forearm_l", parent="upper_arm_l", end=list(L_WRIST))
    api.add_bone("upper_arm_r", parent="spine", start=list(R_SHOULDER),
                 end=list(R_ELBOW))  # fmt: skip
    api.add_bone("forearm_r", parent="upper_arm_r", end=list(R_WRIST))
    api.add_bone("thigh_l", parent="hips", start=list(L_HIP), end=list(L_KNEE))
    api.add_bone("shin_l", parent="thigh_l", end=list(L_ANKLE))
    api.add_bone("thigh_r", parent="hips", start=list(R_HIP), end=list(R_KNEE))
    api.add_bone("shin_r", parent="thigh_r", end=list(R_ANKLE))

    api.bind([shorts], "hips")
    api.bind([chest, top, collar, neck], "spine")
    api.bind(head, "head")
    api.bind([upper_l], "upper_arm_l")
    api.bind([fore_l, hand_l], "forearm_l")
    api.bind([upper_r], "upper_arm_r")
    api.bind([fore_r, hand_r], "forearm_r")
    api.bind([thigh_l, *leg_l], "thigh_l")
    api.bind([shin_l, *shoe_l], "shin_l")
    api.bind([thigh_r, *leg_r], "thigh_r")
    api.bind([shin_r, *shoe_r], "shin_r")
    return Character(shadow=shadow)


# --- side view --------------------------------------------------------------------------------


def _side_face(p: _Painter) -> list[str]:
    """The head in profile, facing right, centred at (206, 72)."""
    return [
        p.ellipse("ear", 195, 79, 6, 9, _fill(_radial(193, 76, 11, *SKIN))),
        p.ellipse("face", 206, 72, 33, 37, _fill(_radial(214, 58, 56, *SKIN))),
        p.ellipse("nose", 238, 83, 5, 6.5, _fill(_radial(236, 80, 8, *SKIN))),
        p.ellipse("cheek", 223, 92, 7, 4.5,
                  _fill(_radial(223, 92, 7, "#ff7f8a55", "#ff7f8a00", sy=4.5 / 7))),
        p.ellipse("eye", 224, 76, 4.5, 7.5, _fill("#ffffff")),
        p.ellipse("iris", 226, 77.5, 3.6, 4.6, _fill(_radial(226, 76.5, 4.6, *IRIS))),
        p.ellipse("pupil", 226.8, 77.5, 1.8, 2.3, _fill("#1a1a1a")),
        p.ellipse("catchlight", 227.4, 75.2, 1.2, 1.2, _fill("#ffffff")),
        p.path("lid", "M 219,72 Q 224,66.5 230,71", _line(2, LASH)),
        p.path("brow", "M 216,62 Q 224,57.5 233,61", _line(3.5, HAIR[1])),
        p.path("mouth", "M 225,95 C 229,102 236,102 238.5,94 C 234,96.5 229.5,96.5 225,95 Z",
               _fill(LIP)),
        p.path("hair", "M 236,58 C 230,40 214,35 200,35 C 182,35 172,50 173,70 "
               "C 174,84 178,96 185,104 C 186,92 188,82 192,74 C 200,62 220,60 236,58 Z",
               _fill(_linear(236, 36, 176, 100, *HAIR))),
        p.path("hair_shine", "M 196,41 Q 210,37 223,42",
               _line(3.5, _linear(196, 0, 223, 0, "#a5795a00", "#a5795acc", "#a5795a00"))),
    ]  # fmt: skip


def build_memoji_side(api: EditorApi) -> Character:
    """New project: the Memoji-like character in profile, rigged as ``character_side.py``."""
    api.new_project(PAGE_WIDTH, PAGE_HEIGHT, discard_changes=True)
    p = _Painter(api)
    shadow = p.shadow(205)

    def shoe(name: str, tones: Tones) -> list[str]:
        return [p.pill(f"shoe_{name}", 186, 404, 46, 27, _fill(_linear(0, 404, 0, 431, *tones))),
                p.path(f"laces_{name}", "M 200,410 L 214,413", _line(2.5, "#c7c7cc")),
                p.pill(f"sole_{name}", 185, 426, 48, 8, _fill(ACCENT))]  # fmt: skip

    def shorts_leg(name: str, tones: Tones) -> str:
        return p.path(
            f"shorts_leg_{name}",
            "M 182,250 L 220,250 L 218,304 Q 201,309 184,304 Z",
            _fill(_linear(182, 0, 220, 0, *tones)),
        )

    upper_far = p.limb("upper_arm_far", SHOULDER, ELBOW, ARM_WIDTH, SKIN_FAR)
    fore_far = p.limb("forearm_far", ELBOW, WRIST, FOREARM_WIDTH, SKIN_FAR)
    hand_far = p.ellipse("hand_far", 203, 268, 11, 11, _fill(_radial(200, 264, 15, *SKIN_FAR)))
    thigh_far = p.limb("thigh_far", HIP, KNEE, LEG_WIDTH, SKIN_FAR)
    shin_far = p.limb("shin_far", KNEE, ANKLE, LEG_WIDTH, SKIN_FAR)
    shoe_far = shoe("far", SHOE_FAR)
    leg_far = shorts_leg("far", SHORTS_FAR)

    neck = p.pill("neck", 193, 100, 20, 34, _fill(_linear(193, 0, 213, 0, *NECK)))
    top = p.path(
        "tank_top",
        "M 186,126 L 210,126 C 222,138 228,152 228,172 L 226,236 C 226,243 221,247 214,247 "
        "L 188,247 C 181,247 176,243 176,236 L 175,160 C 175,146 179,134 186,126 Z",
        _fill(_linear(176, 0, 228, 0, TOP[2], TOP[1], TOP[1], TOP[0])),
    )
    strap = p.path("strap", "M 196,124 L 206,124 L 203,150 L 199,150 Z", _fill(TOP[0]))

    thigh_near = p.limb("thigh_near", HIP, KNEE, LEG_WIDTH, SKIN)
    shin_near = p.limb("shin_near", KNEE, ANKLE, LEG_WIDTH, SKIN)
    shoe_near = shoe("near", SHOE)
    shorts = p.path("shorts", "M 177,234 L 225,234 C 228,248 229,260 228,272 L 200,278 "
                    "L 175,272 C 173,260 174,248 177,234 Z",
                    _fill(_linear(175, 0, 229, 0, SHORTS[2], SHORTS[1], SHORTS[0])))  # fmt: skip
    leg_near = shorts_leg("near", SHORTS)
    stripe = p.path("stripe", "M 201,262 L 201,298", _line(3, ACCENT))
    head = _side_face(p)

    upper_near = p.limb("upper_arm_near", SHOULDER, ELBOW, ARM_WIDTH + 1, SKIN)
    fore_near = p.limb("forearm_near", ELBOW, WRIST, FOREARM_WIDTH + 1, SKIN)
    hand_near = p.ellipse("hand_near", 203, 268, 12, 12, _fill(_radial(199, 263, 16, *SKIN)))

    api.create_skeleton("Body")
    api.add_bone("hips", start=list(HIP), end=[200, 226])
    api.add_bone("spine", parent="hips", end=[201, 132])
    api.add_bone("head", parent="spine", end=[203, 48])
    for name in ("far", "near"):
        api.add_bone(f"upper_arm_{name}", parent="spine", start=list(SHOULDER),
                     end=list(ELBOW))  # fmt: skip
        api.add_bone(f"forearm_{name}", parent=f"upper_arm_{name}", end=list(WRIST))
        api.add_bone(f"thigh_{name}", parent="hips", start=list(HIP), end=list(KNEE))
        api.add_bone(f"shin_{name}", parent=f"thigh_{name}", end=list(ANKLE))
        api.add_bone(f"foot_{name}", parent=f"shin_{name}", end=list(TOE))

    api.bind([shorts], "hips")
    api.bind([neck, top, strap], "spine")
    api.bind(head, "head")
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
