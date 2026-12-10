"""Armature edits in the style of Blender, as pure functions on skeletons.

Everything here works at rest and returns a new ``Skeleton``. Poses and animation keys
are offsets from the bind pose, so they stay valid when bones move.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import NamedTuple

from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.i18n import tr
from chareditor.core.skeleton.bone import Bone, BoneTransform
from chareditor.core.skeleton.skeleton import Skeleton, SkeletonError

MIN_LENGTH = 0.01
# Pairs a name may end with to say which side of the body it is on.
_SIDES = ((".L", ".R"), (".l", ".r"), ("_L", "_R"), ("_l", "_r"), ("-L", "-R"))


def local_bind(parent_world: Transform | None, origin: Point, angle: float) -> BoneTransform:
    """Bind transform of a bone at ``origin`` (document) pointing at ``angle``."""
    world = Transform.translate(origin.x, origin.y) @ Transform.rotate(angle)
    local = world if parent_world is None else parent_world.inverted() @ world
    return BoneTransform.from_matrix(local)


def is_connected(child: Bone, parent: Bone) -> bool:
    """The child starts on the parent's tip."""
    return abs(child.bind.x - parent.length) < 1e-6 and abs(child.bind.y) < 1e-6


def mirror_name(name: str) -> str | None:
    """``name`` for the other side of the body; None if it names no side."""
    for left, right in _SIDES:
        if name.endswith(left):
            return name[: -len(left)] + right
        if name.endswith(right):
            return name[: -len(right)] + left
    return None


def unique_name(skeleton: Skeleton, name: str) -> str:
    """``name``, or with Blender's numbered ending if the skeleton already has it."""
    taken = {b.name for b in skeleton.bones}
    if name not in taken:
        return name
    # A copy of "arm.001" is "arm.002", not "arm.001.001".
    head, dot, tail = name.rpartition(".")
    base = head if dot and tail.isdigit() else name
    number = 1
    while f"{base}.{number:03}" in taken:
        number += 1
    return f"{base}.{number:03}"


def _direction(world: Transform) -> float:
    axis = world.map_vector((1.0, 0.0))
    return math.degrees(math.atan2(axis.y, axis.x))


def with_length(skeleton: Skeleton, bone_id: str, length: float) -> Skeleton:
    """The bone with a new length; children on its tip stay on the tip."""
    bone = skeleton.get_bone(bone_id)
    length = max(length, MIN_LENGTH)
    edited = skeleton.with_bone(replace(bone, length=length))
    for child in skeleton.children(bone_id):
        if is_connected(child, bone):
            edited = edited.with_bone(replace(child, bind=replace(child.bind, x=length)))
    return edited


def extruded(skeleton: Skeleton, bone_id: str) -> tuple[Skeleton, Bone]:
    """A new child on the bone's tip, going on in its direction, half as long."""
    bone = skeleton.get_bone(bone_id)
    new = Bone(
        name=unique_name(skeleton, bone.name or "Bone"),
        parent=bone.id,
        length=max(bone.length / 2.0, MIN_LENGTH),
        color=bone.color,
        bind=BoneTransform(x=bone.length),
    )
    return skeleton.with_bone(new), new


def duplicated(skeleton: Skeleton, bone_id: str) -> tuple[Skeleton, Bone]:
    """A copy of the bone and of all its children, on the same parent. Returns the copy."""
    edited = skeleton
    copies: dict[str, str] = {}

    def copy(bone: Bone, parent: str | None) -> Bone:
        nonlocal edited
        new = Bone(
            name=unique_name(edited, bone.name or "Bone"),
            parent=parent,
            length=bone.length,
            color=bone.color,
            bind=bone.bind,
        )
        edited = edited.with_bone(new)
        copies[bone.id] = new.id
        for child in skeleton.children(bone.id):
            copy(child, new.id)
        return new

    original = skeleton.get_bone(bone_id)
    return (lambda top: (edited, top))(copy(original, original.parent))


def subdivided(skeleton: Skeleton, bone_id: str, parts: int = 2) -> Skeleton:
    """The bone cut into a chain of ``parts`` that covers the same line. Its children move
    to the last piece; bound art and animation keys stay with the first."""
    if parts < 2:
        raise SkeletonError("A bone is cut into at least two")
    bone = skeleton.get_bone(bone_id)
    piece = bone.length / parts
    edited = skeleton.with_bone(replace(bone, length=piece))
    previous = bone.id
    for _ in range(parts - 1):
        new = Bone(
            name=unique_name(edited, bone.name or "Bone"),
            parent=previous,
            length=piece,
            color=bone.color,
            bind=BoneTransform(x=piece),
        )
        edited = edited.with_bone(new)
        previous = new.id
    moved = bone.length - piece  # where the last piece starts, along the old bone
    for child in skeleton.children(bone_id):
        bind = replace(child.bind, x=child.bind.x - moved)
        edited = edited.with_bone(replace(child, parent=previous, bind=bind))
    return edited


def flipped(skeleton: Skeleton, bone_id: str) -> Skeleton:
    """The bone pointing the other way, over the same line. Its children stay in place."""
    bone = skeleton.get_bone(bone_id)
    worlds = skeleton.world_transforms(False)
    world = worlds[bone_id]
    parent_world = worlds.get(bone.parent) if bone.parent else None
    bind = local_bind(parent_world, bone.tip(world), _direction(world) + 180.0)
    edited = skeleton.with_bone(replace(bone, bind=bind))
    new_world = edited.world_transforms(False)[bone_id]
    for child in skeleton.children(bone_id):
        local = BoneTransform.from_matrix(new_world.inverted() @ worlds[child.id])
        edited = edited.with_bone(replace(child, bind=local))
    return edited


class _Mirror(NamedTuple):
    bone: Bone
    target: str  # name on the other side


def symmetrized(skeleton: Skeleton, bone_id: str) -> Skeleton:
    """Mirror the bone and its children with a side in their name (``arm.L``) onto the
    other side (``arm.R``), creating or moving those bones. The mirror line is the
    vertical through the first root bone. Children with no side in their name are left."""
    roots = skeleton.children(None)
    center = skeleton.world_transforms(False)[roots[0].id].map((0.0, 0.0)).x
    order: list[_Mirror] = []

    def visit(bone: Bone) -> None:
        target = mirror_name(bone.name)
        if target is not None:
            order.append(_Mirror(bone, target))
        for child in skeleton.children(bone.id):
            visit(child)

    visit(skeleton.get_bone(bone_id))
    if not order:
        raise SkeletonError(tr("Name the bone with a side to mirror it, such as arm.L"))
    edited = skeleton
    for bone, target in order:
        rest = skeleton.world_transforms(False)[bone.id]
        origin, tip = rest.map((0.0, 0.0)), bone.tip(rest)
        origin = Point(2.0 * center - origin.x, origin.y)
        tip = Point(2.0 * center - tip.x, tip.y)
        angle = math.degrees(math.atan2(tip.y - origin.y, tip.x - origin.x))
        parent = _mirrored_parent(edited, bone)
        worlds = edited.world_transforms(False)
        bind = local_bind(worlds[parent] if parent is not None else None, origin, angle)
        existing = next((b for b in edited.bones if b.name == target), None)
        if existing is None:
            new = Bone(name=target, parent=parent, length=bone.length, color=bone.color, bind=bind)
            edited = edited.with_bone(new)
        else:
            moved = replace(existing, parent=parent, length=bone.length, bind=bind)
            edited = edited.with_bone(moved)
    return edited


def _mirrored_parent(skeleton: Skeleton, bone: Bone) -> str | None:
    """Parent of the mirror of ``bone``: its parent's mirror, or the same parent if the
    parent is in the middle of the body, as a spine is."""
    if bone.parent is None:
        return None
    parent = skeleton.bone(bone.parent)
    other = mirror_name(parent.name) if parent is not None else None
    found = next((b for b in skeleton.bones if b.name == other), None) if other else None
    return found.id if found is not None else bone.parent


def mirrored_offsets(
    skeleton: Skeleton, offsets: dict[str, BoneTransform]
) -> dict[str, BoneTransform]:
    """A pose flipped across the body: what ``arm.L`` does, ``arm.R`` does, mirrored."""
    result: dict[str, BoneTransform] = {}
    for bone_id, offset in offsets.items():
        bone = skeleton.bone(bone_id)
        if bone is None:
            continue
        other = mirror_name(bone.name)
        target = next((b for b in skeleton.bones if b.name == other), None) if other else None
        goes_to = target if target is not None else bone
        # A root moves on the page; a child in its parent's mirrored frame.
        x, y = (-offset.x, offset.y) if goes_to.parent is None else (offset.x, -offset.y)
        result[goes_to.id] = replace(offset, x=x, y=y, rotation=-offset.rotation)
    return result
