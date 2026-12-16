"""The footman: a short, chunky foot soldier seen from the side, walking right.

Spec: ``docs/conquest-game-style.md`` (sections 2, 3 and 5.2). Canvas 64 x 80 design px, anchor
between the feet at (33, 72). The faction colour is on the plume, tunic, sleeves, pennant and
shield; the shield carries the faction sign.

    from footman import build_footman
    build_footman(api, "blue")
"""

from __future__ import annotations

from typing import Any

from palette import (
    FACTIONS,
    LEATHER,
    METAL,
    SIGNS,
    SKIN,
    WOOD,
    Tones,
    fill,
    shadow,
    sign_path,
    solid,
)

WIDTH, HEIGHT = 64, 80
ANCHOR = (33.0, 72.0)
EYE = "#2a2230"
BLUSH = "#f59a82"


def _limb(
    api: Any,
    name: str,
    start: tuple[float, float],
    end: tuple[float, float],
    tones: Tones,
    width: float = 6.5,
    color: str | None = None,
) -> list[str]:
    """A rounded limb: an outline stroke under a fill stroke."""
    d = f"M {start[0]:g},{start[1]:g} L {end[0]:g},{end[1]:g}"
    under = api.create_path(
        d,
        name=f"{name}_outline",
        style={
            "fill": "none",
            "stroke": tones.outline,
            "stroke_width": width + 3,
            "stroke_linecap": "round",
        },
    )["id"]
    over = api.create_path(
        d,
        name=name,
        style={
            "fill": "none",
            "stroke": color or tones.base,
            "stroke_width": width,
            "stroke_linecap": "round",
        },
    )["id"]
    return [under, over]


def _circle(api: Any, name: str, cx: float, cy: float, r: float, style: dict[str, Any]) -> str:
    return api.create_ellipse(cx, cy, r, r, name=name, style=style)["id"]


def build_footman(api: Any, faction: str = "blue") -> dict[str, list[str]]:
    """Draw, rig and bind the footman on a new page. Returns the ids bound to each bone."""
    tint = FACTIONS[faction]
    sign = SIGNS.get(faction, "circle")
    api.new_project(WIDTH, HEIGHT, discard_changes=True)

    def path(name: str, d: str, style: dict[str, Any]) -> str:
        return api.create_path(d, name=name, style=style)["id"]

    parts: dict[str, list[str]] = {
        "arm_back": [],
        "leg_back": [],
        "leg_front": [],
        "body": [],
        "head": [],
        "arm_front": [],
    }
    api.create_ellipse(35, 73, 15, 4, name="shadow", style=shadow())

    # Spear, held upright behind the body, with a faction pennant under the tip.
    parts["arm_back"] += [
        api.create_rect(15.5, 12, 3.5, 56, rx=1.5, name="spear_shaft", style=solid(WOOD, 1.5))[
            "id"
        ],
        path(
            "pennant",
            "M 15.5,14 Q 10,14.5 4,13 L 8,17.5 L 4.5,22 Q 10,20.5 15.5,21 Z",
            solid(tint, 1.5),
        ),
        path(
            "spear_tip", "M 17.25,1.5 Q 22,8 19.6,14 H 14.9 Q 12.5,8 17.25,1.5 Z", solid(METAL, 2)
        ),
        path("spear_tip_light", "M 17.2,4 Q 15.2,8.5 16,12.5 L 17.2,12.5 Z", fill(METAL.light)),
    ]
    parts["arm_back"] += _limb(api, "sleeve_back", (28.5, 35.5), (19.5, 44.5), tint, 6, tint.shade)
    parts["arm_back"].append(_circle(api, "hand_back", 17.6, 45.2, 3.3, solid(SKIN, 2)))

    # Legs and boots (the back leg darker), under the tunic.
    for side, dx, tones_fill in (("back", 0.0, LEATHER.shade), ("front", 6.0, LEATHER.base)):
        bone = f"leg_{side}"
        parts[bone] += _limb(
            api, f"leg_{side}", (30.5 + dx, 54), (30 + dx, 64.5), LEATHER, 6, tones_fill
        )
        parts[bone].append(
            path(
                f"boot_{side}",
                f"M {25.8 + dx:g},63.5 L {31.5 + dx:g},63.5 "
                f"Q {36.8 + dx:g},64.5 {36.8 + dx:g},69.3 "
                f"L {36.8 + dx:g},71.5 L {25.8 + dx:g},71.5 Z",
                {**solid(LEATHER, 2), "fill": LEATHER.outline if side == "back" else LEATHER.shade},
            )
        )

    # Tunic with light and shade, belt and buckle.
    parts["body"] += [
        path("tunic", "M 26,34 Q 33,29 40,34 L 42.5,55 Q 34,58.5 24.5,55 Z", solid(tint)),
        path(
            "tunic_light",
            "M 27.6,36 Q 29.8,33.8 32.2,33.2 L 30.4,52.8 L 26.6,52.6 Z",
            fill(tint.light),
        ),
        path("tunic_shade", "M 39,35.2 L 41.1,54.2 Q 38.6,55.6 36.4,55.9 Z", fill(tint.shade)),
        path(
            "belt",
            "M 25.3,48 Q 34,50.5 42,48 L 42.3,51.5 Q 34,54 25,51.5 Z",
            solid(LEATHER, 1.5),
        ),
        api.create_rect(31.6, 49.4, 4, 3.2, rx=0.6, name="buckle", style=fill(SKIN.light))["id"],
    ]

    # Head: round face in profile, helmet with a nose guard and a faction plume.
    parts["head"] += [
        _circle(api, "head", 34, 20, 11.5, solid(SKIN)),
        path("head_shade", "M 44.6,23 Q 43.6,31.8 34,31.6 Q 41.6,29.4 44.6,23 Z", fill(SKIN.shade)),
        api.create_ellipse(38.2, 27.8, 2.6, 1.6, name="cheek", style=fill(BLUSH))["id"],
        _circle(api, "eye", 39.4, 23.6, 1.8, fill(EYE)),
        _circle(api, "nose", 45.4, 25.4, 2.7, solid(SKIN, 2)),
        path("plume", "M 29,6.5 Q 26,0.5 35.5,0.8 Q 33.5,3.6 35.6,6 Z", solid(tint, 2)),
        path("helmet", "M 21.5,18.5 Q 21,5 34,4.5 Q 47,5 46.5,18.5 Z", solid(METAL)),
        path(
            "helmet_light", "M 25,14 Q 25.8,8.4 31.4,7.2 Q 27.6,10.4 26.8,14.6 Z", fill(METAL.light)
        ),
        path(
            "helmet_shade", "M 46,16.5 Q 45.6,8.8 39.6,6 Q 43.8,10.6 43.8,16.5 Z", fill(METAL.shade)
        ),
        api.create_rect(19.8, 16.6, 28.4, 4, rx=2, name="helmet_rim", style=solid(METAL, 2))["id"],
        api.create_rect(42.4, 18.4, 2.6, 5.4, rx=1, name="nose_guard", style=solid(METAL, 1.5))[
            "id"
        ],
    ]

    # Front arm with the round shield.
    parts["arm_front"] += _limb(api, "sleeve_front", (36.5, 35.5), (39.5, 43.5), tint, 6)
    parts["arm_front"] += [
        _circle(api, "shield_rim", 39.6, 44.2, 10, solid(METAL)),
        _circle(api, "shield", 39.6, 44.2, 7.4, {**solid(tint, 1.5), "stroke": METAL.shade}),
        path(
            "shield_light",
            "M 33.6,42.4 Q 34.6,37.8 39.6,37.2 Q 35.9,39.6 35.5,43.6 Z",
            fill(tint.light),
        ),
        path("shield_sign", sign_path(sign, 39.6, 44.4, 3.4), fill("#ffffff")),
    ]

    # Skeleton.
    api.create_skeleton("Footman")
    api.add_bone("root", start=list(ANCHOR), end=[33, 62])
    api.add_bone("body", parent="root", start=[33, 55], end=[33, 32])
    api.add_bone("head", parent="body", start=[33.5, 31], end=[33.5, 8])
    api.add_bone("arm_back", parent="body", start=[28.5, 35.5], end=[17.6, 45.2])
    api.add_bone("arm_front", parent="body", start=[36.5, 35.5], end=[39.6, 44])
    api.add_bone("leg_back", parent="root", start=[30.5, 54], end=[30.5, 69])
    api.add_bone("leg_front", parent="root", start=[36.5, 54], end=[36.5, 69])
    for bone, ids in parts.items():
        api.bind(ids, bone)
    return parts


Bones = dict[str, dict[str, float]]


def _key(api: Any, animation: str, keys: list[tuple[int, Bones]]) -> None:
    for frame, bones in keys:
        api.key_bones(animation, frame, bones)


def add_walk(api: Any) -> None:
    """Bouncy 8-frame walk, 12 fps: legs swing, the body bobs, arms swing against the legs."""
    api.create_animation("walk", fps=12, length=8, loop=True, close_loop=True)

    def stride(s: float) -> Bones:
        return {
            "leg_front": {"rotation": -26 * s},
            "leg_back": {"rotation": 26 * s},
            "arm_back": {"rotation": -10 * s},
            "arm_front": {"rotation": 8 * s},
            "root": {"y": 0},
            "body": {"rotation": 2},
            "head": {"rotation": -2 * s},
        }

    passing: Bones = {
        "leg_front": {"rotation": 0},
        "leg_back": {"rotation": 0},
        "arm_back": {"rotation": 0},
        "arm_front": {"rotation": 0},
        "root": {"y": -2.5},
        "body": {"rotation": 4},
        "head": {"rotation": 0},
    }
    _key(api, "walk", [(0, stride(1)), (2, passing), (4, stride(-1)), (6, passing)])


def add_cheer(api: Any) -> None:
    """The "hooray": a hop with the spear and shield up, 8 frames, plays once."""
    api.create_animation("cheer", fps=12, length=8, loop=False)
    rest: Bones = {
        "root": {"y": 0},
        "arm_back": {"rotation": 0},
        "arm_front": {"rotation": 0},
        "head": {"rotation": 0},
        "body": {"rotation": 0},
        "leg_front": {"rotation": 0},
        "leg_back": {"rotation": 0},
    }
    crouch: Bones = {"root": {"y": 2}, "body": {"rotation": 6}, "head": {"rotation": 6}}
    up: Bones = {
        "root": {"y": -7},
        "arm_back": {"x": 8, "rotation": -12},
        "arm_front": {"rotation": -95},
        "head": {"rotation": -12},
        "body": {"rotation": -6},
        "leg_front": {"rotation": -14},
        "leg_back": {"rotation": 14},
    }
    _key(api, "cheer", [(0, rest), (2, crouch), (4, up), (6, up), (7, rest)])


def add_animations(api: Any) -> None:
    add_walk(api)
    add_cheer(api)
