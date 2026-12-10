"""Tools that build skeletons, bind art to bones and pose them."""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Any

from chareditor.api.base import (
    ApiBase,
    ApiError,
    BoneOffset,
    parse_color,
    parse_point,
    rounded_point,
    tool,
)
from chareditor.core.commands.skeleton_cmds import (
    add_bone,
    add_skeleton,
    bind_nodes,
    bind_nodes_smooth,
    remove_bones,
    remove_skeleton,
    reparent_bone,
    reset_pose,
    set_pose_bone,
    set_skeletons,
    unbind_nodes,
)
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton, apply_offset
from chareditor.core.skeleton.bone_ops import local_bind
from chareditor.core.style import Color

NO_PARENT = "none"
_OFFSET_FIELDS = frozenset(BoneOffset.__annotations__)


def bone_offset(spec: BoneOffset | dict[str, Any]) -> BoneTransform:
    """An offset from the rest pose from its JSON form."""
    unknown = set(spec) - _OFFSET_FIELDS
    if unknown:
        fields = ", ".join(sorted(_OFFSET_FIELDS))
        raise ApiError(f"Unknown pose field {sorted(unknown)[0]!r}: use {fields}")
    return BoneTransform(**{k: float(v) for k, v in spec.items()})  # type: ignore[arg-type]


def _aim(start: Point, end: Point) -> tuple[float, float]:
    """Direction (degrees) and length of a bone from ``start`` to ``end``."""
    length = start.distance_to(end)
    if length < 1e-6:
        raise ApiError("A bone cannot start and end at the same point")
    return math.degrees(math.atan2(end.y - start.y, end.x - start.x)), length


def _placed(skeleton: Skeleton, bone: Bone) -> dict[str, Any]:
    world = skeleton.world_transforms(False)[bone.id]
    return {
        "id": bone.id,
        "name": bone.name,
        "skeleton": skeleton.id,
        "parent": bone.parent,
        "start": rounded_point(world.map((0.0, 0.0))),
        "end": rounded_point(bone.tip(world)),
    }


class RigTools(ApiBase):
    @tool
    def create_skeleton(self, name: str = "Skeleton") -> dict[str, Any]:
        """Add an empty skeleton. A project may hold several independent ones."""
        skeleton = Skeleton(name=name)
        self.execute(add_skeleton(self.doc, skeleton))
        return {"id": skeleton.id, "name": skeleton.name}

    @tool
    def delete_skeleton(self, ref: str) -> dict[str, Any]:
        """Delete a skeleton with its bindings and its bones' animation keys. The art stays."""
        skeleton = self.skeleton(ref)
        self.execute(remove_skeleton(self.doc, skeleton.id))
        return {"deleted": skeleton.id}

    @tool
    def add_bone(
        self,
        name: str,
        end: list[float],
        start: list[float] | None = None,
        parent: str | None = None,
        skeleton: str | None = None,
        color: str | None = None,
    ) -> dict[str, Any]:
        """Add a bone from `start` to `end` (page coordinates, rest pose). Leaving out `start`
        attaches it to the tip of `parent`. `skeleton` defaults to the parent's, or to the only
        skeleton. Bone names must differ within a skeleton."""
        if parent is not None:
            owner, parent_bone = self.bone(parent)
            if skeleton is not None and self.skeleton(skeleton).id != owner.id:
                raise ApiError(f"Bone {parent!r} is not in skeleton {skeleton!r}")
        else:
            owner, parent_bone = self.skeleton(skeleton), None
        if any(b.name == name for b in owner.bones):
            raise ApiError(f"{owner.name!r} already has a bone named {name!r}")
        worlds = owner.world_transforms(False)
        parent_world = worlds[parent_bone.id] if parent_bone is not None else None
        if start is not None:
            origin = parse_point(start, "start")
        elif parent_bone is not None and parent_world is not None:
            origin = parent_bone.tip(parent_world)
        else:
            raise ApiError("A bone without a parent needs a start point")
        angle, length = _aim(origin, parse_point(end, "end"))
        bone = Bone(
            name=name,
            parent=parent_bone.id if parent_bone is not None else None,
            length=length,
            bind=local_bind(parent_world, origin, angle),
        )
        if color is not None:
            bone = replace(bone, color=parse_color(color))
        self.execute(add_bone(self.doc, owner.id, bone))
        return _placed(self.skeleton(owner.id), bone)

    @tool
    def edit_bone(
        self,
        ref: str,
        name: str | None = None,
        start: list[float] | None = None,
        end: list[float] | None = None,
        parent: str | None = None,
        color: str | None = None,
    ) -> dict[str, Any]:
        """Change a bone at rest. `start` moves it with its children, keeping its direction
        unless `end` is also given. `end` aims it and sets its length; children on its tip stay
        on the tip. `parent` is another bone of the skeleton, or `"none"` for a root; the bone
        stays where it is. Bound art does not move."""
        _, bone = self.bone(ref)
        with self.session.history.transaction("Edit bone"):
            if parent is not None:
                parent_id = None if parent == NO_PARENT else self.bone(parent)[1].id
                self.execute(reparent_bone(self.doc, bone.id, parent_id))
            skeleton, bone = self.bone(bone.id)
            edited = self._replaced(skeleton, bone, name, start, end, color)
            skeletons = [edited if s.id == skeleton.id else s for s in self.doc.skeletons]
            self.execute(set_skeletons(self.doc, skeletons, "Edit bone"))
        skeleton, bone = self.bone(bone.id)
        return _placed(skeleton, bone)

    def _replaced(
        self,
        skeleton: Skeleton,
        bone: Bone,
        name: str | None,
        start: list[float] | None,
        end: list[float] | None,
        color: str | None,
    ) -> Skeleton:
        """``skeleton`` with ``bone`` changed as ``edit_bone`` says."""
        changes: dict[str, Any] = {}
        if name is not None and name != bone.name:
            if any(b.name == name for b in skeleton.bones):
                raise ApiError(f"{skeleton.name!r} already has a bone named {name!r}")
            changes["name"] = name
        if color is not None:
            new_color: Color = parse_color(color)
            changes["color"] = new_color
        edited = skeleton
        if start is not None or end is not None:
            worlds = skeleton.world_transforms(False)
            world = worlds[bone.id]
            origin = parse_point(start, "start") if start is not None else world.map((0.0, 0.0))
            axis = world.map_vector((1.0, 0.0))
            angle, length = math.degrees(math.atan2(axis.y, axis.x)), bone.length
            if end is not None:
                angle, length = _aim(origin, parse_point(end, "end"))
            parent_world: Transform | None = worlds[bone.parent] if bone.parent else None
            changes["bind"] = local_bind(parent_world, origin, angle)
            changes["length"] = length
            for child in skeleton.children(bone.id):
                if abs(child.bind.x - bone.length) < 1e-6 and abs(child.bind.y) < 1e-6:
                    moved = replace(child, bind=replace(child.bind, x=length))
                    edited = edited.with_bone(moved)
        return edited.with_bone(replace(bone, **changes))

    @tool
    def remove_bones(self, refs: list[str]) -> dict[str, Any]:
        """Delete bones with their child bones, bindings and animation keys. The art stays."""
        ids = [self.bone(r)[1].id for r in refs]
        self.execute(remove_bones(self.doc, ids))
        return {"deleted": ids}

    @tool
    def bind(self, refs: list[str], bone: str) -> dict[str, Any]:
        """Bind objects or groups rigidly to a bone: they follow it when posed and animated. An
        object has one bone; bind the group or its parts, not both."""
        ids = self.node_ids(refs)
        self.execute(bind_nodes(self.doc, ids, self.bone(bone)[1].id))
        return {"bound": ids}

    @tool
    def bind_smooth(
        self, refs: list[str], skeleton: str | None = None, bones: list[str] | None = None
    ) -> dict[str, Any]:
        """Let several bones bend one continuous shape, such as a whole arm, tail or cape, instead
        of following one bone rigidly as with `bind`. Each point follows the bones nearest to it
        at rest, weighted by distance, so it bends smoothly at the joints; weights are automatic
        and long edges are subdivided when drawn, so shapes need no extra nodes. By default all
        bones of `skeleton` count (it may be left out if there is only one); limit them with
        `bones` so that a limb is not pulled by a neighbouring one. Very sharp bends, past about
        120 degrees, pinch the shape. Strokes keep their width; gradients, clips and masks do not
        bend. Use `unbind` to remove it."""
        owner = self.skeleton(skeleton)
        chosen = tuple(self.bone(b)[1].id for b in bones or ())
        ids = self.node_ids(refs)
        self.execute(bind_nodes_smooth(self.doc, ids, owner.id, chosen))
        return {"bound": ids, "skeleton": owner.id, "bones": list(chosen) or "all"}

    @tool
    def unbind(self, refs: list[str]) -> dict[str, Any]:
        """Remove objects from their bones."""
        ids = self.node_ids(refs)
        self.execute(unbind_nodes(self.doc, ids))
        return {"unbound": ids}

    @tool
    def set_pose(self, bones: dict[str, BoneOffset]) -> dict[str, Any]:
        """Pose bones outside any animation, each as an offset from its rest pose, for example
        `{"arm_l": {"rotation": -30}, "hips": {"y": 4}}`. Children follow. The art itself is not
        changed: `render_preview` shows the pose, exports use the rest pose or an animation."""
        if not bones:
            raise ApiError("Give at least one bone")
        ids = []
        with self.session.history.transaction("Pose bones"):
            for ref, spec in bones.items():
                _, bone = self.bone(ref)
                local = apply_offset(bone.bind, bone_offset(spec))
                self.execute(set_pose_bone(self.doc, bone.id, local))
                ids.append(bone.id)
        return {"posed": ids}

    @tool
    def reset_pose(self) -> dict[str, Any]:
        """Put every skeleton back in its rest pose."""
        self.execute(reset_pose(self.doc))
        return {"posed": []}
