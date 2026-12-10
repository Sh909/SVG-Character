"""Skeletons: bone hierarchy, forward kinematics, current pose and bindings.

A document holds any number of independent skeletons. They are immutable
values: edits return a new ``Skeleton`` and commands replace the document's
list (``skeleton_cmds.py``), which keeps undo simple and drags mergeable.
Bone transforms are in document coordinates for root bones.

Forward kinematics walks the hierarchy in ``core`` (no Qt items involved), so
the CLI, export and the future MCP server compute the same poses.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from typing import Any

from chareditor.core.geometry.transform import Transform
from chareditor.core.i18n import tr
from chareditor.core.ids import new_id
from chareditor.core.skeleton.binding import RIGID, SMOOTH, Binding
from chareditor.core.skeleton.bone import Bone, BoneTransform
from chareditor.core.skeleton.pose import Pose


class SkeletonError(ValueError):
    """Invalid skeleton edit (message for the user)."""


def _without_bones(binding: Binding, drop: set[str], left: tuple[Bone, ...]) -> Binding | None:
    """``binding`` after the bones ``drop`` were removed (``left`` stay), if it survives."""
    if binding.kind != SMOOTH:
        return binding if binding.bone_id not in drop else None
    bones = tuple(b for b in binding.bones if b not in drop)
    if not left or (binding.bones and not bones):
        return None
    if binding.bone_id not in drop:
        return replace(binding, bones=bones)
    return replace(binding, bones=bones, bone_id=bones[0] if bones else left[0].id)


@dataclass(frozen=True)
class Skeleton:
    id: str = field(default_factory=lambda: new_id("skeleton"))
    name: str = "Skeleton"
    bones: tuple[Bone, ...] = ()
    pose: Pose = field(default_factory=Pose)
    bindings: tuple[Binding, ...] = ()
    visible: bool = True

    # --- queries ----------------------------------------------------------------

    def bone(self, bone_id: str) -> Bone | None:
        return next((b for b in self.bones if b.id == bone_id), None)

    def get_bone(self, bone_id: str) -> Bone:
        bone = self.bone(bone_id)
        if bone is None:
            raise KeyError(tr("No bone {0!r} in {1}").format(bone_id, self.name))
        return bone

    def _parent_of(self, bone: Bone) -> str | None:
        """Parent id, or None for roots (a missing parent makes a root)."""
        return bone.parent if bone.parent is not None and self.bone(bone.parent) else None

    def children(self, bone_id: str | None) -> list[Bone]:
        """Child bones of ``bone_id``; the roots for None."""
        return [b for b in self.bones if self._parent_of(b) == bone_id]

    def descendants(self, bone_id: str) -> set[str]:
        found: set[str] = set()
        stack = [bone_id]
        while stack:
            for child in self.children(stack.pop()):
                if child.id not in found:
                    found.add(child.id)
                    stack.append(child.id)
        return found

    def local(self, bone: Bone, posed: bool) -> BoneTransform:
        return self.pose.get(bone) if posed else bone.bind

    def world_transforms(self, posed: bool = True) -> dict[str, Transform]:
        """Forward kinematics: world transform of every bone (bind pose when
        ``posed`` is False)."""
        result: dict[str, Transform] = {}

        def visit(bone: Bone, parent: Transform) -> None:
            world = parent @ self.local(bone, posed).matrix()
            result[bone.id] = world
            for child in self.children(bone.id):
                if child.id not in result:  # guards against corrupt cycles
                    visit(child, world)

        for root in self.children(None):
            visit(root, Transform())
        return result

    def bone_deltas(self) -> dict[str, Transform]:
        """For each bone, posed world @ inverse(bind world)."""
        posed = self.world_transforms(True)
        rest = self.world_transforms(False)
        return {i: posed[i] @ rest[i].inverted() for i in posed}

    def node_deltas(self) -> dict[str, Transform]:
        """Transform (document space) that poses each rigidly bound node."""
        if self.pose.is_rest():
            return {}
        deltas = self.bone_deltas()
        return {
            b.node_id: deltas[b.bone_id]
            for b in self.bindings
            if b.kind == RIGID and b.bone_id in deltas
        }

    def binding_for(self, node_id: str) -> Binding | None:
        return next((b for b in self.bindings if b.node_id == node_id), None)

    def bound_nodes(self, bone_id: str) -> list[str]:
        return [b.node_id for b in self.bindings if b.bone_id == bone_id]

    # --- edits (return new skeletons) -------------------------------------------

    def with_bone(self, bone: Bone) -> Skeleton:
        """Add ``bone`` or replace the bone with its id."""
        if bone.parent is not None:
            if bone.parent == bone.id or bone.parent in self.descendants(bone.id):
                raise SkeletonError(tr("A bone cannot be a child of itself or of its children"))
            if self.bone(bone.parent) is None:
                raise SkeletonError(tr("No parent bone {0!r}").format(bone.parent))
        if self.bone(bone.id) is None:
            return replace(self, bones=(*self.bones, bone))
        return replace(self, bones=tuple(bone if b.id == bone.id else b for b in self.bones))

    def without_bones(self, bone_ids: Iterable[str]) -> Skeleton:
        """Remove bones with their children, bindings and pose entries."""
        drop: set[str] = set()
        for bone_id in bone_ids:
            if self.bone(bone_id) is not None:
                drop |= {bone_id} | self.descendants(bone_id)
        bones = tuple(b for b in self.bones if b.id not in drop)
        return replace(
            self,
            bones=bones,
            bindings=tuple(
                kept for b in self.bindings if (kept := _without_bones(b, drop, bones)) is not None
            ),
            pose=self.pose.without(drop),
        )

    def reparented(self, bone_id: str, parent_id: str | None) -> Skeleton:
        """Change a bone's parent keeping it where it is (at rest and posed)."""
        bone = self.get_bone(bone_id)
        rest, posed = self.world_transforms(False), self.world_transforms(True)

        def local(world: dict[str, Transform]) -> BoneTransform:
            parent = world[parent_id] if parent_id is not None else Transform()
            return BoneTransform.from_matrix(parent.inverted() @ world[bone_id])

        moved_bone = replace(bone, parent=parent_id, bind=local(rest))
        moved = self.with_bone(moved_bone)
        if bone_id in self.pose.offsets:
            moved = replace(moved, pose=moved.pose.with_local(moved_bone, local(posed)))
        return moved

    def with_pose(self, pose: Pose) -> Skeleton:
        return replace(self, pose=pose)

    def at_rest(self) -> Skeleton:
        return replace(self, pose=Pose())

    def with_binding(
        self, node_id: str, bone_id: str, kind: str = RIGID, bones: tuple[str, ...] = ()
    ) -> Skeleton:
        """Bind ``node_id`` to ``bone_id`` (replacing its previous binding here)."""
        self.get_bone(bone_id)
        others = tuple(b for b in self.bindings if b.node_id != node_id)
        return replace(self, bindings=(*others, Binding(node_id, bone_id, kind, bones)))

    def without_bindings(self, node_ids: Iterable[str]) -> Skeleton:
        drop = set(node_ids)
        return replace(self, bindings=tuple(b for b in self.bindings if b.node_id not in drop))

    # --- serialization ----------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "visible": self.visible,
            "bones": [b.to_dict() for b in self.bones],
            "pose": self.pose.to_dict(),
            "bindings": [b.to_dict() for b in self.bindings],
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Skeleton:
        return Skeleton(
            id=str(data.get("id") or new_id("skeleton")),
            name=str(data.get("name", "Skeleton")),
            visible=bool(data.get("visible", True)),
            bones=tuple(Bone.from_dict(b) for b in data.get("bones", [])),
            pose=Pose.from_dict(data.get("pose", {})),
            bindings=tuple(Binding.from_dict(b) for b in data.get("bindings", [])),
        )
