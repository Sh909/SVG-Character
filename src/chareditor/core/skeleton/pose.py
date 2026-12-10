"""Poses: per-bone offsets from the bind pose.

A ``Pose`` stores, for the bones that are not at rest, an *offset* from the
bone's bind transform (``bone.apply_offset``): position added, rotation added,
scale multiplied. Offsets survive later edits of the rig: moving a bone's rest
position (or its length) in edit mode moves it in every pose and animation
key too, as in Spine. An empty pose is the rest pose. Animation frames are
poses too: interpolating two frames mixes their offsets, and IK will write
rotations into one.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from chareditor.core.skeleton.bone import (
    REST_OFFSET,
    Bone,
    BoneTransform,
    apply_offset,
    offset_from,
)


@dataclass(frozen=True)
class Pose:
    offsets: Mapping[str, BoneTransform] = field(default_factory=dict)

    def get(self, bone: Bone) -> BoneTransform:
        """The bone's local transform in this pose."""
        offset = self.offsets.get(bone.id)
        return apply_offset(bone.bind, offset) if offset is not None else bone.bind

    def offset(self, bone_id: str) -> BoneTransform:
        return self.offsets.get(bone_id, REST_OFFSET)

    def is_rest(self) -> bool:
        return not self.offsets

    def with_offset(self, bone_id: str, offset: BoneTransform) -> Pose:
        return Pose({**self.offsets, bone_id: offset})

    def with_local(self, bone: Bone, local: BoneTransform) -> Pose:
        """The pose with ``bone`` at the local transform ``local``."""
        return self.with_offset(bone.id, offset_from(bone.bind, local))

    def without(self, bone_ids: Iterable[str]) -> Pose:
        drop = set(bone_ids)
        return Pose({k: v for k, v in self.offsets.items() if k not in drop})

    def to_dict(self) -> dict[str, Any]:
        return {bone_id: t.to_list() for bone_id, t in self.offsets.items()}

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Pose:
        return Pose({str(k): BoneTransform.from_list(v) for k, v in data.items()})
