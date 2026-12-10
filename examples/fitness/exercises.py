"""The exercise catalogue: one animation per type of exercise, in the flat style.

Each entry builds key poses with ``posing`` helpers; ``build_all.py`` turns them into transparent
APNGs. Left / right pairs are one entry (the app flips the image for the other side). The side
view faces right; the front view faces the viewer. Angles: see ``posing``.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from posing import CHAINS, FLOOR, Ik, Pose, Rig

from chareditor.api.editor import EditorApi

PROP = "#d1d1d6"  # iOS system grey 4: walls, chairs, boxes
PROP_DARK = "#c7c7cc"  # system grey 3: edges, legs
MAT = "#e5e5ea"

ANKLE_Y = FLOOR - 21  # side view: ankle height with the foot flat
WRIST_FLOOR = FLOOR - 19  # wrist height with the hand flat on the floor
FOOT = 9.5  # side view: the foot's rest (flat) angle
TOES_DOWN = 80.0  # side view: on the toes, heel up (plank, push-ups)
TOE_Y = FLOOR - 8  # where the foot bone's tip goes for the shoe's toe to touch the floor


@dataclass(frozen=True)
class Exercise:
    slug: str
    title: str
    view: str  # "front" or "side"
    keys: Callable[[Rig], list[tuple[int, Pose]]]
    length: int = 24
    fps: float = 20.0
    floor: str = "shadow"  # "shadow" (standing) or "mat"
    props: list[Callable[[EditorApi], list[str]]] = field(default_factory=list)
    behind: list[str] = field(default_factory=list)  # art names drawn behind the whole body
    allow: list[str] = field(default_factory=list)  # anatomy checks to skip (out-of-plane moves)


# --- props ------------------------------------------------------------------------------------


def _rect(api: EditorApi, name: str, x: float, y: float, w: float, h: float, color: str,
          r: float = 0) -> str:  # fmt: skip
    style = {"fill": color, "stroke": "none"}
    return api.create_rect(x, y, w, h, rx=r, ry=r, name=name, style=style)["id"]


def wall(x: float, facing_left: bool = True) -> Callable[[EditorApi], list[str]]:
    """A wall whose face is at ``x`` (the character is on the other side of ``facing_left``)."""

    def make(api: EditorApi) -> list[str]:
        if facing_left:
            return [_rect(api, "wall", x, -40, 40, FLOOR + 40, PROP),
                    _rect(api, "wall_edge", x, -40, 5, FLOOR + 40, PROP_DARK)]  # fmt: skip
        return [_rect(api, "wall", x - 40, -40, 40, FLOOR + 40, PROP),
                _rect(api, "wall_edge", x - 5, -40, 5, FLOOR + 40, PROP_DARK)]  # fmt: skip

    return make


def chair(front: float, seat: float = FLOOR - 73) -> Callable[[EditorApi], list[str]]:
    """A chair seen from the side, its seat's front edge at ``front``, the back to the left."""

    def make(api: EditorApi) -> list[str]:
        back = front - 70
        return [
            _rect(api, "chair_back", back, seat - 105, 9, 110, PROP_DARK, 4),
            _rect(api, "chair_leg_back", back + 2, seat, 7, FLOOR - seat, PROP_DARK, 3),
            _rect(api, "chair_leg_front", front - 9, seat, 7, FLOOR - seat, PROP_DARK, 3),
            _rect(api, "chair_seat", back, seat - 4, front - back, 11, PROP, 5),
        ]

    return make


def box(x: float, w: float, h: float) -> Callable[[EditorApi], list[str]]:
    def make(api: EditorApi) -> list[str]:
        return [_rect(api, "box", x, FLOOR - h, w, h, PROP, 8)]

    return make


def door_post(x: float) -> Callable[[EditorApi], list[str]]:
    def make(api: EditorApi) -> list[str]:
        return [_rect(api, "door_post", x, -40, 22, FLOOR + 40, PROP, 3),
                _rect(api, "door_top", x - 120, -40, 142, 22, PROP, 3)]  # fmt: skip

    return make


# --- helpers ----------------------------------------------------------------------------------


def bisect(f: Callable[[float], float], lo: float, hi: float, steps: int = 40) -> float:
    """``x`` in [lo, hi] where ``f`` changes sign (f(lo) and f(hi) differ in sign)."""
    flo = f(lo)
    for _ in range(steps):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm < 0) == (flo < 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def foot(shin: float, ankle: float = -15.0) -> float:
    """Side view: the world angle of a foot ``ankle`` degrees from neutral (negative points the
    toes) on a shin at world angle ``shin``."""
    return shin - 81.4 - ankle


def arm_length(rig: Rig, side: str = "near") -> float:
    names = (f"upper_arm_{side}", f"forearm_{side}")
    return sum(b.length for b in rig.bones if b.name in names)


def mirror(angle: float) -> float:
    """The front view's other side: the same angle reflected left to right."""
    return 180.0 - angle


def point(rig: Rig, pose: Pose, bone: str, t: float = 1.0) -> tuple[float, float]:
    s = rig.solve(pose)
    (ox, oy), (tx, ty) = s.origins[bone], s.tips[bone]
    return ox + (tx - ox) * t, oy + (ty - oy) * t


# Side view -----------------------------------------------------------------------------------


def stand(lift: float = 0, **angles: float) -> Pose:
    """Side view, standing (or in the air with ``lift``), feet flat unless given."""
    return Pose(angles={"foot_near": FOOT, "foot_far": FOOT, **angles}, ground=True, lift=lift)


def planted(root: tuple[float, float], near: float = 200, far: float = 198,
            near_y: float = ANKLE_Y, far_y: float = ANKLE_Y, **angles: float) -> Pose:  # fmt: skip
    """Side view with both feet planted (ankles at ``near`` / ``far``), knees forward."""
    return Pose(
        root=root,
        angles={"foot_near": FOOT, "foot_far": FOOT, **angles},
        ik={"leg_near": Ik((near, near_y), 1), "leg_far": Ik((far, far_y), 1)},
    )


def body_line(phi: float, toe: tuple[float, float] = (40, TOE_Y), knees: bool = False,
              **angles: float) -> Pose:  # fmt: skip
    """Side view, face down, the body a straight line rising ``phi`` degrees from the toes (or
    the knees) to the head. Arms are left free."""
    a: dict[str, float] = {"spine": -phi, "head": -phi - 4}
    if knees:  # on the knees: shins on the floor behind, feet resting
        a.update(
            thigh_near=180 - phi,
            thigh_far=180 - phi,
            shin_near=200,
            shin_far=198,
            foot_near=190,
            foot_far=188,
        )
        plant = ("thigh_near", 1.0, (toe[0], FLOOR - 12))
    else:
        a.update(
            thigh_near=180 - phi,
            thigh_far=180 - phi,
            shin_near=180 - phi,
            shin_far=180 - phi,
            foot_near=TOES_DOWN,
            foot_far=TOES_DOWN,
        )
        plant = ("foot_near", 1.0, toe)
    a.update(angles)
    return Pose(angles=a, plant=plant)


def grab(rig: Rig, pose: Pose, chain: str, at: tuple[float, float], bend: int = -1) -> Pose:
    """Aim the ``chain`` (an arm) so that its hand's centre is at ``at`` (the hand sits a few
    units past the wrist)."""
    sx, sy = point(rig, pose, CHAINS[chain][0], 0.0)
    d = math.hypot(sx - at[0], sy - at[1]) or 1.0
    wrist = (at[0] + (sx - at[0]) / d * 9, at[1] + (sy - at[1]) / d * 9)
    return replace(pose, ik={**pose.ik, chain: Ik(wrist, bend)})


def hands_on_floor(rig: Rig, pose: Pose, near_x: float, far_x: float | None = None,
                   bend: int = -1, y: float = WRIST_FLOOR) -> Pose:  # fmt: skip
    far_x = near_x - 4 if far_x is None else far_x
    return replace(pose, ik={**pose.ik, "arm_near": Ik((near_x, y), bend),
                             "arm_far": Ik((far_x, y), bend)})  # fmt: skip


def toes_on_floor(rig: Rig, pose: Pose) -> Pose:
    """Move the planted point of ``pose`` up or down until its lowest point rests on the floor
    (arms left out: they are placed afterwards)."""
    assert pose.plant is not None
    bone, t, (x, _) = pose.plant
    free = replace(pose, ik={})

    def gap(y: float) -> float:
        return rig.lowest(rig.solve(replace(free, plant=(bone, t, (x, y))))) - FLOOR

    return replace(pose, plant=(bone, t, (x, bisect(gap, FLOOR - 40, FLOOR + 10))))


def straight_arms_to_floor(rig: Rig, pose: Pose, frac: float = 0.97, bend: int = -1) -> Pose:
    """Put the hands on the floor in front of the shoulders, as far as nearly straight arms
    reach."""
    reach = arm_length(rig) * frac
    sx, sy = point(rig, pose, "upper_arm_near", 0.0)
    dx = math.sqrt(max(reach * reach - (WRIST_FLOOR - sy) ** 2, 0.0))
    return hands_on_floor(rig, pose, sx + dx, sx + dx - 4, bend)


def push_up(rig: Rig, low: float, knees: bool = False, toe_x: float = 40, hand_dx: float = 0,
            far_dx: float = -4, bend: int = -1) -> tuple[Pose, Pose]:  # fmt: skip
    """Top and bottom of a push-up: hands planted under the shoulders of the top position."""
    toe = (toe_x, TOE_Y)

    def arm_gap(phi: float) -> float:
        p = body_line(phi, toe, knees)
        _, sy = point(rig, p, "upper_arm_near", 0.0)
        return (WRIST_FLOOR - sy) - 0.985 * arm_length(rig)

    phi_top = bisect(arm_gap, 2, 60)
    top_body = body_line(phi_top, toe, knees)
    hand_x = point(rig, top_body, "upper_arm_near", 0.0)[0] + hand_dx
    top = hands_on_floor(rig, top_body, hand_x, hand_x + far_dx, bend)
    bottom = hands_on_floor(rig, body_line(low, toe, knees), hand_x, hand_x + far_dx, bend)
    return top, bottom


def forearm_plank(rig: Rig, toe_x: float = 40, **angles: float) -> Pose:
    """Side view: on the forearms and toes, the body straight."""
    arms = {"upper_arm_near": 90, "forearm_near": 0, "upper_arm_far": 90, "forearm_far": 2}

    def elbow_gap(phi: float) -> float:
        p = body_line(phi, (toe_x, TOE_Y), **arms)
        return (FLOOR - 11) - point(rig, p, "upper_arm_near")[1]

    phi = bisect(elbow_gap, 0, 40)
    return body_line(phi, (toe_x, TOE_Y), **{**arms, **angles})


def all_fours(rig: Rig, knee_x: float = 150, spine: float | None = None, head: float = -12,
              **angles: float) -> Pose:  # fmt: skip
    """Side view: on the hands and knees, thighs and arms upright. Unless ``spine`` is given the
    back tilts just enough for straight arms (elbows soft, not locked)."""

    def base(sp: float) -> Pose:
        a = {"spine": sp, "head": sp + head, "thigh_near": 90, "thigh_far": 92,
             "shin_near": 180, "shin_far": 180, "foot_near": 178, "foot_far": 178,
             **angles}  # fmt: skip
        return Pose(angles=a, plant=("thigh_far", 1.0, (knee_x, FLOOR - 12)))

    if spine is None:
        reach = arm_length(rig) * 0.97

        def gap(sp: float) -> float:
            return (WRIST_FLOOR - point(rig, base(sp), "upper_arm_near", 0.0)[1]) - reach

        spine = bisect(gap, 10, -40)
    pose = base(spine)
    sx = point(rig, pose, "upper_arm_near", 0.0)[0]
    return hands_on_floor(rig, pose, sx + 2, sx - 2, bend=-1)


def supine(root_x: float = 215, **angles: float) -> Pose:
    """Side view: lying on the back, head to the left, legs straight unless given."""
    a = {
        "spine": 180,
        "head": 182,
        "thigh_near": 0,
        "thigh_far": 2,
        "shin_near": 0,
        "shin_far": 2,
        "foot_near": -70,
        "foot_far": -68,
        "upper_arm_near": 10,
        "forearm_near": 5,
        "upper_arm_far": 12,
        "forearm_far": 6,
        **angles,
    }
    return Pose(root=(root_x, 380), angles=a, ground=True)


def knees_up(**angles: float) -> dict[str, float]:
    """Supine with bent knees and feet flat on the floor."""
    return {"thigh_near": -50, "thigh_far": -48, "shin_near": 50, "shin_far": 52,
            "foot_near": 5, "foot_far": 6, **angles}  # fmt: skip


def behind_head(curl: float = 0) -> dict[str, float]:
    """Supine: hands behind the head, turned with the upper body's ``curl``."""
    return {"upper_arm_near": 235 + curl, "forearm_near": 150 + curl,
            "upper_arm_far": 238 + curl, "forearm_far": 154 + curl}  # fmt: skip


def prone(root_x: float = 190, **angles: float) -> Pose:
    """Side view: lying face down, head to the right."""
    a = {
        "spine": 0,
        "head": 4,
        "thigh_near": 180,
        "thigh_far": 178,
        "shin_near": 180,
        "shin_far": 178,
        "foot_near": 100,
        "foot_far": 98,
        "upper_arm_near": 160,
        "forearm_near": 175,
        "upper_arm_far": 158,
        "forearm_far": 174,
        **angles,
    }
    return Pose(root=(root_x, 380), angles=a, ground=True)


def seated(root_x: float = 190, **angles: float) -> Pose:
    """Side view: sitting on the floor, legs forward."""
    a = {
        "spine": -80,
        "head": -86,
        "thigh_near": 0,
        "thigh_far": 2,
        "shin_near": 0,
        "shin_far": 2,
        "foot_near": -75,
        "foot_far": -73,
        **angles,
    }
    return Pose(root=(root_x, 380), angles=a, ground=True)


# Front view ----------------------------------------------------------------------------------


def front(rig: Rig, arm: tuple[float, float] | None = None,
          arm_r: tuple[float, float] | None = None, leg: tuple[float, float] | None = None,
          leg_r: tuple[float, float] | None = None, lift: float = 0, spine: float = -90,
          head: float | None = None, root_x: float = 200, extra: dict[str, Any] | None = None
          ) -> Pose:  # fmt: skip
    """Front view standing. ``arm`` / ``leg`` are (upper, lower) world angles of the screen-left
    limb; the right one mirrors it unless given."""
    r = rig.rest_angles
    arm = arm or (r["upper_arm_l"], r["forearm_l"])
    leg = leg or (r["thigh_l"], r["shin_l"])
    arm_r = arm_r or (mirror(arm[0]), mirror(arm[1]))
    leg_r = leg_r or (mirror(leg[0]), mirror(leg[1]))
    a = {"spine": spine, "head": spine if head is None else head,
         "upper_arm_l": arm[0], "forearm_l": arm[1], "upper_arm_r": arm_r[0],
         "forearm_r": arm_r[1], "thigh_l": leg[0], "shin_l": leg[1], "thigh_r": leg_r[0],
         "shin_r": leg_r[1]}  # fmt: skip
    return Pose(root=(root_x, 262), angles=a, ground=True, lift=lift, extra=extra or {})


REST_ARM = (98.4, 94.8)
REST_LEG = (91.3, 90.8)


def side_lying(rig: Rig, top_leg: tuple[float, float] = (0, 0), top_arm: tuple[float, float] |
               None = None, raise_body: float = 0) -> Pose:  # fmt: skip
    """Front view turned to lie on its left side, head to the left resting on the left arm, which
    lies straight along the floor; the right (top) hand is on the floor in front of the chest
    unless ``top_arm`` is given."""
    a = {"spine": 180 - raise_body, "head": 182 - raise_body, "thigh_l": 2, "shin_l": 2,
         "upper_arm_l": 180, "forearm_l": 180, "thigh_r": top_leg[0],
         "shin_r": top_leg[1]}  # fmt: skip
    pose = Pose(root=(225, 380), angles=a, ground=True)
    if top_arm:
        return replace(pose, angles={**a, "upper_arm_r": top_arm[0], "forearm_r": top_arm[1]})
    sx = point(rig, pose, "upper_arm_r", 0.0)[0]
    return replace(pose, ik={"arm_r": Ik((sx - 14, WRIST_FLOOR), 1)})


def side_plank(rig: Rig, hips: float = 0, top_arm: tuple[float, float] = (-90, -90)) -> Pose:
    """Front view turned on its left side, up on the left forearm and the feet, the body a
    straight line; ``hips`` lowers the hips (degrees of sag)."""

    def gap(phi: float) -> float:
        p = _side_plank_pose(phi, hips, top_arm)
        return point(rig, p, "upper_arm_l")[1] - point(rig, p, "shin_l")[1]

    return _side_plank_pose(bisect(gap, 0, 45), hips, top_arm)


def _side_plank_pose(phi: float, hips: float, top_arm: tuple[float, float]) -> Pose:
    a = {"spine": 180 + phi - hips, "head": 180 + phi - hips - 4, "thigh_l": phi + hips,
         "shin_l": phi + hips, "thigh_r": phi + hips - 2, "shin_r": phi + hips - 2,
         "upper_arm_l": 90, "forearm_l": 180, "upper_arm_r": top_arm[0],
         "forearm_r": top_arm[1]}  # fmt: skip
    return Pose(root=(230, 360), angles=a, ground=True)


# --- the catalogue -----------------------------------------------------------------------------

EXERCISES: list[Exercise] = []


def exercise(slug: str, title: str, view: str, **kwargs: Any
             ) -> Callable[[Callable[[Rig], list[tuple[int, Pose]]]], None]:  # fmt: skip
    def register(keys: Callable[[Rig], list[tuple[int, Pose]]]) -> None:
        EXERCISES.append(Exercise(slug, title, view, keys, **kwargs))

    return register


# Front view, standing ------------------------------------------------------------------------


@exercise("saltos-de-tijera", "Saltos de tijera", "front", length=20)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    closed = front(rig)
    air = front(rig, arm=(178, 186), leg=(99, 96), lift=18)
    opened = front(rig, arm=(248, 268), leg=(106, 100))
    return [(0, closed), (3, air), (6, opened), (10, opened), (13, air), (16, closed)]


@exercise("elevaciones-de-brazos", "Elevaciones de brazos", "front", length=32)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    down = front(rig)
    up = front(rig, arm=(262, 268), head=-92)
    return [(0, down), (14, up), (18, up)]


@exercise("elevaciones-laterales-de-brazos", "Elevaciones laterales de brazos", "front", length=28)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    return [(0, front(rig)), (12, front(rig, arm=(180, 182))), (16, front(rig, arm=(180, 182)))]


@exercise("circulos-con-los-brazos", "Círculos con los brazos", "front", length=16)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    keys = []
    for i in range(4):
        a = i * math.pi / 2
        keys.append((i * 4, front(rig, arm=(180 + 9 * math.sin(a), 180 + 9 * math.sin(a)
                                              + 14 * math.cos(a)))))  # fmt: skip
    return keys


@exercise("punetazos", "Puñetazos", "side", length=16)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Guard: elbows down, fists at the chin; each punch straightens the arm at shoulder height.
    guard = {"upper_arm_near": 72, "forearm_near": -72, "upper_arm_far": 76, "forearm_far": -68}
    base = (192, 268)
    punch_near = planted(base, 222, 170, **{**guard, "upper_arm_near": 2, "forearm_near": 0,
                                           "spine": -84})  # fmt: skip
    punch_far = planted(base, 222, 170, **{**guard, "upper_arm_far": 4, "forearm_far": 2,
                                          "spine": -86})  # fmt: skip
    g = planted(base, 222, 170, spine=-88, **guard)
    return [(0, g), (3, punch_near), (7, g), (11, punch_far)]


@exercise("ganchos-alternos", "Ganchos alternos", "front", length=20)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Guard at the chin; a hook lifts the elbow out and up, the fist swinging in at chin height.
    guard = ((120, -60), (mirror(120), mirror(-60)))
    g = front(rig, arm=guard[0], arm_r=guard[1], leg=(95, 89))
    hook = (150, -15)
    hook_l = front(rig, arm=hook, arm_r=guard[1], leg=(95, 89), spine=-87, head=-89)
    hook_r = front(rig, arm=guard[0], arm_r=(mirror(hook[0]), mirror(hook[1])), leg=(95, 89),
                   spine=-93, head=-91)  # fmt: skip
    return [(0, g), (4, hook_l), (9, g), (14, hook_r)]


@exercise("saltos-sin-cuerda", "Saltos sin cuerda", "front", length=12)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    down = front(rig, arm=(104, 122))
    up = front(rig, arm=(106, 112), lift=14)
    return [(0, down), (6, up)]


@exercise("giro-de-hombros", "Giro de hombros", "front", length=24)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Shoulders roll up, back, down and forward; the arms hang loose.
    def roll(up: float, side: float) -> Pose:
        e = {"x": up, "y": side}
        return front(rig, extra={"upper_arm_l": e, "upper_arm_r": {"x": up, "y": -side}})

    return [(0, roll(0, 0)), (6, roll(20, -6)), (12, roll(9, 7)), (18, roll(-5, 4))]


@exercise("salto-lateral", "Salto lateral", "front", length=24)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    arms = (115, 70)
    left = front(rig, arm=arms, leg=(95, 90), root_x=140)
    air = front(rig, arm=(130, 100), leg=(93, 91), root_x=200, lift=34)
    right = front(rig, arm=arms, leg=(95, 90), root_x=260)
    return [(0, left), (6, air), (12, right), (18, air)]


@exercise("sentadilla-sumo", "Sentadilla sumo", "front", length=32)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    hands = {"upper_arm_l": 120, "forearm_l": -20, "upper_arm_r": 60, "forearm_r": 200}
    up = Pose(
        root=(200, 266),
        angles={"spine": -90, "head": -90, **hands},
        ik={"leg_l": Ik((156, FLOOR - 17), -1), "leg_r": Ik((244, FLOOR - 17), 1)},
    )
    down = replace(up, root=(200, 318))
    return [(0, up), (14, down), (18, down)]


@exercise(
    "estiramiento-de-triceps",
    "Estiramiento de tríceps",
    "front",
    length=40,
    behind=["forearm_r", "hand_r", "forearm_l", "hand_l"],
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # One arm up, its hand dropped behind the head; the other hand, also behind the head, pulls
    # the raised elbow.
    def stretch(pull: float) -> Pose:
        base = front(rig, arm_r=(-96 - pull, 98 - pull), head=-88)
        elbow = point(rig, base, "upper_arm_r")
        return replace(base, ik={"arm_l": Ik((elbow[0] - 4, elbow[1] + 6), 1)})

    return [(0, stretch(0)), (20, stretch(6))]


@exercise(
    "estiramiento-de-munecas-y-tobillos", "Estiramiento de muñecas y tobillos", "front", length=24
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    keys = []
    for i in range(4):
        a = i * math.pi / 2
        keys.append((i * 6, front(rig, arm=(110, -40 + 12 * math.sin(a)),
                                  arm_r=(70, 220 - 12 * math.sin(a)),
                                  leg_r=(80, 70 + 10 * math.cos(a)))))  # fmt: skip
    return keys


@exercise("presiones-de-brazos-sobre-pecho", "Presiones de brazos sobre pecho", "front", length=20)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def press(p: float) -> Pose:
        return front(rig, arm=(150 + p, -5 + p), head=-90)

    return [(0, press(0)), (10, press(-6))]


@exercise("puente-lateral", "Puente lateral", "front", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    return [(0, side_plank(rig)), (12, side_plank(rig, hips=14))]


@exercise("plancha-en-lado", "Plancha en lado", "front", length=40, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    return [(0, side_plank(rig, top_arm=(10, 40))),
            (20, side_plank(rig, hips=2, top_arm=(10, 40)))]  # fmt: skip


@exercise(
    "levantamiento-de-pierna-lateral",
    "Levantamiento de pierna lateral",
    "front",
    length=24,
    floor="mat",
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    return [(0, side_lying(rig, (0, 0))), (10, side_lying(rig, (-38, -38))),
            (13, side_lying(rig, (-38, -38)))]  # fmt: skip


@exercise("circulos-con-la-pierna", "Círculos con la pierna", "front", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    keys = []
    for i in range(4):
        a = i * math.pi / 2
        t = -18 + 10 * math.sin(a)
        keys.append((i * 6, side_lying(rig, (t, t + 12 * math.cos(a)))))
    return keys


@exercise(
    "estiramiento-de-mariposa-tumbada",
    "Estiramiento de mariposa tumbada",
    "front",
    length=40,
    floor="none",
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def butterfly(open_: float) -> Pose:
        a = {"spine": 180, "head": 180, "thigh_l": 48 + open_, "shin_l": -52 - open_,
             "thigh_r": -48 - open_, "shin_r": 52 + open_, "upper_arm_l": 12,
             "forearm_l": 8, "upper_arm_r": -12, "forearm_r": -8}  # fmt: skip
        return Pose(root=(240, 220), angles=a)

    return [(0, butterfly(0)), (20, butterfly(8))]


# Side view, standing -------------------------------------------------------------------------


@exercise("sentadillas", "Sentadillas", "side", length=28)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    up = planted((200, 262), upper_arm_near=88, upper_arm_far=88)
    down = planted((172, 336), spine=-58, head=-80, upper_arm_near=2, forearm_near=0,
                   upper_arm_far=4, forearm_far=2)  # fmt: skip
    return [(0, up), (12, down), (15, down)]


@exercise("sentadillas-con-salto", "Sentadillas con salto", "side", length=28)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    down = planted((172, 336), spine=-58, head=-80, upper_arm_near=150, forearm_near=150,
                   upper_arm_far=148, forearm_far=150)  # fmt: skip
    air = stand(lift=44, spine=-92, upper_arm_near=-75, forearm_near=-80, upper_arm_far=-78,
                forearm_far=-82, foot_near=40, foot_far=38)  # fmt: skip
    land = planted((185, 300), spine=-70, head=-84, upper_arm_near=60, upper_arm_far=62)
    return [(0, down), (6, land), (12, air), (18, land), (22, down)]


@exercise("zancada-frontal", "Zancada frontal", "side", length=36)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    up = planted((200, 262), upper_arm_near=88, upper_arm_far=88)
    # The front foot lifts and steps forward; the back heel rises as the back knee drops.
    step = planted((208, 266), near=246, far=198, near_y=ANKLE_Y - 34, spine=-90)
    lunge = planted((222, 330), near=290, far=168, far_y=FLOOR - 28,
                    foot_far=52, spine=-90)  # fmt: skip
    return [(0, up), (6, step), (14, lunge), (20, lunge), (29, step)]


@exercise("estocada-hacia-atras", "Estocada hacia atrás", "side", length=36)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    up = planted((200, 262), upper_arm_near=88, upper_arm_far=88)
    # The back foot lifts and steps back, landing on its toes; the front knee bends.
    step = planted((194, 266), near=150, far=200, near_y=ANKLE_Y - 30)
    lunge = planted((175, 330), near=100, far=200, near_y=FLOOR - 28, foot_near=52)
    return [(0, up), (6, step), (14, lunge), (20, lunge), (29, step)]


@exercise("estocada-inversa-con-patada", "Estocada inversa con patada", "side", length=40)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    up = planted((200, 262))
    step = planted((194, 266), near=150, far=200, near_y=ANKLE_Y - 30)
    lunge = planted((175, 330), near=100, far=200, near_y=FLOOR - 28, foot_near=52,
                    upper_arm_near=60, upper_arm_far=110)  # fmt: skip
    # The back leg swings through under the body, knee bent and foot clear of the floor.
    through = Pose(root=(198, 262), angles={"thigh_near": 100, "shin_near": 150,
                                            "foot_near": foot(150, -30), "foot_far": FOOT,
                                            "spine": -92, "upper_arm_near": 90,
                                            "upper_arm_far": 90},
                   ik={"leg_far": Ik((198, ANKLE_Y), 1)})  # fmt: skip
    kick = Pose(root=(196, 262), angles={"thigh_near": -15, "shin_near": -12,
                                         "foot_near": foot(-12, -40), "foot_far": FOOT,
                                         "spine": -96, "upper_arm_near": 120,
                                         "upper_arm_far": 40, "forearm_far": 20},
                ik={"leg_far": Ik((198, ANKLE_Y), 1)})  # fmt: skip
    return [(0, up), (5, step), (10, lunge), (16, lunge), (21, through), (26, kick),
            (30, kick)]  # fmt: skip


@exercise("split-squat", "Split squat", "side", length=28)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    kw = {"near": 262, "far": 128, "far_y": FLOOR - 28, "foot_far": 52}
    up = planted((198, 290), **kw)
    down = planted((196, 334), **kw)
    return [(0, up), (12, down), (15, down)]


@exercise("sentadillas-con-patada-frontal", "Sentadillas con patada frontal", "side", length=40)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    down = planted((172, 336), spine=-58, head=-80, upper_arm_near=2, forearm_near=-20,
                   upper_arm_far=4, forearm_far=-22)  # fmt: skip
    up = planted((200, 264))
    kick = Pose(root=(194, 262), angles={"thigh_near": -20, "shin_near": -18, "foot_near": -30,
                                         "foot_far": FOOT, "spine": -97, "upper_arm_near": 40,
                                         "upper_arm_far": 30},
                ik={"leg_far": Ik((198, ANKLE_Y), 1)})  # fmt: skip
    return [(0, down), (10, up), (18, kick), (22, kick), (30, up)]


@exercise("bisagra-de-cadera", "Bisagra de cadera", "side", length=32)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    up = planted((200, 262), upper_arm_near=88, upper_arm_far=88)
    hinge = planted((170, 270), spine=-12, head=-8, upper_arm_near=92, forearm_near=92,
                    upper_arm_far=94, forearm_far=94)  # fmt: skip
    return [(0, up), (14, hinge), (18, hinge)]


@exercise("peso-muerto-a-una-pierna", "Peso muerto a una pierna", "side", length=40)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    up = Pose(root=(200, 262), angles={"foot_far": FOOT, "foot_near": FOOT,
                                       "thigh_near": 92, "shin_near": 95},
              ik={"leg_far": Ik((200, ANKLE_Y), 1)})  # fmt: skip
    down = Pose(root=(186, 268), angles={"spine": -2, "head": 2, "thigh_near": 180,
                                         "shin_near": 182, "foot_near": 100, "foot_far": FOOT,
                                         "upper_arm_near": 92, "forearm_near": 92,
                                         "upper_arm_far": 94, "forearm_far": 94},
                ik={"leg_far": Ik((200, ANKLE_Y), 1)})  # fmt: skip
    return [(0, up), (16, down), (22, down)]


@exercise(
    "estiramiento-de-cuadriceps", "Estiramiento de cuádriceps", "side", length=40, props=[wall(270)]
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Standing on the far leg, a hand on the wall; the near heel pulled to the buttock.
    def hold(pull: float) -> Pose:
        shin = -98 + pull
        base = Pose(root=(200, 262), angles={"thigh_near": 100 + pull, "shin_near": shin,
                                             "foot_near": foot(shin, -45), "foot_far": FOOT,
                                             "spine": -88},
                    ik={"leg_far": Ik((198, ANKLE_Y), 1)})  # fmt: skip
        instep = point(rig, base, "foot_near", 0.55)
        p = grab(rig, base, "arm_near", instep, -1)
        return replace(p, ik={**p.ik, "arm_far": Ik((258, 172), -1)})

    return [(0, hold(0)), (20, hold(4))]


@exercise(
    "estiramiento-de-pantorrilla",
    "Estiramiento de pantorrilla",
    "side",
    length=40,
    props=[wall(412)],
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Hands on the wall, arms long; the back leg straight with its heel down, the front knee bent.
    def lean(d: float) -> Pose:
        p = planted((232 + d, 284 + d / 2), near=152, far=268, spine=-62 + d, head=-66 + d)
        return replace(p, ik={**p.ik, "arm_near": Ik((402, 172), -1),
                              "arm_far": Ik((402, 177), -1)})  # fmt: skip

    return [(0, lean(0)), (20, lean(4))]


@exercise(
    "levantamientos-de-pantorrilla-con-pared",
    "Levantamientos de pantorrilla con pared",
    "side",
    length=24,
    props=[wall(302)],
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Facing the wall, hands on it at shoulder height, rising onto the toes.
    arms = {"arm_near": Ik((292, 172), -1), "arm_far": Ik((292, 177), -1)}
    down = replace(stand(spine=-86), ik=arms)
    up = replace(stand(spine=-86, foot_near=48, foot_far=48), ik=arms)
    return [(0, down), (9, up), (12, up)]


@exercise("levantamiento-de-pantorrilla", "Levantamiento de pantorrilla", "side", length=24)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # On one foot (the far leg bent behind), arms out for balance, rising on the toes.
    kw = {"thigh_far": 100, "shin_far": 160, "foot_far": foot(160, -30), "upper_arm_near": 40,
          "forearm_near": 10, "upper_arm_far": 150, "forearm_far": 140}  # fmt: skip
    down = stand(**kw)
    up = stand(foot_near=50, **kw)
    return [(0, down), (9, up), (12, up)]


@exercise("sentadilla-en-pared", "Sentadilla en pared", "side", length=40, props=[wall(152, False)])
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def sit(breath: float) -> Pose:
        return planted((178, 348 + breath), near=262, far=258, spine=-90, head=-90 - breath,
                       upper_arm_near=80, forearm_near=10, upper_arm_far=82,
                       forearm_far=12)  # fmt: skip

    return [(0, sit(0)), (20, sit(2))]


@exercise("flexion-de-biceps-con-pierna", "Flexión de bíceps con pierna", "side", length=24)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Both hands under the raised thigh; curling the arms lifts the knee.
    def curl(lift: float) -> Pose:
        shin = 85 - lift
        base = Pose(root=(196, 262), angles={"thigh_near": -5 - lift, "shin_near": shin,
                                             "foot_near": foot(shin, -10), "foot_far": FOOT,
                                             "spine": -79},
                    ik={"leg_far": Ik((198, ANKLE_Y), 1)})  # fmt: skip
        under = point(rig, base, "thigh_near", 0.45)
        p = grab(rig, base, "arm_near", (under[0], under[1] + 14), -1)
        return grab(rig, p, "arm_far", (under[0] - 4, under[1] + 15), -1)

    return [(0, curl(0)), (10, curl(30)), (13, curl(30))]


@exercise("estiramiento-de-biceps-en-pie", "Estiramiento de bíceps en pie", "side", length=40)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def stretch(p: float) -> Pose:
        return stand(
            spine=-94,
            head=-96,
            upper_arm_near=125 + p,
            forearm_near=128 + p,
            upper_arm_far=127 + p,
            forearm_far=130 + p,
        )

    return [(0, stretch(0)), (20, stretch(10))]


@exercise(
    "levantamientos-estiradores-inclinados",
    "Levantamientos estiradores inclinados",
    "side",
    length=36,
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Arms up beside the ears; hinge forward with a flat back until the body is level.
    up = planted((200, 262), upper_arm_near=-97, forearm_near=-98, upper_arm_far=-95,
                 forearm_far=-96)  # fmt: skip
    bent = planted((166, 266), spine=-4, head=-2, upper_arm_near=-8, forearm_near=-8,
                   upper_arm_far=-6, forearm_far=-6)  # fmt: skip
    return [(0, up), (14, bent), (18, bent)]


@exercise("arqueos-de-espalda", "Arqueos de espalda", "side", length=40, props=[chair(214)])
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Seated, one arm up beside the ear; the upper back arches and the arm reaches back.
    def arch(back: float) -> Pose:
        return Pose(
            root=(170, FLOOR - 87),
            angles={"spine": -90 - back, "head": -95 - back, "upper_arm_near": -98 - back,
                    "forearm_near": -100 - back * 1.2, "upper_arm_far": 70, "forearm_far": 10,
                    "foot_near": FOOT, "foot_far": FOOT},
            ik={"leg_near": Ik((262, ANKLE_Y), 1), "leg_far": Ik((258, ANKLE_Y), 1)},
        )  # fmt: skip

    return [(0, arch(0)), (16, arch(20)), (22, arch(20))]


@exercise("triceps-en-silla", "Tríceps en silla", "side", length=28, props=[chair(170)])
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def dip(depth: float) -> Pose:
        return Pose(root=(196, 366 + depth), angles={"spine": -84, "head": -86, "foot_near": FOOT,
                                                     "foot_far": FOOT},
                    ik={"leg_near": Ik((306, ANKLE_Y), 1), "leg_far": Ik((302, ANKLE_Y), 1),
                        "arm_near": Ik((164, FLOOR - 86), -1),
                        "arm_far": Ik((160, FLOOR - 86), -1)})  # fmt: skip

    return [(0, dip(0)), (12, dip(30)), (15, dip(30))]


@exercise("burpees", "Burpees", "side", length=36, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, _ = push_up(rig, 10, toe_x=60)
    hand_x = top.ik["arm_near"].target[0]
    hands = {"arm_near": top.ik["arm_near"], "arm_far": top.ik["arm_far"]}
    # Deep squat, the hands on the floor where the plank will have them (under the shoulders).
    probe = planted((176, 360), near=212, far=208, spine=-28, head=-24)
    dx = hand_x - 8 - point(rig, probe, "upper_arm_near", 0.0)[0]
    crouch = replace(planted((176 + dx, 360), near=212 + dx, far=208 + dx, spine=-28,
                             head=-24), ik={**probe.ik, **hands})  # fmt: skip
    crouch = replace(crouch, ik={**crouch.ik,
                                 "leg_near": Ik((212 + dx, ANKLE_Y), 1),
                                 "leg_far": Ik((208 + dx, ANKLE_Y), 1)})  # fmt: skip
    # The jump back: weight on the hands, the feet tuck up, then shoot back in the air.
    tuck = replace(crouch, root=(176 + dx, 354),
                   ik={**hands, "leg_near": Ik((200 + dx, ANKLE_Y - 26), 1),
                       "leg_far": Ik((196 + dx, ANKLE_Y - 26), 1)}, lift=1)  # fmt: skip
    kick = Pose(root=(hand_x - 118, 304), angles={
        "spine": 0, "head": 6, "thigh_near": 158, "shin_near": 178, "thigh_far": 160,
        "shin_far": 180, "foot_near": foot(178, -40), "foot_far": foot(180, -40)},
        ik=hands, lift=1)  # fmt: skip
    # Standing, rising and jumping happen over the same feet as the squat: no sliding.
    fx = 212 + dx
    stand_up = planted((fx - 12, 262), near=fx, far=fx - 4)
    jump = replace(stand(lift=40, upper_arm_near=-85, forearm_near=-88, upper_arm_far=-82,
                         forearm_far=-86, foot_near=40, foot_far=40),
                   root=(fx - 12, 262))  # fmt: skip
    rise = replace(planted((fx - 12, 266), near=fx, far=fx - 4),
                   angles={**stand_up.angles, "upper_arm_near": -40, "forearm_near": -60,
                           "upper_arm_far": -38, "forearm_far": -58})  # fmt: skip
    return [(0, stand_up), (6, crouch), (7, tuck), (8, kick), (11, top), (16, top),
            (19, kick), (20, tuck), (21, crouch), (24, rise), (27, jump)]  # fmt: skip


@exercise("inchworms", "Inchworms", "side", length=48, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # The feet stay where they are: the hands walk out to a plank and back in.
    up = planted((40, 262), near=40, far=38)
    hinge = planted((26, 266), near=40, far=38, spine=-8, head=0, upper_arm_near=92,
                    forearm_near=92, upper_arm_far=94, forearm_far=94)  # fmt: skip
    fold = toes_on_floor(rig, Pose(angles={"spine": 44, "head": 34, "thigh_near": 79,
                                           "thigh_far": 79, "shin_near": 79, "shin_far": 79,
                                           "foot_near": FOOT, "foot_far": FOOT},
                                   plant=("foot_near", 1.0, (64, TOE_Y))))  # fmt: skip
    sx = point(rig, fold, "upper_arm_near", 0.0)[0]
    fold = hands_on_floor(rig, fold, sx + 22, sx + 18, bend=-1)
    top, _ = push_up(rig, 10, toe_x=64)
    phi_top = -top.angles["spine"]

    def out(u: float, feet: float | None = None) -> Pose:
        """From the inverted V (u = 0) to the plank (u = 1), the hands always on the floor and
        the toes resting on it."""
        legs = 112 + (180 - phi_top - 112) * u
        spine = 40 + (-phi_top - 40) * u
        feet = 50 + (TOES_DOWN - 50) * u if feet is None else feet
        p = Pose(angles={"spine": spine, "head": spine + (-4 * u), "thigh_near": legs,
                         "thigh_far": legs, "shin_near": legs, "shin_far": legs,
                         "foot_near": feet, "foot_far": feet},
                 plant=("foot_near", 1.0, (64, TOE_Y)))  # fmt: skip
        return straight_arms_to_floor(rig, toes_on_floor(rig, p), frac=0.96)

    walk_out = [(14 + k, out(k / 8)) for k in range(9)]  # frames 14 .. 22
    walk_in = [(30 + k, out(1 - k / 8)) for k in range(9)]  # frames 30 .. 38
    heel = out(0, feet=28)  # the heels lift as the hands start to walk
    return [(0, up), (5, hinge), (10, fold), (12, heel), *walk_out, (24, top), *walk_in,
            (39, heel), (40, fold), (44, hinge)]  # fmt: skip


@exercise("flexiones-en-la-pared", "Flexiones en la pared", "side", length=28, props=[wall(348)])
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def lean(phi: float) -> Pose:
        legs = 90 + phi * 0.82
        a = {
            "spine": -90 + phi,
            "head": -92 + phi,
            "thigh_near": legs,
            "thigh_far": legs,
            "shin_near": legs,
            "shin_far": legs,
            "foot_near": FOOT,
            "foot_far": FOOT,
        }
        p = Pose(angles=a, plant=("shin_near", 1.0, (140, ANKLE_Y)))
        return replace(p, ik={"arm_near": Ik((340, 175), -1), "arm_far": Ik((340, 180), -1)})

    return [(0, lean(20)), (12, lean(30)), (15, lean(30))]


@exercise(
    "flexiones-con-brazo-en-puerta",
    "Flexiones con brazo en puerta",
    "side",
    length=40,
    props=[door_post(128)],
    allow=["elbow_near"],  # the arm is out to the side, against the frame: out of this plane
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Forearm upright against the door frame, elbow at shoulder height; stepping through the
    # door stretches the chest.
    def lean(d: float) -> Pose:
        return planted((206 + d, 262 + d / 3), near=228, far=190, spine=-87 + d / 2,
                       head=-88 + d / 2, upper_arm_near=180 + d * 1.5, forearm_near=-90,
                       upper_arm_far=80, forearm_far=70)  # fmt: skip

    return [(0, lean(0)), (20, lean(8))]


# Side view, on the floor ---------------------------------------------------------------------


@exercise("crunch-abdominales", "Crunch abdominales", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    flat = supine(**knees_up(**behind_head()))
    curl = supine(**knees_up(spine=210, head=225, **behind_head(30)))
    return [(0, flat), (9, curl), (12, curl)]


@exercise("twist-ruso", "Twist ruso", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def twist(side: float) -> Pose:
        return seated(
            spine=-128,
            head=-110,
            thigh_near=-32,
            thigh_far=-30,
            shin_near=22,
            shin_far=24,
            foot_near=10,
            foot_far=12,
            upper_arm_near=48 + side,
            forearm_near=-20 + side * 1.5,
            upper_arm_far=52 - side,
            forearm_far=-16 - side * 1.5,
        )

    return [(0, twist(-25)), (12, twist(25))]


@exercise("escaladores", "Escaladores", "side", length=16, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, _ = push_up(rig, 10, toe_x=40)
    toe = top.plant[2] if top.plant else (40, TOE_Y)

    def leg(near: bool, thigh: float, shin: float) -> Pose:
        side = "near" if near else "far"
        stays = "foot_far" if near else "foot_near"
        drive = {f"thigh_{side}": thigh, f"shin_{side}": shin,
                 f"foot_{side}": foot(shin, -30)}  # fmt: skip
        return replace(top, angles={**top.angles, **drive}, plant=(stays, 1.0, toe))

    back_far = replace(top, plant=("foot_far", 1.0, toe))
    back_near = replace(top, plant=("foot_near", 1.0, toe))
    # The driving foot lifts first (knee bends), comes in under the chest, and goes back.
    return [(0, back_far), (2, leg(True, 95, 210)), (4, leg(True, 40, 178)),
            (6, leg(True, 95, 210)), (8, back_near), (10, leg(False, 95, 210)),
            (12, leg(False, 40, 178)), (14, leg(False, 95, 210))]  # fmt: skip


@exercise("toque-al-talon", "Toque al talón", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def reach(near: float) -> Pose:
        return supine(
            **knees_up(
                spine=194,
                head=206,
                upper_arm_near=2 - near,
                forearm_near=0 - near,
                upper_arm_far=8 + near,
                forearm_far=4 + near,
            )
        )

    return [(0, reach(-8)), (12, reach(8))]


@exercise("elevaciones-de-piernas", "Elevaciones de piernas", "side", length=32, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Legs straight and together, toes pointed, from just off the floor to vertical.
    def legs(angle: float) -> Pose:
        return supine(thigh_near=angle, thigh_far=angle + 2, shin_near=angle,
                      shin_far=angle + 2, foot_near=foot(angle, -35),
                      foot_far=foot(angle + 2, -35))  # fmt: skip

    return [(0, legs(-6)), (14, legs(-88)), (17, legs(-88))]


@exercise("plancha", "Plancha", "side", length=40, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    p = forearm_plank(rig)
    return [(0, p), (20, replace(p, angles={**p.angles, "head": p.angles["head"] - 4}))]


@exercise("estiramiento-de-cobra", "Estiramiento de cobra", "side", length=40, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def cobra(up: float) -> Pose:
        base = prone(root_x=170, spine=-up, head=-up - 18)
        sx = point(rig, base, "upper_arm_near", 0.0)[0]
        return hands_on_floor(rig, base, sx - 6, sx - 10, bend=-1)

    return [(0, cobra(30)), (20, cobra(36))]


@exercise(
    "estiramiento-de-columna-con-giro",
    "Estiramiento de columna con giro",
    "side",
    length=40,
    floor="mat",
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Lying back, arms out; the bent knees fall together to one side (toward us) while the
    # shoulders and back stay on the mat.
    def twist(k: float) -> Pose:
        arms = {"upper_arm_near": 180, "forearm_near": 180, "upper_arm_far": 175,
                "forearm_far": 176}  # fmt: skip
        return supine(
            **knees_up(
                thigh_near=-50 + 28 * k,
                thigh_far=-46 + 28 * k,
                shin_near=50 - 25 * k,
                shin_far=54 - 25 * k,
                **arms,
            )
        )

    return [(0, twist(0)), (16, twist(1)), (24, twist(1))]


@exercise("abdominal-cruzado", "Abdominal cruzado", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    flat = supine(**knees_up(**behind_head()))
    cross = supine(**knees_up(spine=212, head=228, thigh_near=-100, shin_near=-8,
                              foot_near=foot(-8, -20), **behind_head(32)))  # fmt: skip
    return [(0, flat), (9, cross), (12, cross)]


@exercise("butt-bridge", "Butt Bridge", "side", length=28, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def bridge(up: float) -> Pose:
        return Pose(
            root=(240, FLOOR - 26 - up),
            angles={
                "spine": 180 - up * 0.42,
                "head": 182 - up * 0.2,
                "upper_arm_near": 10,
                "forearm_near": 2,
                "upper_arm_far": 12,
                "forearm_far": 4,
                "foot_near": 5,
                "foot_far": 6,
            },
            ik={"leg_near": Ik((304, ANKLE_Y - 2), 1), "leg_far": Ik((300, ANKLE_Y - 2), 1)},
            ground=True,
        )

    return [(0, bridge(0)), (11, bridge(62)), (15, bridge(62))]


@exercise(
    "puente-de-cadera-con-elevacion-de-pierna",
    "Puente de cadera con elevación de pierna",
    "side",
    length=28,
    floor="mat",
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def bridge(up: float) -> Pose:
        leg = -45 - up * 0.2
        return Pose(
            root=(240, FLOOR - 26 - up),
            angles={"spine": 180 - up * 0.42, "head": 182 - up * 0.2, "upper_arm_near": 10,
                    "forearm_near": 2, "upper_arm_far": 12, "forearm_far": 4, "foot_far": 6,
                    "thigh_near": leg, "shin_near": leg, "foot_near": foot(leg, -30)},
            ik={"leg_far": Ik((300, ANKLE_Y - 2), 1)},
            ground=True,
        )  # fmt: skip

    return [(0, bridge(0)), (11, bridge(55)), (15, bridge(55))]


@exercise("crunch-de-bicicleta", "Crunch de bicicleta", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    arms = behind_head(30)

    def pedal(near_in: bool) -> Pose:
        bent = {"thigh": -80, "shin": 0}
        long = {"thigh": -20, "shin": -18}
        n, f = (bent, long) if near_in else (long, bent)
        return supine(
            spine=210,
            head=225,
            thigh_near=n["thigh"],
            shin_near=n["shin"],
            thigh_far=f["thigh"],
            shin_far=f["shin"],
            foot_near=-60,
            foot_far=-60,
            **arms,
        )

    return [(0, pedal(True)), (12, pedal(False))]


@exercise("abdominal-en-v", "Abdominal en V", "side", length=32, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    flat = supine(upper_arm_near=180, forearm_near=180, upper_arm_far=178, forearm_far=178)
    # Torso and straight legs rise together; the hands reach for the toes.
    v = Pose(root=(220, 380), angles={"spine": 228, "head": 235, "thigh_near": -50,
                                      "thigh_far": -48, "shin_near": -50, "shin_far": -48,
                                      "foot_near": foot(-50, -35), "foot_far": foot(-48, -35),
                                      "upper_arm_near": 310, "forearm_near": 310,
                                      "upper_arm_far": 312, "forearm_far": 312},
             ground=True)  # fmt: skip
    return [(0, flat), (12, v), (16, v)]


@exercise("flexion-y-rotacion", "Flexión y rotación", "side", length=40, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, bottom = push_up(rig, 9)
    hand_far = top.ik["arm_far"]
    open_ = replace(
        top,
        ik={"arm_far": hand_far},
        angles={
            **top.angles,
            "upper_arm_near": -88,
            "forearm_near": -90,
            "head": top.angles["head"] - 20,
        },
    )
    return [(0, top), (8, bottom), (16, top), (24, open_), (30, open_)]


@exercise("plancha-diagonal", "Plancha diagonal", "side", length=32, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, _ = push_up(rig, 10)
    reach = replace(
        top,
        ik={"arm_far": top.ik["arm_far"]},
        angles={
            **top.angles,
            "upper_arm_near": -12,
            "forearm_near": -12,
            "thigh_far": top.angles["thigh_far"] + 14,
            "shin_far": top.angles["shin_far"] + 14,
            "foot_far": 160,
        },
    )
    return [(0, top), (10, reach), (16, reach)]


@exercise("flexiones", "Flexiones", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, bottom = push_up(rig, 6)
    return [(0, top), (10, bottom), (12, bottom)]


@exercise("flexiones-en-diamante", "Flexiones en diamante", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, bottom = push_up(rig, 7, hand_dx=-14, far_dx=-2, bend=-1)
    return [(0, top), (10, bottom), (12, bottom)]


@exercise(
    "flexiones-con-brazos-abiertos", "Flexiones con brazos abiertos", "side", length=24, floor="mat"
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, bottom = push_up(rig, 7, hand_dx=14, far_dx=-8)
    return [(0, top), (10, bottom), (12, bottom)]


@exercise("flexiones-escalonadas", "Flexiones escalonadas", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, bottom = push_up(rig, 7, hand_dx=22, far_dx=-46)
    return [(0, top), (10, bottom), (12, bottom)]


@exercise(
    "flexiones-con-apoyo-de-rodillas",
    "Flexiones con apoyo de rodillas",
    "side",
    length=24,
    floor="mat",
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    top, bottom = push_up(rig, 8, knees=True, toe_x=110)
    return [(0, top), (10, bottom), (12, bottom)]


@exercise(
    "flexiones-con-inclinacion",
    "Flexiones con inclinación",
    "side",
    length=24,
    props=[box(300, 80, 90)],
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def lean(phi: float) -> Pose:
        p = body_line(phi, (60, TOE_Y))
        return replace(
            p, ik={"arm_near": Ik((318, FLOOR - 107), -1), "arm_far": Ik((314, FLOOR - 107), -1)}
        )

    return [(0, lean(33)), (10, lean(25)), (12, lean(25))]


@exercise("flexiones-en-caja", "Flexiones en caja", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    up = all_fours(rig, knee_x=150)
    hands = up.ik
    # Hips stay over the knees; the bent arms lower the chest and head toward the hands.
    down = replace(all_fours(rig, knee_x=150, spine=10, head=14, thigh_near=72, thigh_far=74),
                   ik=hands)  # fmt: skip
    return [(0, up), (10, down), (12, down)]


@exercise("flexiones-hindues", "Flexiones hindúes", "side", length=40, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Downward dog (heels down, arms straight), dive forward low, push up into upward dog.
    toe = (124, TOE_Y)
    pike = Pose(angles={"spine": 42, "head": 46, "thigh_near": 112, "thigh_far": 112,
                        "shin_near": 112, "shin_far": 112, "foot_near": 56, "foot_far": 56},
                plant=("foot_near", 1.0, toe))  # fmt: skip
    pike = straight_arms_to_floor(rig, pike)
    hands = {c: pike.ik[c] for c in ("arm_near", "arm_far")}
    swoop = Pose(angles={"spine": 16, "head": 4, "thigh_near": 164, "thigh_far": 164,
                         "shin_near": 164, "shin_far": 164, "foot_near": 85, "foot_far": 85},
                 plant=("foot_near", 1.0, toe), ik=hands)  # fmt: skip
    up_dog = Pose(angles={"spine": -32, "head": -50, "thigh_near": 176, "thigh_far": 176,
                          "shin_near": 178, "shin_far": 178, "foot_near": 100,
                          "foot_far": 100},
                  plant=("foot_near", 1.0, toe), ik=hands)  # fmt: skip
    return [(0, pike), (10, swoop), (18, up_dog), (24, up_dog), (34, swoop)]


@exercise("fondos-militares", "Fondos militares", "side", length=28, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Pike push-up: hips high, feet flat; bending the elbows brings the head down between the
    # hands, the eyes on the floor ahead.
    def pike(dip: float) -> Pose:
        return Pose(angles={"spine": 44 + dip, "head": 14 + dip, "thigh_near": 108,
                            "thigh_far": 108, "shin_near": 108, "shin_far": 108,
                            "foot_near": FOOT, "foot_far": FOOT},
                    plant=("shin_near", 1.0, (112, ANKLE_Y)))  # fmt: skip

    top = straight_arms_to_floor(rig, pike(0), frac=0.94)
    hands = {c: top.ik[c] for c in ("arm_near", "arm_far")}
    return [(0, top), (12, replace(pike(9), ik=hands)), (15, replace(pike(9), ik=hands))]


@exercise("triceps-en-suelo", "Tríceps en suelo", "side", length=28, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Hands on the floor behind, fingers forward; the hips rise and sink with the elbows.
    def dip(up: float) -> Pose:
        return Pose(
            root=(200, FLOOR - 30 - up),
            angles={"spine": -145, "head": -120, "foot_near": FOOT, "foot_far": FOOT},
            ik={"leg_near": Ik((300, ANKLE_Y), 1), "leg_far": Ik((296, ANKLE_Y), 1),
                "arm_near": Ik((130, WRIST_FLOOR), -1), "arm_far": Ik((126, WRIST_FLOOR), -1)},
        )  # fmt: skip

    return [(0, dip(0)), (12, dip(25)), (15, dip(25))]


@exercise(
    "fondos-tumbado-modificados", "Fondos tumbado modificados", "side", length=28, floor="mat"
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    def lift(up: float) -> Pose:
        base = prone(root_x=180, spine=-up, head=-up - 10, shin_near=200, shin_far=198,
                     foot_near=190, foot_far=188)  # fmt: skip
        sx = point(rig, base, "upper_arm_near", 0.0)[0]
        return hands_on_floor(rig, base, sx + 4, sx, bend=-1)

    return [(0, lift(8)), (12, lift(24)), (15, lift(24))]


@exercise("flexion-de-biceps", "Flexión de bíceps", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Lying back, hands behind the raised knee: curling the arms lifts the shoulders.
    def curl(up: float) -> Pose:
        base = supine(**knees_up(spine=180 + up, head=180 + up * 1.3, thigh_near=-80,
                                 shin_near=10, foot_near=foot(10, -20)))  # fmt: skip
        knee = point(rig, base, "thigh_near", 0.4)
        p = grab(rig, base, "arm_near", (knee[0] + 6, knee[1] + 10), -1)
        return grab(rig, p, "arm_far", (knee[0] + 2, knee[1] + 12), -1)

    return [(0, curl(8)), (12, curl(32)), (15, curl(32))]


@exercise("donkey-kicks", "Donkey kicks", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    rest = all_fours(rig)
    kick = all_fours(rig, thigh_near=196, shin_near=-88, foot_near=-150)
    return [(0, rest), (10, kick), (13, kick)]


@exercise("fire-hydrant", "Fire hydrant", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    rest = all_fours(rig)
    up = replace(
        all_fours(rig, thigh_near=125, shin_near=175, foot_near=175),
        extra={"thigh_near": {"scale_x": 0.62}},
    )
    return [(0, rest), (10, up), (13, up)]


@exercise("elevaciones-traseras", "Elevaciones traseras", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    rest = all_fours(rig)
    up = all_fours(rig, thigh_near=190, shin_near=190, foot_near=100)
    return [(0, rest), (10, up), (13, up)]


@exercise("postura-gato-vaca", "Postura gato vaca", "side", length=48, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    cat = all_fours(rig, spine=-14, head=40)
    cow = all_fours(rig, spine=2, head=-40)
    return [(0, cat), (20, cow), (24, cow), (44, cat)]


@exercise("froggy-glutes-lifts", "Froggy glutes lifts", "side", length=24, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Face down, arms along the body, knees bent out and heels together: the thighs lift.
    def lift(up: float) -> Pose:
        return prone(root_x=200, upper_arm_near=172, forearm_near=176, upper_arm_far=174,
                     forearm_far=178, head=0, thigh_near=180 - up, thigh_far=178 - up,
                     shin_near=-90 - up, shin_far=-92 - up, foot_near=foot(-90 - up, -40),
                     foot_far=foot(-92 - up, -40))  # fmt: skip

    return [(0, lift(0)), (10, lift(14)), (13, lift(14))]


@exercise(
    "estiramiento-de-rodilla-al-pecho",
    "Estiramiento de rodilla al pecho",
    "side",
    length=40,
    floor="mat",
)
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Lying back, the other leg long: both hands hug the near shin below the knee.
    def hug(pull: float) -> Pose:
        shin = 10 - pull
        base = supine(thigh_near=-120 - pull, shin_near=shin, foot_near=foot(shin, -20),
                      head=184 + pull)  # fmt: skip
        hold = point(rig, base, "shin_near", 0.22)
        p = grab(rig, base, "arm_near", hold, -1)
        return grab(rig, p, "arm_far", (hold[0] - 4, hold[1] + 2), -1)

    return [(0, hug(0)), (20, hug(8))]


@exercise("estiramiento-de-gluteo", "Estiramiento de glúteo", "side", length=40, floor="mat")
def _(rig: Rig) -> list[tuple[int, Pose]]:
    # Figure four: the near ankle over the far knee, hands pulling the far thigh in.
    def stretch(pull: float) -> Pose:
        base = supine(spine=192, thigh_far=-75 - pull, shin_far=10 - pull,
                      foot_far=foot(10 - pull, -20), thigh_near=-40 - pull,
                      shin_near=-2 - pull, foot_near=foot(-2 - pull, -10),
                      head=198 + pull)  # fmt: skip
        knee = point(rig, base, "thigh_far", 0.5)
        p = grab(rig, base, "arm_near", (knee[0] + 2, knee[1] + 10), -1)
        return grab(rig, p, "arm_far", (knee[0] - 2, knee[1] + 12), -1)

    return [(0, stretch(0)), (20, stretch(8))]
