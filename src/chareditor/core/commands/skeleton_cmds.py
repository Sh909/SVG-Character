"""Skeleton commands: bones, poses and bindings.

Skeletons are immutable values, so every command replaces the document's
``skeletons`` list through ``SetProperties`` (one undo step; drags pass a
``merge_key``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from chareditor.core.animation import Animation
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.document import Document, Group
from chareditor.core.elements import Element
from chareditor.core.geometry.transform import Transform
from chareditor.core.i18n import tr
from chareditor.core.rig import binding_of, find_bone, find_skeleton
from chareditor.core.skeleton import (
    SMOOTH,
    Bone,
    BoneTransform,
    Skeleton,
    SkeletonError,
    offset_from,
)


def set_skeletons(
    doc: Document, skeletons: list[Skeleton], label: str, merge_key: str | None = None
) -> SetProperties:
    return SetProperties(doc.id, {"skeletons": list(skeletons)}, label, merge_key)


def update_skeleton(
    doc: Document,
    skeleton_id: str,
    edit: Callable[[Skeleton], Skeleton],
    label: str,
    merge_key: str | None = None,
) -> SetProperties:
    """Replace the skeleton ``skeleton_id`` by ``edit(skeleton)``."""
    if find_skeleton(doc, skeleton_id) is None:
        raise SkeletonError(tr("No skeleton {0!r}").format(skeleton_id))
    skeletons = [edit(s) if s.id == skeleton_id else s for s in doc.skeletons]
    return set_skeletons(doc, skeletons, label, merge_key)


def add_skeleton(doc: Document, skeleton: Skeleton) -> SetProperties:
    return set_skeletons(doc, [*doc.skeletons, skeleton], "Add skeleton")


def remove_skeleton(doc: Document, skeleton_id: str) -> SetProperties:
    skeleton = find_skeleton(doc, skeleton_id)
    removed = {b.id for b in skeleton.bones} if skeleton is not None else set()
    skeletons = [s for s in doc.skeletons if s.id != skeleton_id]
    return _with_animations_cleaned(doc, skeletons, removed, "Delete skeleton")


def add_bone(doc: Document, skeleton_id: str, bone: Bone) -> SetProperties:
    return update_skeleton(doc, skeleton_id, lambda s: s.with_bone(bone), "Add bone")


def set_bone(
    doc: Document, bone: Bone, label: str = "Edit bone", merge_key: str | None = None
) -> SetProperties:
    """Replace a bone (bind pose, length, name, color...)."""
    found = find_bone(doc, bone.id)
    if found is None:
        raise SkeletonError(tr("No bone {0!r}").format(bone.id))
    return update_skeleton(doc, found[0].id, lambda s: s.with_bone(bone), label, merge_key)


def remove_bones(doc: Document, bone_ids: list[str]) -> SetProperties:
    """Delete bones with their children and bindings."""
    wanted = set(bone_ids)
    removed: set[str] = set()
    skeletons = []
    for s in doc.skeletons:
        if any(s.bone(i) for i in wanted):
            trimmed = s.without_bones(wanted)
            removed |= {b.id for b in s.bones} - {b.id for b in trimmed.bones}
            s = trimmed
        skeletons.append(s)
    return _with_animations_cleaned(doc, skeletons, removed, "Delete bones")


def _with_animations_cleaned(
    doc: Document, skeletons: list[Skeleton], removed: set[str], label: str
) -> SetProperties:
    """Replace the skeletons and drop the animation tracks of removed bones."""
    animations = [a.without_bones(removed) for a in doc.animations]
    return SetProperties(doc.id, {"skeletons": list(skeletons), "animations": animations}, label)


def reparent_bone(doc: Document, bone_id: str, parent_id: str | None) -> SetProperties:
    found = find_bone(doc, bone_id)
    if found is None:
        raise SkeletonError(tr("No bone {0!r}").format(bone_id))
    skeleton = found[0]
    if parent_id is not None and skeleton.bone(parent_id) is None:
        raise SkeletonError(tr("The new parent must be in the same skeleton"))
    moved = skeleton.reparented(bone_id, parent_id)
    skeletons = [moved if s.id == skeleton.id else s for s in doc.skeletons]
    animations = [_rekeyed(a, skeleton, moved, bone_id, parent_id) for a in doc.animations]
    return SetProperties(
        doc.id, {"skeletons": skeletons, "animations": animations}, "Change bone parent"
    )


def connect_bone(
    doc: Document, bone_id: str, parent_id: str | None = None, merge_key: str | None = None
) -> SetProperties:
    """Make ``bone_id`` a connected child of ``parent_id`` (its current parent
    by default): its origin moves to the parent's tip, its direction stays
    (its children follow it)."""
    found = find_bone(doc, bone_id)
    if found is None:
        raise SkeletonError(tr("No bone {0!r}").format(bone_id))
    skeleton, bone = found
    parent_id = bone.parent if parent_id is None else parent_id
    if parent_id is None:
        raise SkeletonError(tr("The bone has no parent"))
    if skeleton.bone(parent_id) is None:
        raise SkeletonError(tr("The new parent must be in the same skeleton"))
    moved = skeleton.reparented(bone_id, parent_id) if parent_id != bone.parent else skeleton
    child = moved.get_bone(bone_id)
    length = moved.get_bone(parent_id).length
    moved = moved.with_bone(replace(child, bind=replace(child.bind, x=length, y=0.0)))
    skeletons = [moved if s.id == skeleton.id else s for s in doc.skeletons]
    animations = doc.animations
    if parent_id != bone.parent:
        animations = [_rekeyed(a, skeleton, moved, bone_id, parent_id) for a in animations]
    values = {"skeletons": skeletons, "animations": list(animations)}
    return SetProperties(doc.id, values, "Connect bone", merge_key)


def _rekeyed(
    animation: Animation, skeleton: Skeleton, moved: Skeleton, bone_id: str, parent_id: str | None
) -> Animation:
    """``animation`` with the keys of ``bone_id`` expressed relative to its new
    parent (``moved`` is the reparented skeleton), so the bone stays where it
    was at every key."""
    keys = animation.bone_tracks.get(bone_id)
    if not keys:
        return animation
    result = animation
    for key in keys:
        posed = skeleton.with_pose(animation.pose_for(skeleton, key.frame))  # old hierarchy
        worlds = posed.world_transforms(True)
        parent = worlds[parent_id] if parent_id is not None else Transform()
        local = BoneTransform.from_matrix(parent.inverted() @ worlds[bone_id])
        offset = offset_from(moved.get_bone(bone_id).bind, local)
        result = result.with_bone_key(bone_id, replace(key, offset=offset))
    return result


def set_pose_bone(
    doc: Document, bone_id: str, local: BoneTransform, merge_key: str | None = None
) -> SetProperties:
    """Pose one bone (its local transform in the current pose)."""
    found = find_bone(doc, bone_id)
    if found is None:
        raise SkeletonError(tr("No bone {0!r}").format(bone_id))
    return update_skeleton(
        doc, found[0].id, lambda s: s.with_pose(s.pose.with_local(found[1], local)), "Pose bone",
        merge_key,
    )  # fmt: skip


def reset_pose(doc: Document) -> SetProperties:
    """Every skeleton back to its bind pose."""
    return set_skeletons(doc, [s.at_rest() for s in doc.skeletons], "Reset to bind pose")


def bind_nodes(doc: Document, node_ids: list[str], bone_id: str) -> SetProperties:
    """Bind elements or groups rigidly to a bone (a node keeps one binding).

    Refused when a node is inside a bound (or selected) node or contains one:
    both would move it.
    """
    found = find_bone(doc, bone_id)
    if found is None:
        raise SkeletonError(tr("No bone {0!r}").format(bone_id))
    wanted = _bindable(doc, node_ids)
    target = found[0].id
    skeletons = []
    for s in doc.skeletons:
        s = s.without_bindings(wanted)
        if s.id == target:
            for node_id in node_ids:
                s = s.with_binding(node_id, bone_id)
        skeletons.append(s)
    return set_skeletons(doc, skeletons, "Bind to bone")


def bind_nodes_smooth(
    doc: Document, node_ids: list[str], skeleton_id: str, bones: tuple[str, ...] = ()
) -> SetProperties:
    """Bind elements or groups so that several bones bend them: ``bones``, or the whole
    skeleton when empty. Refused like ``bind_nodes`` when nodes contain each other."""
    skeleton = find_skeleton(doc, skeleton_id)
    if skeleton is None:
        raise SkeletonError(tr("No skeleton {0!r}").format(skeleton_id))
    if not skeleton.bones:
        raise SkeletonError(tr("The skeleton has no bones yet"))
    unknown = [b for b in bones if skeleton.bone(b) is None]
    if unknown:
        raise SkeletonError(tr("{0!r} is not a bone of this skeleton").format(unknown[0]))
    wanted = _bindable(doc, node_ids)
    listed_under = bones[0] if bones else skeleton.bones[0].id
    skeletons = []
    for s in doc.skeletons:
        s = s.without_bindings(wanted)
        if s.id == skeleton_id:
            for node_id in node_ids:
                s = s.with_binding(node_id, listed_under, SMOOTH, bones)
        skeletons.append(s)
    return set_skeletons(doc, skeletons, "Bind smooth")


def _bindable(doc: Document, node_ids: list[str]) -> set[str]:
    """The ids of ``node_ids``, or ``SkeletonError`` if they cannot be bound."""
    nodes = [doc.get(i) for i in node_ids]
    if not nodes or not all(isinstance(n, Element | Group) for n in nodes):
        raise SkeletonError(tr("Select objects or groups to bind"))
    wanted = {n.id for n in nodes}
    for node in nodes:
        related = [a.id for a in node.ancestors()] + [d.id for d in node.walk() if d is not node]
        if any(r in wanted or binding_of(doc, r) is not None for r in related):
            raise SkeletonError(
                tr("{0} is inside a bound object or contains one").format(node.name or node.id)
            )
    return wanted


def unbind_nodes(doc: Document, node_ids: list[str]) -> SetProperties:
    skeletons = [s.without_bindings(node_ids) for s in doc.skeletons]
    return set_skeletons(doc, skeletons, "Unbind from bone")
