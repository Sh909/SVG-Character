"""Bone geometry on the canvas, shared by the bone, pose and selector tools
and the view.

Bones are shown at rest in edit mode and posed in pose mode, like the art.
"""

from __future__ import annotations

from dataclasses import dataclass

from chareditor.core.geometry.bezier import Line
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.session import Session
from chareditor.core.skeleton import Bone, Skeleton
from chareditor.tools.base import OverlayBone, OverlayBoneLink

# Screen pixels around a bone's origin / tip / body that count as a hit.
JOINT_RADIUS_PX = 7.0
BODY_TOLERANCE_PX = 5.0
# A child closer than this (document units) to its parent's tip is connected.
LINK_MIN_DISTANCE = 1e-6


@dataclass(frozen=True, slots=True)
class PlacedBone:
    skeleton: Skeleton
    bone: Bone
    world: Transform  # as shown (posed in pose mode)

    @property
    def origin(self) -> Point:
        return self.world.map((0.0, 0.0))

    @property
    def tip(self) -> Point:
        return self.bone.tip(self.world)


def placed_bones(session: Session) -> list[PlacedBone]:
    """Every bone of the visible skeletons, in drawing order."""
    rig, doc = session.rig, session.document
    result: list[PlacedBone] = []
    for skeleton in doc.skeletons:
        if not skeleton.visible:
            continue
        if rig.pose_mode:
            worlds = rig.displayed(doc, skeleton).world_transforms(True)
        else:
            worlds = skeleton.world_transforms(False)
        result += [PlacedBone(skeleton, b, worlds[b.id]) for b in skeleton.bones if b.id in worlds]
    return result


@dataclass(frozen=True, slots=True)
class BoneHit:
    placed: PlacedBone
    part: str  # "origin", "tip" or "body"


def bone_at(session: Session, pos: Point, pixel_size: float) -> BoneHit | None:
    """Topmost bone part under ``pos``; joints win over bodies, the selected
    bone over the others."""
    if not session.rig.show_bones:
        return None
    bones = placed_bones(session)
    selected = session.rig.selected_bone_id
    bones.sort(key=lambda p: p.bone.id == selected)
    joint = JOINT_RADIUS_PX * pixel_size
    for placed in reversed(bones):
        if placed.tip.distance_to(pos) <= joint:
            return BoneHit(placed, "tip")
        if placed.origin.distance_to(pos) <= joint:
            return BoneHit(placed, "origin")
    body = BODY_TOLERANCE_PX * pixel_size
    for placed in reversed(bones):
        if placed.bone.length > 0 and Line(placed.origin, placed.tip).distance_to(pos) <= body:
            return BoneHit(placed, "body")
    return None


def bone_overlays(
    session: Session, hot_bone: str | None = None
) -> list[OverlayBone | OverlayBoneLink]:
    """Bones as shown, plus a dashed link from each bone that does not start
    at its parent's tip to that tip."""
    if not session.rig.show_bones:
        return []
    selected = session.rig.selected_bone_id
    placed = placed_bones(session)
    by_id = {(p.skeleton.id, p.bone.id): p for p in placed}
    items: list[OverlayBone | OverlayBoneLink] = []
    for p in placed:
        parent = by_id.get((p.skeleton.id, p.bone.parent)) if p.bone.parent else None
        if parent is not None and parent.tip.distance_to(p.origin) > LINK_MIN_DISTANCE:
            items.append(OverlayBoneLink(p.origin, parent.tip))
    items += [
        OverlayBone(p.origin, p.tip, p.bone.color, p.bone.id == selected, p.bone.id == hot_bone)
        for p in placed
    ]
    return items
