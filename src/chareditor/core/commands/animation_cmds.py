"""Animation commands: animations, keys and keyframes.

Animations are immutable values, so every command replaces the document's
``animations`` list through ``SetProperties`` (one undo step; drags pass a
``merge_key``). ``pose_bone`` is the single entry point for posing a bone in
pose mode: it keys the active animation (auto-key), keeps the change pending
(auto-key off) or edits the skeleton's free pose (no active animation).
Commands that key a track take the keyframe locks (``locked``).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import replace

from chareditor.core.animation import (
    DEFAULT_INTERPOLATION,
    NO_LOCKS,
    Animation,
    BoneKey,
    Interpolation,
    Key,
    Keyframe,
    KeyframeLocks,
    MeshKey,
    PropertyKey,
    SwitchKey,
    VisibilityKey,
)
from chareditor.core.commands.base import Command
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.commands.skeleton_cmds import set_pose_bone
from chareditor.core.document import Document, Group
from chareditor.core.elements import Element
from chareditor.core.i18n import tr
from chareditor.core.rig import RigState, find_animation, find_bone
from chareditor.core.skeleton import BoneTransform, SkeletonError, offset_from
from chareditor.core.style import Color


class AnimationError(ValueError):
    """Invalid animation edit (message for the user)."""


def set_animations(
    doc: Document, animations: list[Animation], label: str, merge_key: str | None = None
) -> SetProperties:
    return SetProperties(doc.id, {"animations": list(animations)}, label, merge_key)


def update_animation(
    doc: Document,
    animation_id: str,
    edit: Callable[[Animation], Animation],
    label: str,
    merge_key: str | None = None,
) -> SetProperties:
    if find_animation(doc, animation_id) is None:
        raise AnimationError(tr("No animation {0!r}").format(animation_id))
    animations = [edit(a) if a.id == animation_id else a for a in doc.animations]
    return set_animations(doc, animations, label, merge_key)


def add_animation(doc: Document, animation: Animation) -> SetProperties:
    return set_animations(doc, [*doc.animations, animation], "Add animation")


def remove_animation(doc: Document, animation_id: str) -> SetProperties:
    animations = [a for a in doc.animations if a.id != animation_id]
    return set_animations(doc, animations, "Delete animation")


def rest_key(doc: Document, kind: str, track: str, frame: int) -> Key | None:
    """A key at ``frame`` with what a track of ``kind`` shows without keys:
    the bind pose, the stored opacity / flat colour, visibility or switch
    child (None when it cannot be keyed, e.g. a gradient fill)."""
    if kind == "bone":
        return BoneKey(frame, BoneTransform(), DEFAULT_INTERPOLATION)
    node = doc.find(track)
    if node is None:
        return None
    if kind == "mesh":
        mesh = getattr(node, "mesh", None)
        return MeshKey(frame, mesh.offsets, DEFAULT_INTERPOLATION) if mesh is not None else None
    if kind == "visibility":
        return VisibilityKey(frame, node.visible)
    if kind == "switch":
        child = node.active_child_id() if isinstance(node, Group) else None
        return SwitchKey(frame, child) if child is not None else None
    if kind == "opacity" and isinstance(node, Group):
        return PropertyKey(frame, 1.0, DEFAULT_INTERPOLATION)  # a multiplier
    if not isinstance(node, Element):
        return None
    value = getattr(node.style, kind)
    if not isinstance(value, float | int | Color):
        return None
    return PropertyKey(frame, value, DEFAULT_INTERPOLATION)


def locked(
    doc: Document, animation: Animation, kind: str, track: str, frame: int, locks: KeyframeLocks
) -> Animation:
    """``animation`` ready for keying a track at ``frame``: keyed at the
    neighbouring keyframes the ``locks`` keep (see ``Animation.with_locks``)."""
    if locks == NO_LOCKS or not animation.keyframes:
        return animation
    return animation.with_locks(kind, track, frame, locks, rest_key(doc, kind, track, frame))


def set_bone_key(
    doc: Document,
    animation_id: str,
    bone_id: str,
    frame: int,
    local: BoneTransform,
    merge_key: str | None = None,
    locks: KeyframeLocks = NO_LOCKS,
) -> SetProperties:
    """Key ``bone_id`` at ``frame`` with the local transform ``local`` (stored
    as an offset from its bind pose; the interpolation of a key there is kept)."""
    animation = find_animation(doc, animation_id)
    if animation is None:
        raise AnimationError(tr("No animation {0!r}").format(animation_id))
    found = find_bone(doc, bone_id)
    if found is None:
        raise SkeletonError(tr("No bone {0!r}").format(bone_id))
    offset = offset_from(found[1].bind, local)
    old = next((k for k in animation.bone_tracks.get(bone_id, ()) if k.frame == frame), None)
    if old is not None:
        key = replace(old, offset=offset)
    else:
        key = BoneKey(frame, offset, DEFAULT_INTERPOLATION)

    def edit(a: Animation) -> Animation:
        return locked(doc, a, "bone", bone_id, frame, locks).with_bone_key(bone_id, key)

    return update_animation(doc, animation_id, edit, "Key bone", merge_key)


def set_visibility_key(
    doc: Document,
    animation_id: str,
    node_ids: Iterable[str],
    frame: int,
    visible: bool,
    locks: KeyframeLocks = NO_LOCKS,
) -> SetProperties:
    """Show or hide nodes from ``frame`` on in the animation."""
    ids = list(node_ids)
    if not ids:
        raise AnimationError(tr("Select the objects to show or hide"))

    def edit(a: Animation) -> Animation:
        for node_id in ids:
            a = locked(doc, a, "visibility", node_id, frame, locks)
            a = a.with_visibility_key(node_id, VisibilityKey(frame, visible))
        return a

    label = "Key show" if visible else "Key hide"
    return update_animation(doc, animation_id, edit, label)


def pose_bone(
    doc: Document,
    rig: RigState,
    bone_id: str,
    local: BoneTransform,
    merge_key: str | None = None,
) -> Command | None:
    """Pose ``bone_id`` as shown in pose mode. Returns the command to execute,
    or None when the change only stays pending (auto-key off)."""
    found = find_bone(doc, bone_id)
    if found is None:
        raise SkeletonError(tr("No bone {0!r}").format(bone_id))
    animation = rig.animation(doc)
    if animation is None:
        return set_pose_bone(doc, bone_id, local, merge_key)
    if rig.auto_key:
        return set_bone_key(
            doc, animation.id, bone_id, rig.frame, local, merge_key, rig.keyframe_locks
        )
    rig.set_pending(bone_id, offset_from(found[1].bind, local))
    return None


def key_bones(doc: Document, rig: RigState, bone_ids: Iterable[str]) -> SetProperties:
    """Key the given bones (and the pending ones) at the current frame with
    the pose they show (Inkscape-free "K", as in Spine)."""
    animation = rig.animation(doc)
    if animation is None:
        raise AnimationError(tr("Choose or create an animation first"))
    wanted = list(dict.fromkeys([*bone_ids, *rig.pending]))
    if not wanted:
        raise AnimationError(tr("Select a bone to key"))
    edited = animation
    for bone_id in wanted:
        found = find_bone(doc, bone_id)
        if found is None:
            continue
        offset = rig.displayed_pose(doc, found[0]).offset(bone_id)
        old = next((k for k in edited.bone_tracks.get(bone_id, ()) if k.frame == rig.frame), None)
        if old is not None:
            key = replace(old, offset=offset)
        else:
            key = BoneKey(rig.frame, offset, DEFAULT_INTERPOLATION)
        edited = locked(doc, edited, "bone", bone_id, rig.frame, rig.keyframe_locks)
        edited = edited.with_bone_key(bone_id, key)
    animations = [edited if a.id == animation.id else a for a in doc.animations]
    return set_animations(doc, animations, "Key bones")


# --- key edits from the timeline (``kind`` is a key of ``TRACK_FIELDS``) -------------


def move_key(
    doc: Document,
    animation_id: str,
    kind: str,
    track: str,
    from_frame: int,
    to_frame: int,
    merge_key: str | None = None,
) -> SetProperties:
    """Move one key in time (a key already at ``to_frame`` is replaced)."""
    return update_animation(
        doc,
        animation_id,
        lambda a: a.with_key_moved(kind, track, from_frame, to_frame),
        "Move key",
        merge_key,
    )


def replace_animation(
    doc: Document, animation: Animation, label: str, merge_key: str | None = None
) -> SetProperties:
    """Put ``animation`` in place of the one with its id (drags rebuild the
    result from the press-time animation, so they never eat other keys)."""
    animations = [animation if a.id == animation.id else a for a in doc.animations]
    return set_animations(doc, animations, label, merge_key)


def delete_key(
    doc: Document, animation_id: str, kind: str, track: str, frame: int
) -> SetProperties:
    return update_animation(
        doc, animation_id, lambda a: a.without_key(kind, track, frame), "Delete key"
    )


def _interpolated_key(
    a: Animation, kind: str, track: str, frame: int
) -> BoneKey | PropertyKey | MeshKey | None:
    key = next((k for k in a.tracks(kind).get(track, ()) if k.frame == frame), None)
    return key if isinstance(key, BoneKey | PropertyKey | MeshKey) else None


def set_key_interpolation(
    doc: Document,
    animation_id: str,
    track: str,
    frame: int,
    interpolation: Interpolation,
    kind: str = "bone",
) -> SetProperties:
    """Change the interpolation of a bone or property key."""

    def edit(a: Animation) -> Animation:
        key = _interpolated_key(a, kind, track, frame)
        if key is None:
            return a
        return a.with_key(kind, track, replace(key, interpolation=interpolation))

    return update_animation(doc, animation_id, edit, "Key interpolation")


def set_key_tcb(
    doc: Document,
    animation_id: str,
    track: str,
    frame: int,
    tension: float,
    continuity: float,
    bias: float,
    kind: str = "bone",
) -> SetProperties:
    """Set the TCB parameters of a bone or property key (clamped to [-1, 1])
    and make it TCB."""

    def clamp(v: float) -> float:
        return max(-1.0, min(1.0, v))

    def edit(a: Animation) -> Animation:
        key = _interpolated_key(a, kind, track, frame)
        if key is None:
            return a
        tcb = replace(
            key,
            interpolation=Interpolation.TCB,
            tension=clamp(tension),
            continuity=clamp(continuity),
            bias=clamp(bias),
        )
        return a.with_key(kind, track, tcb)

    return update_animation(doc, animation_id, edit, "Key TCB")


def key_properties(
    doc: Document,
    animation_id: str,
    values: dict[str, dict[str, float | Color]],
    frame: int,
    merge_key: str | None = None,
    locks: KeyframeLocks = NO_LOCKS,
) -> SetProperties:
    """Key animated properties at ``frame``: ``values`` maps a property kind
    (``PROPERTY_KINDS``) to node id -> value (opacity or flat colour). A key
    already there keeps its interpolation."""

    def edit(a: Animation) -> Animation:
        for kind, by_node in values.items():
            for node_id, value in by_node.items():
                old = _interpolated_key(a, kind, node_id, frame)
                if isinstance(old, PropertyKey):
                    key = replace(old, value=value)
                else:
                    key = PropertyKey(frame, value, DEFAULT_INTERPOLATION)
                a = locked(doc, a, kind, node_id, frame, locks).with_key(kind, node_id, key)
        return a

    return update_animation(doc, animation_id, edit, "Key properties", merge_key)


# --- keyframes ----------------------------------------------------------------------


def _keyframe_at(doc: Document, animation_id: str, frame: int) -> Keyframe:
    animation = find_animation(doc, animation_id)
    keyframe = animation.keyframe_at(frame) if animation is not None else None
    if keyframe is None:
        raise AnimationError(tr("No keyframe at frame {0}").format(frame))
    return keyframe


def add_keyframe(doc: Document, animation_id: str, frame: int, name: str = "") -> SetProperties:
    """Mark ``frame`` as a keyframe (no keys are added)."""
    animation = find_animation(doc, animation_id)
    if animation is not None and animation.keyframe_at(frame) is not None:
        raise AnimationError(tr("Frame {0} is already a keyframe").format(frame))
    return update_animation(
        doc, animation_id, lambda a: a.with_keyframe(Keyframe(frame, name)), "Add keyframe"
    )


def set_keyframe(
    doc: Document,
    animation_id: str,
    frame: int,
    name: str | None = None,
    active: bool | None = None,
) -> SetProperties:
    """Rename a keyframe and / or turn it on or off."""
    keyframe = _keyframe_at(doc, animation_id, frame)
    if name is not None:
        keyframe = replace(keyframe, name=name)
    if active is not None:
        keyframe = replace(keyframe, active=active)
    label = "Rename keyframe" if name is not None else "Toggle keyframe"
    return update_animation(doc, animation_id, lambda a: a.with_keyframe(keyframe), label)


def remove_keyframe(
    doc: Document, animation_id: str, frame: int, with_keys: bool = False
) -> SetProperties:
    """Delete the keyframe at ``frame`` (and every key there with ``with_keys``)."""
    _keyframe_at(doc, animation_id, frame)

    def edit(a: Animation) -> Animation:
        a = a.without_keyframe(frame)
        return a.without_frame_keys(frame) if with_keys else a

    return update_animation(doc, animation_id, edit, "Delete keyframe")


def move_keyframe(
    doc: Document,
    animation_id: str,
    from_frame: int,
    to_frame: int,
    merge_key: str | None = None,
) -> SetProperties:
    """Move a keyframe, retiming the keys around it (``Animation.with_keyframe_moved``)."""
    _keyframe_at(doc, animation_id, from_frame)
    return update_animation(
        doc,
        animation_id,
        lambda a: a.with_keyframe_moved(from_frame, to_frame),
        "Move keyframe",
        merge_key,
    )


def duplicate_keyframe(
    doc: Document, animation_id: str, from_frame: int, to_frame: int
) -> SetProperties:
    """Copy what the keyframe at ``from_frame`` shows to ``to_frame``."""
    _keyframe_at(doc, animation_id, from_frame)
    if to_frame < 0:
        raise AnimationError(tr("The frame must be 0 or later"))
    animation = find_animation(doc, animation_id)
    if animation is not None and animation.keyframe_at(to_frame) is not None:
        raise AnimationError(tr("Frame {0} is already a keyframe").format(to_frame))
    return update_animation(
        doc,
        animation_id,
        lambda a: a.with_keyframe_duplicated(
            from_frame, to_frame, lambda kind, track, frame: rest_key(doc, kind, track, frame)
        ),
        "Duplicate keyframe",
    )
