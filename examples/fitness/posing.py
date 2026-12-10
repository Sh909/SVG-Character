"""Pose the fitness characters by absolute angles, two-bone IK and floor contact, and key every
frame of an animation from a few key poses.

Angles are degrees on screen, clockwise, as the editor uses them: 0 points right (forward for the
side view), 90 down, -90 up, 180 left. A pose names the hips joint position (the root), the world
angle of any bone it wants (the others keep their rest angle relative to their parent), IK targets
for whole limbs, and optionally a point to plant or "ground" (the lowest point of the body rests on
the floor). Between key poses the parameters are eased and solved again on every frame, so planted
hands and feet do not slide.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any

from chareditor.api.editor import EditorApi

Point = tuple[float, float]
FLOOR = 435.0

# Limb chains (upper bone, lower bone) by name, for both views.
CHAINS = {
    "arm_l": ("upper_arm_l", "forearm_l"),
    "arm_r": ("upper_arm_r", "forearm_r"),
    "leg_l": ("thigh_l", "shin_l"),
    "leg_r": ("thigh_r", "shin_r"),
    "arm_near": ("upper_arm_near", "forearm_near"),
    "arm_far": ("upper_arm_far", "forearm_far"),
    "leg_near": ("thigh_near", "shin_near"),
    "leg_far": ("thigh_far", "shin_far"),
}

# Body volume for floor contact: bone -> (radius, from, to, offset): a capsule between those
# fractions of the bone (0 origin, 1 tip), moved ``offset`` to the bone's clockwise side (the sole
# of a foot).
CONTACT = {
    "hips": (26, 0.0, 1.0),
    "spine": (24, 0.0, 1.0),
    "head": (30, 0.68, 0.68),
    "upper_arm_l": (11, 0, 1), "forearm_l": (10, 0, 1.15),
    "upper_arm_r": (11, 0, 1), "forearm_r": (10, 0, 1.15),
    "upper_arm_near": (11, 0, 1), "forearm_near": (10, 0, 1.15),
    "upper_arm_far": (11, 0, 1), "forearm_far": (10, 0, 1.15),
    "thigh_l": (12, 0, 1), "thigh_r": (12, 0, 1),
    "thigh_near": (12, 0, 1), "thigh_far": (12, 0, 1),
    "shin_l": (17, 1, 1), "shin_r": (17, 1, 1),  # the front view's shoes
    "shin_near": (12, 0, 1), "shin_far": (12, 0, 1),
    "foot_near": (15, 0.04, 0.7, 3), "foot_far": (15, 0.04, 0.7, 3),
}  # fmt: skip


@dataclass(frozen=True)
class Ik:
    target: Point  # where the lower bone's tip (wrist, ankle) goes
    bend: int = 1  # which side of the line the joint goes: 1 or -1


@dataclass(frozen=True)
class Pose:
    root: Point | None = None  # the hips joint; None keeps the rest position
    angles: dict[str, float] = field(default_factory=dict)
    ik: dict[str, Ik] = field(default_factory=dict)
    plant: tuple[str, float, Point] | None = None  # (bone, 0 origin / 1 tip, target)
    ground: bool = False
    lift: float = 0.0  # raise the body this much above the floor (jumps), with ``ground``
    extra: dict[str, dict[str, float]] = field(default_factory=dict)  # raw offsets (x, y, scale)


@dataclass(frozen=True)
class BoneInfo:
    name: str
    parent: str | None
    length: float
    bind_x: float
    bind_y: float
    bind_rotation: float


@dataclass
class Solved:
    root: Point
    angles: dict[str, float]  # world angles of every bone
    origins: dict[str, Point]
    tips: dict[str, Point]
    short: dict[str, float] = field(default_factory=dict)  # IK chain -> how far it falls short


def _rot(x: float, y: float, degrees: float) -> Point:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return x * c - y * s, x * s + y * c


def _wrap(degrees: float) -> float:
    return (degrees + 180.0) % 360.0 - 180.0


class Rig:
    """The skeleton of the open project, read once, and a solver for it."""

    def __init__(self, api: EditorApi) -> None:
        skeleton = api.doc.skeletons[0]
        by_id = {b.id: b for b in skeleton.bones}
        self.bones: list[BoneInfo] = []
        for b in skeleton.bones:  # parents come first
            parent = by_id[b.parent].name if b.parent else None
            self.bones.append(BoneInfo(b.name, parent, b.length, b.bind.x, b.bind.y,
                                       b.bind.rotation))  # fmt: skip
        self.by_name = {b.name: b for b in self.bones}
        rest = self._fk((self.bones[0].bind_x, self.bones[0].bind_y), {}, {}, rest=True)
        self.rest = rest
        self.rest_angles = {k: _wrap(v) for k, v in rest.angles.items()}
        self.rest_root = rest.root

    # -- forward kinematics ------------------------------------------------------------------

    def _fk(self, root: Point, angles: dict[str, float], ik: dict[str, Ik],
            rest: bool = False) -> Solved:  # fmt: skip
        world: dict[str, float] = {}
        origins: dict[str, Point] = {}
        tips: dict[str, Point] = {}
        short: dict[str, float] = {}
        lower_of = {CHAINS[c][1]: c for c in ik if c in CHAINS}
        upper_of = {CHAINS[c][0]: c for c in ik if c in CHAINS}
        for b in self.bones:
            if b.parent is None:
                origin = root
                parent_angle = 0.0
            else:
                pa = world[b.parent]
                px, py = origins[b.parent]
                ox, oy = _rot(b.bind_x, b.bind_y, pa)
                origin = (px + ox, py + oy)
                parent_angle = pa
            if rest:
                angle = parent_angle + b.bind_rotation
            elif b.name in upper_of:
                chain = upper_of[b.name]
                angle = self._ik_upper(b, origin, ik[chain])
                reach = sum(x.length for x in self.bones if x.name in CHAINS[chain])
                gap = math.dist(origin, ik[chain].target) - reach
                if gap > 0:
                    short[chain] = gap
            elif b.name in lower_of:
                target = ik[lower_of[b.name]].target
                angle = math.degrees(math.atan2(target[1] - origin[1], target[0] - origin[0]))
            elif b.name in angles:
                angle = angles[b.name]
            else:  # keep the rest angle relative to the parent
                rest_parent = self.rest_angles[b.parent] if b.parent else 0.0
                angle = parent_angle + (self.rest_angles[b.name] - rest_parent)
            world[b.name] = angle
            origins[b.name] = origin
            dx, dy = _rot(b.length, 0.0, angle)
            tips[b.name] = (origin[0] + dx, origin[1] + dy)
        return Solved(root, world, origins, tips, short)

    def _ik_upper(self, upper: BoneInfo, origin: Point, ik: Ik) -> float:
        lower = next(b for b in self.bones if b.parent == upper.name)
        l1, l2 = upper.length, lower.length
        tx, ty = ik.target[0] - origin[0], ik.target[1] - origin[1]
        d = min(max(math.hypot(tx, ty), abs(l1 - l2) + 1e-3), (l1 + l2) * 0.9999)
        cos_a = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
        alpha = math.degrees(math.acos(max(-1.0, min(1.0, cos_a))))
        return math.degrees(math.atan2(ty, tx)) - ik.bend * alpha

    # -- solving -----------------------------------------------------------------------------

    def lowest(self, s: Solved) -> float:
        return self.lowest_part(s)[0]

    def lowest_part(self, s: Solved) -> tuple[float, str]:
        """The lowest point of the body and the bone it belongs to."""
        low, part = -1e9, ""
        for name, (r, a, b, *offset) in CONTACT.items():
            if name not in s.origins:
                continue
            (ox, oy), (tx, ty) = s.origins[name], s.tips[name]
            shift = 0.0
            if offset:
                length = math.hypot(tx - ox, ty - oy) or 1.0
                shift = offset[0] * (tx - ox) / length  # y of the clockwise normal times offset
            for t in (a, b):
                y = oy + (ty - oy) * t + shift + r
                if y > low:
                    low, part = y, name
        return low, part

    def solve(self, pose: Pose) -> Solved:
        root = pose.root or self.rest_root
        if "hips" not in pose.angles and "spine" in pose.angles:  # the pelvis turns with the torso
            follow = pose.angles["spine"] + self.rest_angles["hips"] - self.rest_angles["spine"]
            pose = replace(pose, angles={**pose.angles, "hips": follow})
        s = self._fk(root, pose.angles, pose.ik)
        for _ in range(8):
            if pose.plant is not None:
                bone, t, target = pose.plant
                (ox, oy), (tx, ty) = s.origins[bone], s.tips[bone]
                px, py = ox + (tx - ox) * t, oy + (ty - oy) * t
                root = (root[0] + target[0] - px, root[1] + target[1] - py)
            if pose.ground:
                root = (root[0], root[1] + FLOOR - pose.lift - self.lowest(s))
            s = self._fk(root, pose.angles, pose.ik)
            if pose.plant is None and not pose.ground:
                break
        return s

    def offsets(self, s: Solved, extra: dict[str, dict[str, float]] | None = None
                ) -> dict[str, dict[str, float]]:  # fmt: skip
        """Bone offsets from rest, as ``key_bones`` takes them."""
        result: dict[str, dict[str, float]] = {}
        for b in self.bones:
            delta = s.angles[b.name] - self.rest_angles[b.name]
            parent_delta = (s.angles[b.parent] - self.rest_angles[b.parent]) if b.parent else 0.0
            offset: dict[str, float] = {"rotation": round(_wrap(delta - parent_delta), 3)}
            if b.parent is None:
                offset["x"] = round(s.root[0] - self.rest_root[0], 3)
                offset["y"] = round(s.root[1] - self.rest_root[1], 3)
            offset.update((extra or {}).get(b.name, {}))
            result[b.name] = offset
        return result


# -- interpolation between key poses -----------------------------------------------------------


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp_point(a: Point, b: Point, t: float) -> Point:
    return _lerp(a[0], b[0], t), _lerp(a[1], b[1], t)


def _ease(t: float) -> float:
    return t * t * (3 - 2 * t)


def blend(rig: Rig, a: Pose, b: Pose, t: float) -> Pose:
    """The pose ``t`` of the way from ``a`` to ``b`` (eased by the caller)."""
    sa, sb = rig.solve(a), rig.solve(b)
    shared_ik = {c for c in a.ik if c in b.ik}
    ik_bones = {n for c in shared_ik for n in CHAINS[c]}
    # Joints, not world angles, are eased: each bone turns against its parent the short way, so
    # a knee or an elbow never swings through the wrong side on its way between two poses.
    angles: dict[str, float] = {}
    world: dict[str, float] = {}
    for bone in rig.bones:
        n, parent = bone.name, bone.parent
        wa, wb = sa.angles[n], sb.angles[n]
        if parent is None or parent in ik_bones:
            w = wa + _wrap(wb - wa) * t
        else:
            la, lb = _wrap(wa - sa.angles[parent]), _wrap(wb - sb.angles[parent])
            w = world[parent] + la + _wrap(lb - la) * t
        world[n] = w
        if n not in ik_bones:
            angles[n] = w
    ik = {c: Ik(_lerp_point(a.ik[c].target, b.ik[c].target, t), a.ik[c].bend) for c in shared_ik}
    plant = None
    if a.plant and b.plant and a.plant[:2] == b.plant[:2]:
        plant = (a.plant[0], a.plant[1], _lerp_point(a.plant[2], b.plant[2], t))
    ground = a.ground and b.ground
    extra: dict[str, dict[str, float]] = {}
    for name in set(a.extra) | set(b.extra):
        ea, eb = a.extra.get(name, {}), b.extra.get(name, {})
        for k in set(ea) | set(eb):
            default = 1.0 if k.startswith("scale") else 0.0
            extra.setdefault(name, {})[k] = _lerp(ea.get(k, default), eb.get(k, default), t)
    return Pose(root=_lerp_point(sa.root, sb.root, t), angles=angles, ik=ik, plant=plant,
                ground=ground, lift=_lerp(a.lift, b.lift, t), extra=extra)  # fmt: skip


def frames(rig: Rig, keys: list[tuple[int, Pose]], length: int) -> list[Pose]:
    """A pose for every frame 0 .. length - 1 of a loop: the keys eased one into the next, and
    the last one back into the first at ``length``."""
    keys = sorted(keys, key=lambda k: k[0])
    loop = [*keys, (length, keys[0][1])]
    result = []
    for f in range(length):
        i = max(j for j in range(len(loop) - 1) if loop[j][0] <= f)
        (f0, p0), (f1, p1) = loop[i], loop[i + 1]
        t = 0.0 if f1 == f0 else (f - f0) / (f1 - f0)
        result.append(p0 if t == 0 else blend(rig, p0, p1, _ease(t)))
    return result


def with_angles(pose: Pose, **angles: float) -> Pose:
    return replace(pose, angles={**pose.angles, **angles})


def key_animation(api: EditorApi, rig: Rig, name: str, poses: list[Pose], fps: float,
                  shadow: str | None = None) -> None:  # fmt: skip
    """Create the animation ``name`` with a key on every frame; the shadow fades while the body
    is off the floor."""
    api.create_animation(name, fps=fps, length=len(poses), loop=True)
    with api.session.history.transaction("Key exercise"):
        for frame, pose in enumerate(poses):
            solved = rig.solve(pose)
            api.key_bones(name, frame, rig.offsets(solved, pose.extra), interpolation="linear")
            if shadow is not None:
                gap = max(0.0, FLOOR - rig.lowest(solved))
                api.key_property(name, frame, [shadow], opacity=round(max(0.4, 1 - gap / 40), 3))


def describe(rig: Rig, pose: Pose) -> dict[str, Any]:
    """Joint positions of a solved pose, to check a pose by numbers."""
    s = rig.solve(pose)
    return {n: (round(s.tips[n][0]), round(s.tips[n][1])) for n in s.tips}


# -- anatomy checks ----------------------------------------------------------------------------

# Side view (facing right): how far each joint may bend, in degrees, measured so that the natural
# direction is positive (knees bend forward, elbows bend forward and up).
JOINT_LIMITS = {
    "knee": (-6.0, 165.0),
    "elbow": (-8.0, 160.0),
    "neck": (-60.0, 60.0),
    "waist": (-50.0, 135.0),
    "ankle": (-82.0, 75.0),
}


def joint_angles(s: Solved) -> dict[str, float]:
    """Side view joint bends of a solved pose (see ``JOINT_LIMITS``)."""
    a = s.angles
    result: dict[str, float] = {}
    if "spine" in a and "head" in a:
        result["neck"] = _wrap(a["head"] - a["spine"])
    for side in ("near", "far"):
        if f"thigh_{side}" not in a:
            continue
        result[f"knee_{side}"] = _wrap(a[f"shin_{side}"] - a[f"thigh_{side}"])
        result[f"elbow_{side}"] = -_wrap(a[f"forearm_{side}"] - a[f"upper_arm_{side}"])
        # the foot sits at about 80 degrees to the shin at rest
        result[f"ankle_{side}"] = _wrap(a[f"shin_{side}"] - a[f"foot_{side}"]) - 81.4
        # torso against thigh: 0 standing, positive folding forward (hip flexion)
        result[f"hip_{side}"] = _wrap((a["spine"] + 180) - a[f"thigh_{side}"])
    return result


def check(rig: Rig, poses: list[Pose], side_view: bool, on_floor: bool,
          allow: tuple[str, ...] | list[str] = ()) -> list[str]:  # fmt: skip
    """Anatomy and contact problems of an animation, one line each (empty when all is well)."""
    problems: list[str] = []
    seen: set[str] = set()

    def report(frame: int, text: str) -> None:
        key = text.split(" ")[0]
        if key not in seen:
            seen.add(key)
            problems.append(f"frame {frame}: {text}")

    for frame, pose in enumerate(poses):
        s = rig.solve(pose)
        low, part = rig.lowest_part(s)
        if low > FLOOR + 3:
            report(frame, f"through-floor by {low - FLOOR:.0f} ({part})")
        if on_floor and not pose.lift and low < FLOOR - 4:
            report(frame, f"floating {FLOOR - low:.0f} above the mat")
        for chain, gap in s.short.items():
            if gap > 2:
                report(frame, f"{chain}-short of its target by {gap:.0f}")
        if not side_view:
            continue
        for joint, value in joint_angles(s).items():
            if joint in allow:
                continue
            kind = joint.split("_")[0]
            if kind == "hip":
                lo, hi = -40.0, 175.0
            else:
                lo, hi = JOINT_LIMITS["waist" if kind == "waist" else kind]
            if not lo <= value <= hi:
                report(frame, f"{joint}-bent {value:.0f} (allowed {lo:.0f} to {hi:.0f})")
    return problems
