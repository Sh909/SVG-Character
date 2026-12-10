"""Frame animations: keyframed bone poses, visibility, switch groups and
object properties.

Animations live in the document (one can move several skeletons). An
``Animation`` has a frame rate, a length in frames and these tracks:

- bone tracks: ``BoneKey`` s holding a bone's offset from its bind pose at a
  frame (see ``skeleton/pose.py``: edits of the rig carry over to every
  key); the pose between keys is interpolated (linear, step, ease in-out, or
  smooth curves through the keys: clamped or TCB; rotation takes the shortest
  way round). Bones without a track stay at rest.
- property tracks (``PROPERTY_KINDS``): ``PropertyKey`` s with an object's
  opacity, flat fill colour or flat stroke colour, interpolated like bones
  (colours channel by channel). On a group, opacity multiplies the opacity
  of every element inside it.
- visibility tracks: ``VisibilityKey`` s that show or hide a node from a frame
  on (step), for swaps such as mouth shapes or open / closed hands.
- switch tracks: ``SwitchKey`` s that choose the shown child of a switch
  group from a frame on (step).

Bone and property tracks are curves: before the first key and after the last
one the nearest key holds. Visibility and switch keys are changes from a frame
on: before the first one the object shows as the art stores it.
Animations are immutable values like skeletons: edits return a new one and
commands replace ``Document.animations``.

Keyframes (as in Synfig) are named animation-wide time marks, not keys.
Dragging an active keyframe retimes the keys around it, and with the
keyframe locks on, keying a track between two keyframes first keys it at
the neighbouring keyframes with the value it had there, so what the
keyframes show does not change (``with_locks``).
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Any, Protocol

from chareditor.core.geometry.transform import Point
from chareditor.core.ids import new_id
from chareditor.core.skeleton import BoneTransform, Pose, Skeleton
from chareditor.core.style import Color

DEFAULT_FPS = 12.0
DEFAULT_LENGTH = 24  # frames


class Interpolation(StrEnum):
    LINEAR = "linear"
    STEP = "step"
    EASE = "ease"  # ease in-out
    # Smooth curves through the keys (cubic Hermite, slopes from the
    # neighbouring keys). Clamped never overshoots the keyed values; TCB
    # (Kochanek-Bartels) is shaped by each key's tension, continuity and bias.
    CLAMPED = "clamped"
    TCB = "tcb"


SMOOTH = frozenset({Interpolation.CLAMPED, Interpolation.TCB})
# Interpolation of new keys.
DEFAULT_INTERPOLATION = Interpolation.CLAMPED


def _tcb_dict(key: BoneKey | PropertyKey | MeshKey, data: dict[str, Any]) -> dict[str, Any]:
    if (key.tension, key.continuity, key.bias) != (0.0, 0.0, 0.0):
        data["tcb"] = [key.tension, key.continuity, key.bias]
    return data


def _tcb_from(data: dict[str, Any]) -> tuple[float, float, float]:
    tension, continuity, bias = (float(v) for v in data.get("tcb", (0.0, 0.0, 0.0)))
    return tension, continuity, bias


@dataclass(frozen=True, slots=True)
class BoneKey:
    frame: int
    offset: BoneTransform  # from the bone's bind transform
    # How the pose moves from this key to the next one.
    interpolation: Interpolation = Interpolation.LINEAR
    # TCB parameters, each in [-1, 1] (used by Interpolation.TCB).
    tension: float = 0.0
    continuity: float = 0.0
    bias: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        data = {"frame": self.frame, "offset": self.offset.to_list(), "interp": self.interpolation}
        return _tcb_dict(self, data)

    @staticmethod
    def from_dict(data: dict[str, Any]) -> BoneKey:
        return BoneKey(
            int(data["frame"]),
            BoneTransform.from_list(data["offset"]),
            Interpolation(data.get("interp", Interpolation.LINEAR)),
            *_tcb_from(data),
        )


@dataclass(frozen=True, slots=True)
class PropertyKey:
    """Opacity (0..1) or a flat colour of an object at a frame."""

    frame: int
    value: float | Color
    interpolation: Interpolation = Interpolation.LINEAR
    tension: float = 0.0
    continuity: float = 0.0
    bias: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        value = self.value.to_hex(True) if isinstance(self.value, Color) else self.value
        return _tcb_dict(self, {"frame": self.frame, "value": value, "interp": self.interpolation})

    @staticmethod
    def from_dict(data: dict[str, Any]) -> PropertyKey:
        raw = data["value"]
        value = Color.from_hex(raw) if isinstance(raw, str) else float(raw)
        return PropertyKey(
            int(data["frame"]),
            value,
            Interpolation(data.get("interp", Interpolation.LINEAR)),
            *_tcb_from(data),
        )


@dataclass(frozen=True, slots=True)
class MeshKey:
    """All the offsets of an object's mesh at a frame."""

    frame: int
    offsets: tuple[Point, ...]
    interpolation: Interpolation = Interpolation.LINEAR
    tension: float = 0.0
    continuity: float = 0.0
    bias: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        data = {
            "frame": self.frame,
            "offsets": [[p.x, p.y] for p in self.offsets],
            "interp": self.interpolation,
        }
        return _tcb_dict(self, data)

    @staticmethod
    def from_dict(data: dict[str, Any]) -> MeshKey:
        tension, continuity, bias = _tcb_from(data)
        return MeshKey(
            int(data["frame"]),
            tuple(Point(float(x), float(y)) for x, y in data["offsets"]),
            Interpolation(data.get("interp", "linear")),
            tension,
            continuity,
            bias,
        )


@dataclass(frozen=True, slots=True)
class VisibilityKey:
    frame: int
    visible: bool

    def to_dict(self) -> dict[str, Any]:
        return {"frame": self.frame, "visible": self.visible}

    @staticmethod
    def from_dict(data: dict[str, Any]) -> VisibilityKey:
        return VisibilityKey(int(data["frame"]), bool(data["visible"]))


@dataclass(frozen=True, slots=True)
class SwitchKey:
    frame: int
    child: str  # id of the child the switch group shows from this frame on

    def to_dict(self) -> dict[str, Any]:
        return {"frame": self.frame, "child": self.child}

    @staticmethod
    def from_dict(data: dict[str, Any]) -> SwitchKey:
        return SwitchKey(int(data["frame"]), str(data["child"]))


@dataclass(frozen=True, slots=True)
class Keyframe:
    """An animation-wide time mark. Inactive keyframes neither lock nor
    retime keys."""

    frame: int
    name: str = ""
    active: bool = True

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"frame": self.frame}
        if self.name:
            data["name"] = self.name
        if not self.active:
            data["active"] = False
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Keyframe:
        return Keyframe(
            int(data["frame"]), str(data.get("name", "")), bool(data.get("active", True))
        )


@dataclass(frozen=True, slots=True)
class KeyframeLocks:
    """Keep what the previous (``past``) / next (``future``) keyframe shows
    when keying between keyframes."""

    past: bool = False
    future: bool = False


NO_LOCKS = KeyframeLocks()


type Key = BoneKey | PropertyKey | VisibilityKey | SwitchKey | MeshKey
# Animatable object properties (track kinds) and the Style field each sets.
PROPERTY_KINDS = ("opacity", "fill", "stroke")
# Track kinds (timeline rows and key commands): Animation field and JSON key.
TRACK_FIELDS = {
    "bone": "bone_tracks",
    "opacity": "opacity_tracks",
    "fill": "fill_tracks",
    "stroke": "stroke_tracks",
    "visibility": "visibility_tracks",
    "switch": "switch_tracks",
    "mesh": "mesh_tracks",
}
_JSON_KEYS = {
    "bone": "bones",
    "opacity": "opacity",
    "fill": "fill",
    "stroke": "stroke",
    "visibility": "visibility",
    "switch": "switches",
    "mesh": "meshes",
}
_KEY_TYPES: dict[str, Any] = {
    "bone": BoneKey,
    "opacity": PropertyKey,
    "fill": PropertyKey,
    "stroke": PropertyKey,
    "visibility": VisibilityKey,
    "switch": SwitchKey,
    "mesh": MeshKey,
}
# Kinds whose keys have an interpolation.
INTERPOLATED_KINDS = frozenset({"bone", "mesh", *PROPERTY_KINDS})


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp_angle(a: float, b: float, t: float) -> float:
    """Interpolate degrees the shortest way round."""
    delta = (b - a + 180.0) % 360.0 - 180.0
    return a + delta * t


def interpolate(a: BoneTransform, b: BoneTransform, t: float) -> BoneTransform:
    return BoneTransform(
        _lerp(a.x, b.x, t),
        _lerp(a.y, b.y, t),
        _lerp_angle(a.rotation, b.rotation, t),
        _lerp(a.scale_x, b.scale_x, t),
        _lerp(a.scale_y, b.scale_y, t),
    )


def _eased(t: float, interpolation: Interpolation) -> float:
    if interpolation == Interpolation.STEP:
        return 0.0
    if interpolation == Interpolation.EASE:
        return t * t * (3 - 2 * t)
    return t


class _Interpolated(Protocol):
    @property
    def frame(self) -> int: ...
    @property
    def interpolation(self) -> Interpolation: ...
    @property
    def tension(self) -> float: ...
    @property
    def continuity(self) -> float: ...
    @property
    def bias(self) -> float: ...


_ROTATION = 2  # index of the rotation in BoneTransform.to_list()


def _bone_channels(keys: Sequence[BoneKey]) -> list[list[float]]:
    """Channel values of ``keys`` (x, y, rotation, scale x, scale y), each
    rotation unwrapped so every step takes the shortest way round."""
    values: list[list[float]] = []
    for key in keys:
        value = key.offset.to_list()
        if values:
            previous = values[-1][_ROTATION]
            value[_ROTATION] = previous + (value[_ROTATION] - previous + 180.0) % 360.0 - 180.0
        values.append(value)
    return values


def _mesh_channels(keys: Sequence[MeshKey]) -> list[list[float]]:
    return [[c for p in k.offsets for c in (p.x, p.y)] for k in keys]


def _mesh_value(keys: tuple[MeshKey, ...], frame: float) -> tuple[Point, ...]:
    if frame <= keys[0].frame:
        return keys[0].offsets
    if frame >= keys[-1].frame:
        return keys[-1].offsets
    channels = _between(keys, _mesh_channels(keys), frame)
    return tuple(Point(channels[i], channels[i + 1]) for i in range(0, len(channels), 2))


def _property_channels(keys: Sequence[PropertyKey]) -> list[list[float]]:
    return [
        [k.value.r, k.value.g, k.value.b, k.value.a] if isinstance(k.value, Color)
        else [float(k.value)]
        for k in keys
    ]  # fmt: skip


def _slope(key: _Interpolated, frames: list[int], p: list[float], j: int, outgoing: bool) -> float:
    """Slope (value per frame) of a smooth curve at key ``j`` of ``p`` (one
    channel). The first and last keys of a track get 0: the value holds
    outside them, so motion starts and stops without a jump in speed."""
    if j == 0 or j == len(p) - 1:
        return 0.0
    h0, h1 = frames[j] - frames[j - 1], frames[j + 1] - frames[j]
    d0, d1 = (p[j] - p[j - 1]) / h0, (p[j + 1] - p[j]) / h1
    if key.interpolation == Interpolation.TCB:
        t, c, b = key.tension, key.continuity, key.bias
        if outgoing:
            w0, w1 = (1 - t) * (1 + c) * (1 + b) / 2, (1 - t) * (1 - c) * (1 - b) / 2
        else:
            w0, w1 = (1 - t) * (1 - c) * (1 + b) / 2, (1 - t) * (1 + c) * (1 - b) / 2
        return w0 * d0 + w1 * d1
    # Clamped: Steffen's monotone slope (flat at a peak or valley, and never
    # steep enough to overshoot the neighbouring keys).
    if d0 * d1 <= 0:
        return 0.0
    mean = (d0 * h1 + d1 * h0) / (h0 + h1)
    return math.copysign(min(2 * abs(d0), 2 * abs(d1), abs(mean)), d0)


@dataclass(frozen=True, slots=True)
class _Arrival:
    """A non-smooth key reached with the curve of the previous smooth key."""

    frame: int
    interpolation: Interpolation
    tension: float = 0.0
    continuity: float = 0.0
    bias: float = 0.0


def _smooth(
    keys: Sequence[_Interpolated], values: list[list[float]], i: int, frame: float
) -> list[float]:
    """Channels at ``frame`` on the smooth curve from ``keys[i]`` to the next key."""
    lo, hi = max(i - 1, 0), min(i + 3, len(keys))
    frames = [k.frame for k in keys[lo:hi]]
    window = values[lo:hi]
    ja = i - lo
    a, b = keys[i], keys[i + 1]
    if b.interpolation not in SMOOTH:
        b = _Arrival(b.frame, a.interpolation)
    h = b.frame - a.frame
    s = (frame - a.frame) / h
    h00, h10 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s
    h01, h11 = -2 * s**3 + 3 * s**2, s**3 - s**2
    channels = []
    for ch in range(len(window[0])):
        p = [v[ch] for v in window]
        m0 = _slope(a, frames, p, ja, outgoing=True) * h
        m1 = _slope(b, frames, p, ja + 1, outgoing=False) * h
        channels.append(h00 * p[ja] + h10 * m0 + h01 * p[ja + 1] + h11 * m1)
    return channels


def _between(keys: Sequence[_Interpolated], values: list[list[float]], frame: float) -> list[float]:
    """Channels at ``frame``, strictly between the first and last key."""
    for i, (a, b) in enumerate(itertools.pairwise(keys)):
        if a.frame <= frame < b.frame:
            if a.interpolation in SMOOTH:
                return _smooth(keys, values, i, frame)
            t = _eased((frame - a.frame) / (b.frame - a.frame), a.interpolation)
            return [_lerp(x, y, t) for x, y in zip(values[i], values[i + 1], strict=True)]
    return values[-1]


def _with_key[K: (BoneKey, PropertyKey, VisibilityKey, SwitchKey, MeshKey)](
    keys: tuple[K, ...], key: K
) -> tuple[K, ...]:
    """``keys`` with ``key`` added (replacing one at the same frame), sorted."""
    kept = [k for k in keys if k.frame != key.frame]
    return tuple(sorted([*kept, key], key=lambda k: k.frame))


def _with_keyframe(keyframes: tuple[Keyframe, ...], keyframe: Keyframe) -> tuple[Keyframe, ...]:
    kept = [k for k in keyframes if k.frame != keyframe.frame]
    return tuple(sorted([*kept, keyframe], key=lambda k: k.frame))


def _closed[K: (BoneKey, PropertyKey, MeshKey)](keys: tuple[K, ...], length: int) -> tuple[K, ...]:
    """``keys`` with copies of the last ones before the start and of the first ones after the
    end, so a track goes on from its last key to its first as if it had no end. Two on each side:
    a curve's slope at a key needs its neighbours, and the outermost keys have none."""
    count = len(keys)
    return tuple(
        replace(keys[i % count], frame=keys[i % count].frame + (i // count) * length)
        for i in range(-2, count + 2)
    )


def _property_value(keys: tuple[PropertyKey, ...], frame: float) -> float | Color:
    """Value of a property track at ``frame``: opacity clamped to 0..1,
    colours rounded to 0..255."""
    if frame <= keys[0].frame:
        return keys[0].value
    if frame >= keys[-1].frame:
        return keys[-1].value
    channels = _between(keys, _property_channels(keys), frame)
    if len(channels) == 1:
        return min(1.0, max(0.0, channels[0]))
    r, g, b, a = (min(255, max(0, round(c))) for c in channels)
    return Color(r, g, b, a)


def _held[K: (VisibilityKey, SwitchKey)](keys: tuple[K, ...], frame: float) -> K | None:
    """The last key at or before ``frame``, if any."""
    current = None
    for key in keys:
        if key.frame <= frame:
            current = key
    return current


@dataclass(frozen=True)
class Animation:
    id: str = field(default_factory=lambda: new_id("animation"))
    name: str = "Animation"
    fps: float = DEFAULT_FPS
    length: int = DEFAULT_LENGTH
    loop: bool = True
    # A loop's last keys go on to its first ones, so no key is needed to come back.
    close_loop: bool = False
    bone_tracks: Mapping[str, tuple[BoneKey, ...]] = field(default_factory=dict)
    opacity_tracks: Mapping[str, tuple[PropertyKey, ...]] = field(default_factory=dict)
    fill_tracks: Mapping[str, tuple[PropertyKey, ...]] = field(default_factory=dict)
    stroke_tracks: Mapping[str, tuple[PropertyKey, ...]] = field(default_factory=dict)
    visibility_tracks: Mapping[str, tuple[VisibilityKey, ...]] = field(default_factory=dict)
    switch_tracks: Mapping[str, tuple[SwitchKey, ...]] = field(default_factory=dict)
    # Object or group id -> the offsets of its mesh, curves like bones.
    mesh_tracks: Mapping[str, tuple[MeshKey, ...]] = field(default_factory=dict)
    keyframes: tuple[Keyframe, ...] = ()  # sorted by frame

    def tracks(self, kind: str) -> Mapping[str, tuple[Key, ...]]:
        """The tracks of a kind (a key of ``TRACK_FIELDS``)."""
        return getattr(self, TRACK_FIELDS[kind])

    # --- evaluation -------------------------------------------------------------

    def _keys_to_evaluate[K: (BoneKey, PropertyKey, MeshKey)](
        self, keys: tuple[K, ...]
    ) -> tuple[K, ...]:
        return _closed(keys, self.length) if self.loop and self.close_loop and keys else keys

    def bone_offset_at(self, bone_id: str, frame: float) -> BoneTransform | None:
        """Interpolated offset of ``bone_id`` from its bind pose (None without
        a track)."""
        keys = self.bone_tracks.get(bone_id)
        if not keys:
            return None
        keys = self._keys_to_evaluate(keys)
        if frame <= keys[0].frame:
            return keys[0].offset
        if frame >= keys[-1].frame:
            return keys[-1].offset
        return BoneTransform(*_between(keys, _bone_channels(keys), frame))

    def pose_for(self, skeleton: Skeleton, frame: float) -> Pose:
        """Pose of ``skeleton`` at ``frame`` (bones without keys at rest)."""
        offsets: dict[str, BoneTransform] = {}
        for bone in skeleton.bones:
            offset = self.bone_offset_at(bone.id, frame)
            if offset is not None:
                offsets[bone.id] = offset
        return Pose(offsets)

    def property_at(self, kind: str, frame: float) -> dict[str, float | Color]:
        """Value of property ``kind`` (``PROPERTY_KINDS``) for each node with a
        track: opacity clamped to 0..1, colours rounded to 0..255."""
        tracks: Mapping[str, tuple[PropertyKey, ...]] = getattr(self, TRACK_FIELDS[kind])
        return {
            node_id: _property_value(self._keys_to_evaluate(keys), frame)
            for node_id, keys in tracks.items()
            if keys
        }

    def mesh_at(self, frame: float) -> dict[str, tuple[Point, ...]]:
        """Interpolated mesh offsets of each object with a mesh track."""
        return {
            n: _mesh_value(self._keys_to_evaluate(keys), frame)
            for n, keys in self.mesh_tracks.items()
            if keys
        }

    def visibility_at(self, frame: float) -> dict[str, bool]:
        """Visibility of the nodes keyed at or before ``frame``."""
        held = ((n, _held(keys, frame)) for n, keys in self.visibility_tracks.items())
        return {n: key.visible for n, key in held if key is not None}

    def switch_at(self, frame: float) -> dict[str, str]:
        """Active child of the switch groups keyed at or before ``frame``."""
        held = ((g, _held(keys, frame)) for g, keys in self.switch_tracks.items())
        return {g: key.child for g, key in held if key is not None}

    def has_bone_key(self, bone_id: str, frame: int) -> bool:
        return any(k.frame == frame for k in self.bone_tracks.get(bone_id, ()))

    def key_frames(self) -> list[int]:
        """Every frame that has a key in some track."""
        return sorted(
            {k.frame for kind in TRACK_FIELDS for keys in self.tracks(kind).values() for k in keys}
        )

    @property
    def duration(self) -> float:
        """Seconds."""
        return self.length / self.fps if self.fps > 0 else 0.0

    # --- edits (return new animations) ------------------------------------------

    def with_key(self, kind: str, track: str, key: Key) -> Animation:
        """Add ``key`` to a track of ``kind`` (replacing one at its frame)."""
        keys = _with_key(self.tracks(kind).get(track, ()), key)  # type: ignore[type-var]
        return replace(self, **{TRACK_FIELDS[kind]: {**self.tracks(kind), track: keys}})

    def without_key(self, kind: str, track: str, frame: int) -> Animation:
        """Delete one key of a track of ``kind`` (and the track when empty)."""
        keys = tuple(k for k in self.tracks(kind).get(track, ()) if k.frame != frame)
        tracks = {**self.tracks(kind), track: keys}
        if not keys:
            del tracks[track]
        return replace(self, **{TRACK_FIELDS[kind]: tracks})

    def with_bone_key(self, bone_id: str, key: BoneKey) -> Animation:
        return self.with_key("bone", bone_id, key)

    def without_bone_key(self, bone_id: str, frame: int) -> Animation:
        return self.without_key("bone", bone_id, frame)

    def with_visibility_key(self, node_id: str, key: VisibilityKey) -> Animation:
        return self.with_key("visibility", node_id, key)

    def without_visibility_key(self, node_id: str, frame: int) -> Animation:
        return self.without_key("visibility", node_id, frame)

    def with_switch_key(self, group_id: str, key: SwitchKey) -> Animation:
        return self.with_key("switch", group_id, key)

    def without_switch_key(self, group_id: str, frame: int) -> Animation:
        return self.without_key("switch", group_id, frame)

    def with_key_moved(self, kind: str, track: str, from_frame: int, to_frame: int) -> Animation:
        """Move one key of a track of ``kind`` in time; a key already at
        ``to_frame`` is replaced."""
        key = next((k for k in self.tracks(kind).get(track, ()) if k.frame == from_frame), None)
        if key is None or from_frame == to_frame:
            return self
        moved = replace(key, frame=to_frame)
        return self.without_key(kind, track, from_frame).with_key(kind, track, moved)

    def with_keys_moved(self, from_frame: int, to_frame: int) -> Animation:
        """Move every key at ``from_frame`` to ``to_frame`` (replacing keys there)."""

        def move(keys: tuple[Key, ...]) -> tuple[Key, ...]:
            moved = [replace(k, frame=to_frame) for k in keys if k.frame == from_frame]
            if not moved:
                return keys
            kept = [k for k in keys if k.frame not in (from_frame, to_frame)]
            return tuple(sorted([*kept, *moved], key=lambda k: k.frame))

        fields = {
            name: {t: move(keys) for t, keys in self.tracks(kind).items()}
            for kind, name in TRACK_FIELDS.items()
        }
        return replace(self, **fields)  # type: ignore[arg-type]

    def without_frame_keys(self, frame: int) -> Animation:
        """Delete every key at ``frame``."""
        animation = self
        for kind in TRACK_FIELDS:
            for track in list(self.tracks(kind)):
                animation = animation.without_key(kind, track, frame)
        return animation

    def without_bones(self, bone_ids: set[str]) -> Animation:
        tracks = {b: k for b, k in self.bone_tracks.items() if b not in bone_ids}
        return replace(self, bone_tracks=tracks)

    def sampled_key(self, kind: str, track: str, frame: int) -> Key | None:
        """A key at ``frame`` holding what the track shows there (the key
        itself when there is one; else the interpolation of the key in
        effect). None without a track, or before the first key of a track
        that changes from a frame on (it shows the stored art there)."""
        keys = self.tracks(kind).get(track, ())
        if not keys:
            return None
        if isinstance(keys[0], VisibilityKey | SwitchKey) and keys[0].frame > frame:
            return None
        current = keys[0]
        for key in keys:
            if key.frame <= frame:
                current = key
        if current.frame == frame:
            return current
        if isinstance(current, BoneKey):
            return replace(current, frame=frame, offset=self.bone_offset_at(track, frame))
        if isinstance(current, PropertyKey):
            closed = self._keys_to_evaluate(keys)  # type: ignore[type-var]
            return replace(current, frame=frame, value=_property_value(closed, frame))  # type: ignore[arg-type]
        if isinstance(current, MeshKey):
            closed = self._keys_to_evaluate(keys)  # type: ignore[type-var]
            return replace(current, frame=frame, offsets=_mesh_value(closed, frame))  # type: ignore[arg-type]
        return replace(current, frame=frame)

    # --- keyframes ----------------------------------------------------------------

    def keyframe_at(self, frame: int) -> Keyframe | None:
        return next((k for k in self.keyframes if k.frame == frame), None)

    def neighbour_keyframes(
        self, frame: int, active_only: bool = True
    ) -> tuple[int | None, int | None]:
        """Frames of the keyframes just before and just after ``frame``."""
        frames = [k.frame for k in self.keyframes if k.active or not active_only]
        before = [f for f in frames if f < frame]
        after = [f for f in frames if f > frame]
        return (before[-1] if before else None), (after[0] if after else None)

    def with_keyframe(self, keyframe: Keyframe) -> Animation:
        """Add ``keyframe`` (replacing one at its frame)."""
        return replace(self, keyframes=_with_keyframe(self.keyframes, keyframe))

    def without_keyframe(self, frame: int) -> Animation:
        return replace(self, keyframes=tuple(k for k in self.keyframes if k.frame != frame))

    def with_locks(
        self, kind: str, track: str, frame: int, locks: KeyframeLocks, rest: Key | None = None
    ) -> Animation:
        """Before keying a track at ``frame``: key it at the neighbouring
        active keyframes (past and / or future, as ``locks`` says) that have
        no key on it, with the value it shows there now (``rest``, moved to
        the keyframe, for a track without keys)."""
        before, after = self.neighbour_keyframes(frame)
        result = self
        for keyframe, locked in ((before, locks.past), (after, locks.future)):
            if keyframe is None or not locked:
                continue
            if any(k.frame == keyframe for k in result.tracks(kind).get(track, ())):
                continue
            key = self.sampled_key(kind, track, keyframe)
            if key is None and rest is not None:
                key = replace(rest, frame=keyframe)
            if key is not None:
                result = result.with_key(kind, track, key)
        return result

    def keyframe_range(self, frame: int) -> tuple[int, int | None]:
        """Frames the keyframe at ``frame`` can be dragged to: between its
        neighbouring keyframes (no upper limit after the last one)."""
        before, after = self.neighbour_keyframes(frame, active_only=False)
        low = before + 1 if before is not None else 0
        return low, (after - 1 if after is not None else None)

    def with_keyframe_moved(self, from_frame: int, to_frame: int) -> Animation:
        """Move the keyframe at ``from_frame`` to ``to_frame`` (clamped to
        ``keyframe_range``). An inactive keyframe moves alone. An active one
        takes the keys at its frame along and retimes the keys around it (as
        Synfig does): those after the previous active keyframe (or frame 0,
        which stays) are scaled to end at ``to_frame``, those before the next
        active keyframe are scaled to start there; after the last keyframe
        they shift with it (the animation grows to fit). Inactive keyframes
        in between are retimed like keys. Keys that land on the same frame
        keep one: the moved key, then a key that did not move, then the
        later one."""
        keyframe = self.keyframe_at(from_frame)
        if keyframe is None:
            return self
        low, high = self.keyframe_range(from_frame)
        to = max(to_frame, low) if high is None else min(max(to_frame, low), high)
        if to == from_frame:
            return self
        if not keyframe.active:
            return self.without_keyframe(from_frame).with_keyframe(replace(keyframe, frame=to))
        before, after = self.neighbour_keyframes(from_frame)
        start = before if before is not None else 0

        def scaled(t: int, a: int, b: int, new_a: int, new_b: int) -> int:
            """``t`` in [a, b] mapped to [new_a, new_b]."""
            return new_a + math.floor((t - a) * (new_b - new_a) / (b - a) + 0.5)  # .5 rounds up

        def retime(t: int) -> int:
            if t == from_frame:
                return to
            if t < from_frame:
                return t if t <= start else scaled(t, start, from_frame, start, to)
            if after is None:
                return t + to - from_frame
            return t if t >= after else scaled(t, from_frame, after, to, after)

        def retimed[T: (BoneKey, PropertyKey, VisibilityKey, SwitchKey, Keyframe)](
            items: tuple[T, ...],
        ) -> tuple[T, ...]:
            def priority(item: T) -> tuple[bool, bool, int]:
                return item.frame == from_frame, retime(item.frame) == item.frame, item.frame

            landed: dict[int, T] = {}
            for item in sorted(items, key=priority):  # the last one landing on a frame stays
                landed[retime(item.frame)] = replace(item, frame=retime(item.frame))
            return tuple(sorted(landed.values(), key=lambda k: k.frame))

        fields: dict[str, Any] = {
            name: {t: retimed(keys) for t, keys in self.tracks(kind).items()}
            for kind, name in TRACK_FIELDS.items()
        }
        fields["keyframes"] = retimed(self.keyframes)
        frames = [k.frame for name in TRACK_FIELDS.values()
                  for keys in fields[name].values() for k in keys]  # fmt: skip
        last = max([*frames, *(k.frame for k in fields["keyframes"])])
        return replace(self, length=max(self.length, last + 1), **fields)

    def with_keyframe_duplicated(
        self,
        from_frame: int,
        to_frame: int,
        rest: Callable[[str, str, int], Key | None] = lambda _kind, _track, _frame: None,
    ) -> Animation:
        """Key every track at ``to_frame`` with what it shows at the keyframe
        at ``from_frame``, and put a copy of the keyframe there (the
        animation grows to fit). ``rest(kind, track, frame)`` gives the key for
        what a track shows where no key rules it (``rest_key``)."""
        keyframe = self.keyframe_at(from_frame)
        if keyframe is None or to_frame == from_frame:
            return self
        result = self
        for kind in TRACK_FIELDS:
            for track in self.tracks(kind):
                key = self.sampled_key(kind, track, from_frame) or rest(kind, track, to_frame)
                if key is not None:
                    result = result.with_key(kind, track, replace(key, frame=to_frame))
        result = result.with_keyframe(replace(keyframe, frame=to_frame))
        return replace(result, length=max(result.length, to_frame + 1))

    # --- serialization ----------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "fps": self.fps,
            "length": self.length,
            "loop": self.loop,
        }
        if self.close_loop:
            data["close_loop"] = True
        for kind, key in _JSON_KEYS.items():
            data[key] = {t: [k.to_dict() for k in keys] for t, keys in self.tracks(kind).items()}
        if self.keyframes:
            data["keyframes"] = [k.to_dict() for k in self.keyframes]
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Animation:
        tracks = {
            TRACK_FIELDS[kind]: {
                str(t): tuple(
                    sorted((_KEY_TYPES[kind].from_dict(k) for k in keys), key=lambda k: k.frame)
                )
                for t, keys in data.get(key, {}).items()
            }
            for kind, key in _JSON_KEYS.items()
        }
        return Animation(
            id=str(data.get("id") or new_id("animation")),
            name=str(data.get("name", "Animation")),
            fps=float(data.get("fps", DEFAULT_FPS)),
            length=max(1, int(data.get("length", DEFAULT_LENGTH))),
            loop=bool(data.get("loop", True)),
            close_loop=bool(data.get("close_loop", False)),
            keyframes=tuple(
                sorted(
                    (Keyframe.from_dict(k) for k in data.get("keyframes", ())),
                    key=lambda k: k.frame,
                )
            ),
            **tracks,
        )
