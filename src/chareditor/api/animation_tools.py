"""Tools that create animations and key them."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from chareditor.api.base import ApiBase, ApiError, BoneOffset, MeshPoint, parse_color, tool
from chareditor.api.rig_tools import bone_offset
from chareditor.api.summary import key_data
from chareditor.core.animation import (
    INTERPOLATED_KINDS,
    TRACK_FIELDS,
    Animation,
    Interpolation,
    SwitchKey,
)
from chareditor.core.commands.animation_cmds import (
    add_animation,
    add_keyframe,
    delete_key,
    duplicate_keyframe,
    key_properties,
    move_key,
    move_keyframe,
    remove_animation,
    remove_keyframe,
    replace_animation,
    set_bone_key,
    set_key_interpolation,
    set_key_tcb,
    set_keyframe,
    set_visibility_key,
    update_animation,
)
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.commands.mesh_cmds import contour_mesh, key_mesh
from chareditor.core.commands.motion_cmds import generate_bone_motion, generate_mesh_motion
from chareditor.core.commands.switch_cmds import import_lipsync, set_switch
from chareditor.core.document import Group, Node
from chareditor.core.elements import Element
from chareditor.core.geometry.transform import Point
from chareditor.core.lipsync import default_mapping, read_lipsync
from chareditor.core.motion import Motion
from chareditor.core.rig import RigState
from chareditor.core.skeleton import apply_offset
from chareditor.core.style import Color


def _interpolation(mode: str) -> Interpolation:
    try:
        return Interpolation(mode)
    except ValueError as exc:
        options = ", ".join(i.value for i in Interpolation)
        raise ApiError(f"interpolation must be one of {options}") from exc


class AnimationTools(ApiBase):
    def _keyable(self, animation: str, frame: int) -> Animation:
        found = self.animation(animation)
        if not 0 <= frame < found.length:
            raise ApiError(f"Frame {frame} is outside {found.name!r} (0 to {found.length - 1})")
        return found

    def _track(self, kind: str, ref: str) -> str:
        """The track id of ``ref`` in tracks of ``kind``."""
        if kind not in TRACK_FIELDS:
            raise ApiError(f"kind must be one of {', '.join(TRACK_FIELDS)}")
        return self.bone(ref)[1].id if kind == "bone" else self.node(ref).id

    def _switch_of(self, child: Node) -> Group:
        parent = child.parent
        if not isinstance(parent, Group) or not parent.switch:
            raise ApiError(f"{child.name or child.id!r} is not a child of a switch group")
        return parent

    @tool
    def create_animation(
        self,
        name: str,
        fps: float = 12.0,
        length: int = 24,
        loop: bool = True,
        close_loop: bool = False,
    ) -> dict[str, Any]:
        """Add an empty animation: `length` frames numbered 0 to `length` - 1, at `fps` frames a
        second. Animations belong to the project, not to a skeleton. There is no interpolation
        from the end back to the start: after a bone's last key the pose holds, and a loop then
        jumps to frame 0. So for a smooth loop use `close_loop`, which makes every track go on
        from its last key to its first, with no key needed to come back, or `generate_motion`, which
        loops by itself. `render_animation` shows the result."""
        if any(a.name == name for a in self.doc.animations):
            raise ApiError(f"There already is an animation named {name!r}")
        if fps <= 0 or length < 1:
            raise ApiError("fps must be positive and length at least 1")
        animation = Animation(name=name, fps=fps, length=length, loop=loop, close_loop=close_loop)
        self.execute(add_animation(self.doc, animation))
        return {"id": animation.id, "name": animation.name}

    @tool
    def edit_animation(
        self,
        ref: str,
        name: str | None = None,
        fps: float | None = None,
        length: int | None = None,
        loop: bool | None = None,
        close_loop: bool | None = None,
    ) -> dict[str, Any]:
        """Rename an animation or change its speed, length or looping (`close_loop` as in
        `create_animation`). Existing keys stay on their frames, also when past a shorter
        length."""
        animation = self.animation(ref)
        changes: dict[str, Any] = {}
        if name is not None:
            changes["name"] = name
        if fps is not None:
            if fps <= 0:
                raise ApiError("fps must be positive")
            changes["fps"] = fps
        if length is not None:
            if length < 1:
                raise ApiError("length must be at least 1")
            changes["length"] = length
        if loop is not None:
            changes["loop"] = loop
        if close_loop is not None:
            changes["close_loop"] = close_loop
        if not changes:
            raise ApiError("Give at least one property")
        self.execute(replace_animation(self.doc, replace(animation, **changes), "Edit animation"))
        return {"changed": animation.id}

    @tool
    def delete_animation(self, ref: str) -> dict[str, Any]:
        """Delete an animation with its keys."""
        animation = self.animation(ref)
        self.execute(remove_animation(self.doc, animation.id))
        return {"deleted": animation.id}

    @tool
    def get_animation(
        self, ref: str, track: str | None = None, frame: int | None = None
    ) -> dict[str, Any]:
        """The keys of an animation by track kind and bone or object id. Bone keys are offsets
        from the rest pose, as `key_bones` takes them. A generated motion has many big keys, so
        `track` (a bone or object) and `frame` narrow it down."""
        animation = self.animation(ref)
        wanted: set[str] | None = None
        if track is not None:
            matches = {
                b.id for s in self.doc.skeletons for b in s.bones if track in (b.id, b.name)
            } | {n.id for n in self.doc.walk() if n is not self.doc and track in (n.id, n.name)}
            if not matches:
                raise ApiError(f"No bone or object {track!r}")
            wanted = matches
        tracks: dict[str, dict[str, Any]] = {}
        for kind in TRACK_FIELDS:
            for track_id, all_keys in animation.tracks(kind).items():
                if wanted is not None and track_id not in wanted:
                    continue
                keys = [k for k in all_keys if frame is None or k.frame == frame]
                if not keys:
                    continue
                if kind == "bone":
                    found = next(
                        (b for s in self.doc.skeletons for b in s.bones if b.id == track_id), None
                    )
                    name = found.name if found is not None else ""
                else:
                    node = self.doc.find(track_id)
                    name = node.name if node is not None else ""
                entry = {"name": name, "keys": [key_data(k) for k in keys]}
                tracks.setdefault(kind, {})[track_id] = entry
        return {
            "id": animation.id,
            "name": animation.name,
            "fps": animation.fps,
            "length": animation.length,
            "loop": animation.loop,
            "close_loop": animation.close_loop,
            "keyframes": [
                {"frame": k.frame, "name": k.name, "active": k.active} for k in animation.keyframes
            ],
            "tracks": tracks,
        }

    @tool
    def key_bones(
        self,
        animation: str,
        frame: int,
        bones: dict[str, BoneOffset],
        interpolation: str | None = None,
    ) -> dict[str, Any]:
        """Key bones at one frame, each as an offset from its rest pose, for example
        `{"arm_l": {"rotation": -30}, "hips": {"y": 4}}`. Fields left out stay at rest. A bone
        carries its children, so rotations add up along a chain: to curve a chain give each bone
        the turn relative to its parent, not an angle on the page. Frames
        between keys are interpolated: `clamped` (smooth, the default for new keys), `linear`,
        `ease`, `step` or `tcb`; the mode applies from this key to the next."""
        target = self._keyable(animation, frame)
        mode = _interpolation(interpolation) if interpolation is not None else None
        if not bones:
            raise ApiError("Give at least one bone")
        ids = []
        with self.session.history.transaction("Key bones"):
            for ref, spec in bones.items():
                _, bone = self.bone(ref)
                local = apply_offset(bone.bind, bone_offset(spec))
                self.execute(set_bone_key(self.doc, target.id, bone.id, frame, local))
                if mode is not None:
                    self.execute(set_key_interpolation(self.doc, target.id, bone.id, frame, mode))
                ids.append(bone.id)
        return {"keyed": ids, "frame": frame}

    @tool
    def key_mesh(
        self,
        animation: str,
        frame: int,
        ref: str,
        points: list[MeshPoint],
        interpolation: str | None = None,
        relative: bool = False,
    ) -> dict[str, Any]:
        """Key an object's mesh at one frame, with `points` as in `set_mesh`. Points left out go
        back to where they start, so a key is a whole shape, and points never given stay fixed
        through the animation, like a flag's side on its pole. Frames between keys are
        interpolated as with `key_bones`: `interpolation` is `clamped` (the default), `linear`,
        `ease` or `step`. With `relative` the moves add to the shape shown at that frame, and
        points left out stay as they are shown, so one change goes on top of a motion. A mesh
        shapes the piece and bones carry it, so it can
        also be bound to a bone."""
        target = self._keyable(animation, frame)
        node = self.node(ref)
        mesh = getattr(node, "mesh", None)
        if mesh is None:
            raise ApiError(f"{node.name or node.id!r} has no mesh: call create_mesh first")
        if relative:
            shown = target.mesh_at(frame).get(node.id, mesh.offsets)
            moves = self._mesh_offsets(node, points, (Point(0.0, 0.0),) * len(mesh.offsets))
            offsets = tuple(a + b for a, b in zip(shown, moves, strict=True))
        else:
            rest = (Point(0.0, 0.0),) * len(mesh.offsets)
            offsets = self._mesh_offsets(node, points, rest)
        mode = _interpolation(interpolation) if interpolation is not None else None
        with self.session.history.transaction("Key mesh"):
            self.execute(key_mesh(self.doc, target.id, node.id, offsets, frame))
            if mode is not None:
                self.execute(
                    set_key_interpolation(self.doc, target.id, node.id, frame, mode, "mesh")
                )
        return {"keyed": node.id, "frame": frame}

    @tool
    def generate_motion(
        self,
        animation: str,
        refs: list[str],
        kind: str,
        amount: float = 10.0,
        cycles: int = 1,
        waves: float = 1.0,
        angle: float = 90.0,
        pinned: bool = False,
        every: int = 2,
        add: bool = False,
        first_frame: int = 0,
        last_frame: int | None = None,
    ) -> dict[str, Any]:
        """Key a motion instead of working out every point: one undo step for all of `refs`,
        objects, groups or bones. `kind`: `wave` (crests travel across the object, like a flag;
        `waves` fit across it, and `pinned` keeps one side still), `float` (all moves together),
        `pulse` (grows and shrinks from its centre), `sway` (one side stays still, the other
        swings).
        `amount` is in page units; on a bone a sway is in degrees and a pulse in percent, and a bone
        cannot wave. `angle` is the direction on the page: 0 right, 90 down. The still side is a
        quarter turn clockwise from it: moving down it is the left, moving right the bottom, moving
        left the top, moving up the right. `cycles` repeat in the frames
        chosen and always come back to the start, so a whole animation loops by itself. A key goes
        `every` so many frames. `add` layers it on the keys there, which is how to float and wave
        at once; otherwise it replaces them. An object with no mesh gets one of 16 points on its
        contour. Returns the frames keyed."""
        target = self.animation(animation)
        if every < 1:
            raise ApiError("every must be 1 or more")
        motion = Motion(kind, amount, cycles, waves, angle, pinned)
        options = {"every": every, "add": add, "first": first_frame, "last": last_frame}
        keyed: dict[str, list[int]] = {}
        with self.session.history.transaction("Generate motion"):
            for ref in refs:
                bone_id = self._bone_id(ref)
                if bone_id is not None:
                    self.execute(
                        generate_bone_motion(self.doc, target.id, bone_id, motion, **options)
                    )
                    keys = self.animation(target.id).bone_tracks[bone_id]
                else:
                    node = self.node(ref)
                    if getattr(node, "mesh", None) is None:
                        self.execute(contour_mesh(self.doc, node.id, 16))
                    self.execute(
                        generate_mesh_motion(self.doc, target.id, node.id, motion, **options)
                    )
                    keys = self.animation(target.id).mesh_tracks[node.id]
                keyed[ref] = [k.frame for k in keys]
        return {"keyed": keyed}

    def _bone_id(self, ref: str) -> str | None:
        """The bone ``ref`` names, unless it names an object."""
        if any(n is not self.doc and ref in (n.id, n.name) for n in self.doc.walk()):
            return None
        for skeleton in self.doc.skeletons:
            for bone in skeleton.bones:
                if ref in (bone.id, bone.name):
                    return bone.id
        return None

    @tool
    def key_property(
        self,
        animation: str,
        frame: int,
        refs: list[str],
        opacity: float | None = None,
        fill: str | None = None,
        stroke: str | None = None,
    ) -> dict[str, Any]:
        """Key `opacity` (0 to 1; on a group it multiplies what is inside) and / or flat `fill`
        and `stroke` colours of objects at one frame. Colours apply to the elements inside
        groups. Gradients cannot be animated."""
        target = self._keyable(animation, frame)
        nodes = self.nodes(refs)
        values: dict[str, dict[str, float | Color]] = {}
        if opacity is not None:
            if not 0.0 <= opacity <= 1.0:
                raise ApiError("opacity must be from 0 to 1")
            values["opacity"] = {n.id: float(opacity) for n in nodes}
        elements = [e for n in nodes for e in n.walk() if isinstance(e, Element)]
        for kind, value in (("fill", fill), ("stroke", stroke)):
            if value is not None:
                color = parse_color(value)
                values[kind] = {e.id: color for e in elements}
        if not any(values.values()):
            raise ApiError("Give opacity, fill or stroke, for objects that have them")
        self.execute(key_properties(self.doc, target.id, values, frame))
        return {"keyed": [n.id for n in nodes], "frame": frame}

    @tool
    def key_visibility(
        self, animation: str, frame: int, refs: list[str], visible: bool
    ) -> dict[str, Any]:
        """Show or hide objects from `frame` on. Before an object's first visibility key it
        shows as the art stores it (see `set_node`)."""
        target = self._keyable(animation, frame)
        ids = self.node_ids(refs)
        self.execute(set_visibility_key(self.doc, target.id, ids, frame, visible))
        return {"keyed": ids, "frame": frame}

    @tool
    def make_switch(self, refs: list[str], on: bool = True) -> dict[str, Any]:
        """Turn groups into switch groups, which show only one child (mouths, hands, swapped
        sprites), or back into normal groups with `on` false."""
        ids = self.node_ids(refs)
        self.execute(set_switch(self.doc, ids, on))
        return {"changed": ids}

    @tool
    def show_switch_child(self, child: str) -> dict[str, Any]:
        """Choose which child a switch group shows outside any animation."""
        node = self.node(child)
        group = self._switch_of(node)
        self.execute(SetProperties(group.id, {"active": node.id}, "Switch child"))
        return {"group": group.id, "active": node.id}

    @tool
    def key_switch(self, animation: str, frame: int, child: str) -> dict[str, Any]:
        """Show this child of its switch group from `frame` on. Before the group's first switch
        key it shows the child chosen with `show_switch_child`."""
        target = self._keyable(animation, frame)
        node = self.node(child)
        group = self._switch_of(node)
        key = SwitchKey(frame, node.id)
        self.execute(
            update_animation(
                self.doc, target.id, lambda a: a.with_switch_key(group.id, key), "Key switch"
            )
        )
        return {"group": group.id, "child": node.id, "frame": frame}

    def _existing_key(self, animation: Animation, kind: str, track: str, frame: int) -> None:
        if not any(k.frame == frame for k in animation.tracks(kind).get(track, ())):
            raise ApiError(f"No {kind} key at frame {frame} on {track!r}")

    @tool
    def delete_key(self, animation: str, kind: str, track: str, frame: int) -> dict[str, Any]:
        """Delete one key. `kind`: `bone`, `mesh`, `opacity`, `fill`, `stroke`, `visibility` or
        `switch`. `track` is the bone or object (the switch group for `switch`)."""
        target = self.animation(animation)
        track_id = self._track(kind, track)
        self._existing_key(target, kind, track_id, frame)
        self.execute(delete_key(self.doc, target.id, kind, track_id, frame))
        return {"deleted": frame, "track": track_id}

    @tool
    def move_key(
        self, animation: str, kind: str, track: str, from_frame: int, to_frame: int
    ) -> dict[str, Any]:
        """Move one key in time; a key already at `to_frame` is replaced. `kind` and `track` as
        in `delete_key`."""
        target = self._keyable(animation, to_frame)
        track_id = self._track(kind, track)
        self._existing_key(target, kind, track_id, from_frame)
        self.execute(move_key(self.doc, target.id, kind, track_id, from_frame, to_frame))
        return {"moved": to_frame, "track": track_id}

    @tool
    def set_interpolation(
        self,
        animation: str,
        kind: str,
        track: str,
        frame: int,
        mode: str,
        tension: float = 0.0,
        continuity: float = 0.0,
        bias: float = 0.0,
    ) -> dict[str, Any]:
        """Change how a key of kind `bone`, `mesh`, `opacity`, `fill` or `stroke` moves on to the
        next one: `clamped`, `linear`, `ease`, `step` or `tcb`. With `tcb`, `tension`,
        `continuity` and `bias` (-1 to 1) shape the curve."""
        target = self.animation(animation)
        track_id = self._track(kind, track)
        if kind not in INTERPOLATED_KINDS:
            raise ApiError(f"{kind} keys hold their value until the next key")
        self._existing_key(target, kind, track_id, frame)
        chosen = _interpolation(mode)
        if chosen == Interpolation.TCB:
            cmd = set_key_tcb(self.doc, target.id, track_id, frame, tension, continuity, bias, kind)
        else:
            cmd = set_key_interpolation(self.doc, target.id, track_id, frame, chosen, kind)
        self.execute(cmd)
        return {"changed": frame, "track": track_id}

    @tool
    def set_keyframe(
        self, animation: str, frame: int, name: str | None = None, active: bool | None = None
    ) -> dict[str, Any]:
        """Mark `frame` as a named keyframe, a mark on the timeline (no keys are added), or
        change one. An inactive keyframe does not retime keys when moved."""
        target = self._keyable(animation, frame)
        with self.session.history.transaction("Keyframe"):
            if target.keyframe_at(frame) is None:
                self.execute(add_keyframe(self.doc, target.id, frame, name or ""))
                if active is not None:
                    self.execute(set_keyframe(self.doc, target.id, frame, active=active))
            elif name is not None or active is not None:
                self.execute(set_keyframe(self.doc, target.id, frame, name, active))
        return {"keyframe": frame}

    @tool
    def remove_keyframe(
        self, animation: str, frame: int, with_keys: bool = False
    ) -> dict[str, Any]:
        """Delete the keyframe at `frame`, and every key on that frame with `with_keys`."""
        target = self.animation(animation)
        self.execute(remove_keyframe(self.doc, target.id, frame, with_keys))
        return {"removed": frame}

    @tool
    def move_keyframe(self, animation: str, from_frame: int, to_frame: int) -> dict[str, Any]:
        """Move a keyframe; keys between it and its neighbouring keyframes are retimed to fit."""
        target = self._keyable(animation, to_frame)
        self.execute(move_keyframe(self.doc, target.id, from_frame, to_frame))
        return {"moved": to_frame}

    @tool
    def duplicate_keyframe(self, animation: str, from_frame: int, to_frame: int) -> dict[str, Any]:
        """Copy everything shown at the keyframe `from_frame` to a new keyframe at `to_frame`,
        for example to close a loop. A keyframe is a mark made with `set_keyframe`, not any frame
        with keys: mark `from_frame` first."""
        target = self._keyable(animation, to_frame)
        self.execute(duplicate_keyframe(self.doc, target.id, from_frame, to_frame))
        return {"keyframe": to_frame}

    @tool
    def import_lipsync(
        self,
        animation: str,
        group: str,
        path: str,
        mapping: dict[str, str] | None = None,
        start_frame: int = 0,
    ) -> dict[str, Any]:
        """Key a switch group from a Papagayo `.pgo` or Rhubarb `.tsv` / `.xml` / `.json` file.
        `mapping` gives the child to show per phoneme; by default children named like the
        phonemes are used. Returns the keys added and the phonemes that matched no child."""
        target = self.animation(animation)
        node = self.node(group)
        if not isinstance(node, Group):
            raise ApiError(f"{group!r} is not a group")
        file = Path(path).expanduser().resolve()
        if not file.is_file():
            raise ApiError(f"No file at {file}")
        lipsync = read_lipsync(file)
        phonemes = list(dict.fromkeys(c.phoneme for c in lipsync.cues))
        children = {c.id: c.name for c in node.children}
        chosen: dict[str, str | None] = default_mapping(phonemes, children)
        for phoneme, child in (mapping or {}).items():
            chosen[phoneme] = self.node(child).id
        rig = RigState()
        rig.set_animation(target.id)
        cmd, count = import_lipsync(self.doc, rig, node.id, lipsync, chosen, start_frame)
        self.execute(cmd)
        return {"keys": count, "unmapped": [p for p in phonemes if chosen.get(p) is None]}
