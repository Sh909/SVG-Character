"""Commands that key a motion (``core/motion.py``) on a mesh or a bone, as one undo step."""

from __future__ import annotations

from dataclasses import replace

from chareditor.core.animation import DEFAULT_INTERPOLATION as INTERPOLATION
from chareditor.core.animation import Animation, BoneKey, KeyframeLocks, MeshKey
from chareditor.core.commands.animation_cmds import (
    NO_LOCKS,
    AnimationError,
    locked,
    update_animation,
)
from chareditor.core.commands.base import Command
from chareditor.core.commands.mesh_cmds import MeshError, to_grid
from chareditor.core.document import Document, Group
from chareditor.core.elements import Element
from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import tr
from chareditor.core.motion import Motion, MotionError, bone_move, mesh_moves
from chareditor.core.rig import find_animation, find_bone
from chareditor.core.skeleton import BoneTransform


def _frames(
    animation: Animation, first: int, last: int | None, every: int, kept: tuple[int, ...]
) -> tuple[int, int, list[int]]:
    """The range of frames and those to key in it: one each ``every``, and ``kept``."""
    if every < 1:
        raise MotionError("Key at least every frame: `every` must be 1 or more")
    end = animation.length - 1 if last is None else min(last, animation.length - 1)
    start = max(0, first)
    if start > end:
        raise MotionError(tr("No frames from {0} to {1}").format(first, last))
    wanted = set(range(start, end + 1, every)) | {f for f in kept if start <= f <= end}
    return start, end, sorted(wanted)


def _closes(animation: Animation, start: int, end: int) -> bool:
    """A loop over the whole animation closes, so keys spaced apart reach the first one again."""
    return animation.loop and start == 0 and end == animation.length - 1


def _animation(doc: Document, animation_id: str) -> Animation:
    animation = find_animation(doc, animation_id)
    if animation is None:
        raise AnimationError(tr("No animation {0!r}").format(animation_id))
    return animation


def generate_mesh_motion(
    doc: Document,
    animation_id: str,
    node_id: str,
    motion: Motion,
    every: int = 2,
    add: bool = False,
    first: int = 0,
    last: int | None = None,
    locks: KeyframeLocks = NO_LOCKS,
) -> Command:
    """Key ``motion`` on a mesh in a range of frames. ``add`` puts it on top of the keys there,
    so motions layer; otherwise it replaces them, starting from the mesh's own shape."""
    node = doc.find(node_id)
    if not isinstance(node, Element | Group) or node.mesh is None:
        raise MeshError(tr("The object has no mesh"))
    mesh = node.mesh
    world = node.world_transform()
    if abs((world @ mesh.transform).determinant()) < 1e-12:
        raise MeshError(tr("The object has no size: there is nothing to deform"))
    animation = _animation(doc, animation_id)
    track = animation.mesh_tracks.get(node_id, ())
    kept = tuple(k.frame for k in track) if add else ()
    start, end, frames = _frames(animation, first, last, every, kept)
    span = end - start + 1
    resting = replace(mesh, offsets=(Point(0.0, 0.0),) * len(mesh.offsets))
    points = [world.map(p) for p in resting.points()]
    page_to_mesh = to_grid(world, mesh)

    def edit(a: Animation) -> Animation:
        shapes = {f: a.mesh_at(f).get(node_id, mesh.offsets) for f in frames} if add else {}
        result = a
        if not add:
            for key in a.mesh_tracks.get(node_id, ()):
                if start <= key.frame <= end:
                    result = result.without_key("mesh", node_id, key.frame)
        for frame in frames:
            base = shapes.get(frame, mesh.offsets)
            moves = mesh_moves(motion, points, (frame - start) / span)
            offsets = tuple(
                o + page_to_mesh.map_vector(m) for o, m in zip(base, moves, strict=True)
            )
            old = next((k for k in a.mesh_tracks.get(node_id, ()) if k.frame == frame), None)
            key = replace(old, offsets=offsets) if old else MeshKey(frame, offsets, INTERPOLATION)
            result = locked(doc, result, "mesh", node_id, frame, locks).with_key(
                "mesh", node_id, key
            )
        return replace(result, close_loop=result.close_loop or _closes(a, start, end))

    return update_animation(doc, animation_id, edit, "Generate motion")


def generate_bone_motion(
    doc: Document,
    animation_id: str,
    bone_id: str,
    motion: Motion,
    every: int = 2,
    add: bool = False,
    first: int = 0,
    last: int | None = None,
    locks: KeyframeLocks = NO_LOCKS,
) -> Command:
    """Key ``motion`` on a bone in a range of frames; ``add`` as in ``generate_mesh_motion``."""
    found = find_bone(doc, bone_id)
    if found is None:
        raise AnimationError(tr("No bone {0!r}").format(bone_id))
    skeleton, bone = found
    animation = _animation(doc, animation_id)
    track = animation.bone_tracks.get(bone_id, ())
    kept = tuple(k.frame for k in track) if add else ()
    start, end, frames = _frames(animation, first, last, every, kept)
    span = end - start + 1
    bone_move(motion, 0.0)  # says at once if a bone cannot do this
    # An offset's x and y are in the parent's space, and the move is on the page.
    parent = skeleton.world_transforms(False)[bone.parent] if bone.parent else None
    to_parent = parent.inverted() if parent is not None else None

    def edit(a: Animation) -> Animation:
        rest = BoneTransform()
        shapes = {f: a.bone_offset_at(bone_id, f) or rest for f in frames} if add else {}
        result = a
        if not add:
            for key in a.bone_tracks.get(bone_id, ()):
                if start <= key.frame <= end:
                    result = result.without_key("bone", bone_id, key.frame)
        for frame in frames:
            base = shapes.get(frame, rest)
            move, extra = bone_move(motion, (frame - start) / span)
            d = to_parent.map_vector(move) if to_parent is not None else move
            offset = BoneTransform(
                base.x + d.x,
                base.y + d.y,
                base.rotation + extra.rotation,
                base.scale_x * extra.scale_x,
                base.scale_y * extra.scale_y,
            )
            old = next((k for k in a.bone_tracks.get(bone_id, ()) if k.frame == frame), None)
            key = replace(old, offset=offset) if old else BoneKey(frame, offset, INTERPOLATION)
            result = locked(doc, result, "bone", bone_id, frame, locks).with_key(
                "bone", bone_id, key
            )
        return replace(result, close_loop=result.close_loop or _closes(a, start, end))

    return update_animation(doc, animation_id, edit, "Generate motion")
