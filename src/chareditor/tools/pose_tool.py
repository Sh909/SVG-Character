"""Pose tool (O): pose skeletons in pose mode.

Drag a bone to rotate it around its origin (its children and the art bound to
them follow); drag a root bone's origin to move the whole skeleton. Shift
snaps the bone's direction to 15°. Click a bound piece of art to select its
bone. The selected bone shows a rotate arrow past its tip (and a move arrow on
a root bone's origin); both can be dragged. Only the current pose changes,
the art and the bind pose stay as they are; every drag is one undo step.

As in Blender, with a bone selected: G moves, R rotates and S scales it following the
pointer (type a value, X or Y lock an axis; click or Enter confirms, Esc or right click
cancels). Alt+G, Alt+R and Alt+S clear its move, rotation and scale. Ctrl+C copies the
pose of its skeleton, Ctrl+V pastes it and Ctrl+Shift+V pastes it mirrored across the
body (``.L`` and ``.R`` bones swap). Right click a bone for the same commands.
"""

from __future__ import annotations

import math
from dataclasses import replace

from chareditor.core.commands.animation_cmds import pose_bone
from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import N_, tr
from chareditor.core.rig import binding_of, find_bone
from chareditor.core.skeleton import BoneTransform, Skeleton, apply_offset
from chareditor.core.skeleton.bone_ops import mirrored_offsets
from chareditor.render import geometry
from chareditor.tools.base import (
    HANDLE_RADIUS_PX,
    SEPARATOR,
    HandleKind,
    KeyEvent,
    MenuItem,
    Overlay,
    OverlayHandle,
    PointerEvent,
    Tool,
    ToolContext,
)
from chareditor.tools.bones import BoneHit, PlacedBone, bone_at, placed_bones
from chareditor.tools.modal_input import TIMELINE_KEYS, ModalInput

STATUS = N_(
    "Drag a bone to rotate it, drag a root bone's origin to move the skeleton; "
    "Shift snaps to 15°; click a bound piece to select its bone; with a bone selected: "
    "G move, R rotate, S scale, Alt+G / R / S clear; right click: pose menu"
)
MODAL_STATUS = N_(
    "Move the pointer, type a value, X / Y lock the axis; "
    "click or Enter confirms, Esc or right click cancels"
)
SNAP_DEGREES = 15.0
MERGE_KEY = "pose-tool"
# Screen pixels between a bone's tip and its rotate arrow.
ROTATE_HANDLE_OFFSET_PX = 14.0


def _angle(origin: Point, p: Point) -> float:
    return math.degrees(math.atan2(p.y - origin.y, p.x - origin.x))


class PoseTool(Tool):
    name = "pose"
    label = "Pose"
    shortcut = "O"
    cursor = "rotate"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._hit: BoneHit | None = None
        self._start: Point | None = None
        self._moving = False
        self._edited = False
        self._pending_before: dict[str, BoneTransform] | None = None
        self._hover: str | None = None
        self._hot_handle: str | None = None  # "tip" or "origin"
        # G / R / S (modal, no button held): "grab", "rotate" or "scale".
        self._modal = ""
        self._modal_bone: str | None = None
        self._modal_start = Point(0, 0)  # pointer when it started
        self._modal_at = Point(0, 0)  # the pointer now
        self._modal_shift = False
        self._modal_local = BoneTransform()  # the bone's local transform when it started
        self._modal_origin = Point(0, 0)
        self._input = ModalInput()
        self._confirmed = False  # the press that confirmed (its release is ignored)
        self._pointer: Point | None = None
        self._copied: dict[str, BoneTransform] = {}  # bone id -> offset (Ctrl+C)

    def activate(self) -> None:
        self.session.rig.set_pose_mode(True)
        self.session.selection.clear()  # the art is not edited in pose mode
        self.ctx.set_status(STATUS)

    # --- pointer ----------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        self._pointer = event.pos
        if self._modal:
            self.confirm_modal()
            self._confirmed = True
            return
        rig = self.session.rig
        hit = self.handle_at(event.pos, event.pixel_size) or bone_at(
            self.session, event.pos, event.pixel_size
        )
        if hit is None:
            rig.select_bone(self.bone_of_art(event))
            return
        rig.select_bone(hit.placed.bone.id)
        self._hit = hit
        self._start = event.pos
        self._moving = hit.part == "origin" and hit.placed.bone.parent is None
        self._pending_before = dict(rig.pending)

    def bone_of_art(self, event: PointerEvent) -> str | None:
        """Bone of the bound piece under the pointer (as posed)."""
        doc = self.session.document
        display = self.session.rig.display(doc)
        element = geometry.hit_test(doc, event.pos, 3 * event.pixel_size, display)
        node = element
        while node is not None:
            bound = binding_of(doc, node.id)
            if bound is not None:
                return bound[1]
            node = node.parent
        return None

    def move(self, event: PointerEvent) -> None:
        self._pointer = event.pos
        if self._modal:
            self._modal_at = event.pos
            self._modal_shift = event.modifiers.shift
            self._modal_apply()
            return
        hit, start = self._hit, self._start
        if hit is None or start is None:
            handle = self.handle_at(event.pos, event.pixel_size)
            hover = bone_at(self.session, event.pos, event.pixel_size)
            hot = hover.placed.bone.id if hover is not None else None
            hot_handle = handle.part if handle is not None else None
            if (hot, hot_handle) != (self._hover, self._hot_handle):
                self._hover, self._hot_handle = hot, hot_handle
                self.ctx.request_redraw()
            return
        doc = self.session.document
        found = find_bone(doc, hit.placed.bone.id)
        if found is None:
            return
        skeleton, bone = found
        skeleton = self.session.rig.displayed(doc, skeleton)  # the pose that is shown
        start_local = skeleton.local(bone, posed=True)
        if self._moving:
            # A root bone's local position is its origin in the document; the
            # press-time origin is the reference, so merged steps do not add up.
            origin = hit.placed.origin + (event.pos - start)
            local = replace(start_local, x=origin.x, y=origin.y)
        else:
            origin = hit.placed.origin
            axis = hit.placed.world.map_vector((1.0, 0.0))
            start_world = math.degrees(math.atan2(axis.y, axis.x))
            world_angle = start_world + _angle(origin, event.pos) - _angle(origin, start)
            if event.modifiers.shift:
                world_angle = round(world_angle / SNAP_DEGREES) * SNAP_DEGREES
            parent = skeleton.world_transforms(True).get(bone.parent) if bone.parent else None
            parent_angle = 0.0
            if parent is not None:
                p_axis = parent.map_vector((1.0, 0.0))
                parent_angle = math.degrees(math.atan2(p_axis.y, p_axis.x))
            local = replace(start_local, rotation=world_angle - parent_angle)
        cmd = pose_bone(doc, self.session.rig, bone.id, local, MERGE_KEY)
        if cmd is not None:
            self.ctx.execute(cmd)
            self._edited = True
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        if self._confirmed:
            self._confirmed = False
            return
        self._finish()

    def cancel(self) -> None:
        self._modal = ""
        self._modal_bone = None
        if self._edited:
            self.session.history.end_merge()
            self.session.history.undo()
        elif self._pending_before is not None:
            rig = self.session.rig
            rig.pending = self._pending_before
            rig.changed.emit(None)
        self._finish()

    def _finish(self) -> None:
        self.session.history.end_merge()
        self._hit = None
        self._start = None
        self._moving = False
        self._edited = False
        self._pending_before = None
        self.ctx.request_redraw()

    def wants_key(self, event: KeyEvent) -> bool:
        if self._modal:
            # The timeline's keys do nothing until this ends, or the frame would change under it.
            return event.key in ("Enter", "Escape", *TIMELINE_KEYS) or self._input.wants(event)
        mods = event.modifiers
        has_bone = self.session.rig.selected_bone_id is not None and self._hit is None
        if event.key in ("G", "R", "S"):
            return has_bone and not (mods.ctrl or mods.shift)
        if event.key in ("C", "V") and mods.ctrl and not mods.alt:
            return bool(self.session.document.skeletons)
        return False

    def key_press(self, event: KeyEvent) -> bool:
        rig = self.session.rig
        if self._modal:
            if event.key == "Enter":
                self.confirm_modal()
            elif event.key == "Escape":
                self.cancel()
            elif event.key in TIMELINE_KEYS:
                pass
            elif self._input.key(event):
                self._modal_apply()
                typed = self._input.describe()
                self.ctx.set_status(
                    f"{tr(self._modal.capitalize())} {typed}" if typed else MODAL_STATUS
                )
            else:
                return False
            return True
        if event.key in ("G", "R", "S") and self.wants_key(event):
            bone_id = rig.selected_bone_id
            assert bone_id is not None
            if event.modifiers.alt:
                self.clear(bone_id, {"G": "move", "R": "rotation", "S": "scale"}[event.key])
            else:
                self.start_modal(bone_id, {"G": "grab", "R": "rotate", "S": "scale"}[event.key])
            return True
        if event.key == "C" and self.wants_key(event):
            self.copy_pose()
            return True
        if event.key == "V" and self.wants_key(event):
            self.paste_pose(flipped=event.modifiers.shift)
            return True
        if event.key == "Escape":
            if self._hit is not None:
                self.cancel()
            else:
                self.session.rig.select_bone(None)
            return True
        return False

    def hot_bone(self) -> str | None:
        return self._hover

    # --- G / R / S (modal) ------------------------------------------------------

    def start_modal(self, bone_id: str, kind: str) -> None:
        doc = self.session.document
        found = find_bone(doc, bone_id)
        placed = next((p for p in placed_bones(self.session) if p.bone.id == bone_id), None)
        if found is None or placed is None:
            return
        rig = self.session.rig
        self._modal, self._modal_bone = kind, bone_id
        self._modal_start = self._pointer if self._pointer is not None else placed.tip
        self._modal_at = self._modal_start
        self._modal_local = rig.displayed(doc, found[0]).local(found[1], posed=True)
        self._modal_origin = placed.origin
        self._input = ModalInput()
        self._edited = False
        self._pending_before = dict(rig.pending)
        self.ctx.set_status(MODAL_STATUS)

    def _modal_apply(self) -> None:
        doc, rig = self.session.document, self.session.rig
        found = find_bone(doc, self._modal_bone) if self._modal_bone else None
        if found is None:
            return
        skeleton, bone = found
        base, typed = self._modal_local, self._input.value()
        if self._modal == "grab":
            delta = self._input.move(self._modal_at - self._modal_start)
            parent = rig.displayed(doc, skeleton).world_transforms(True).get(bone.parent or "")
            if parent is not None:
                delta = parent.inverted().map_vector(delta)
            local = replace(base, x=base.x + delta.x, y=base.y + delta.y)
        elif self._modal == "rotate":
            o = self._modal_origin
            turn = _angle(o, self._modal_at) - _angle(o, self._modal_start)
            if typed is not None:
                turn = typed
            elif self._modal_shift:
                turn = round(turn / SNAP_DEGREES) * SNAP_DEGREES
            local = replace(base, rotation=base.rotation + turn)
        else:
            o = self._modal_origin
            factor = o.distance_to(self._modal_at) / (o.distance_to(self._modal_start) or 1.0)
            factor = typed if typed is not None else factor
            sx = 1.0 if self._input.axis == "y" else factor
            sy = 1.0 if self._input.axis == "x" else factor
            local = replace(base, scale_x=base.scale_x * sx, scale_y=base.scale_y * sy)
        self._pose(bone.id, local)
        self.ctx.request_redraw()

    def _pose(self, bone_id: str, local: BoneTransform) -> None:
        doc = self.session.document
        cmd = pose_bone(doc, self.session.rig, bone_id, local, MERGE_KEY)
        if cmd is not None:
            self.ctx.execute(cmd)
            self._edited = True

    def confirm_modal(self) -> None:
        self._modal = ""
        self._modal_bone = None
        self.ctx.set_status(STATUS)
        self._finish()

    def context_click(self, event: PointerEvent) -> None:
        self._pointer = event.pos
        if self._modal:
            self.cancel()
            self.ctx.set_status(STATUS)
            return
        hit = bone_at(self.session, event.pos, event.pixel_size)
        bone_id = hit.placed.bone.id if hit is not None else self.session.rig.selected_bone_id
        if bone_id is None:
            return
        self.session.rig.select_bone(bone_id)
        self.ctx.request_redraw()
        self.ctx.show_menu(self.pose_menu(bone_id))

    def pose_menu(self, bone_id: str) -> list[MenuItem]:
        return [
            MenuItem(tr("Move (G)"), lambda: self.start_modal(bone_id, "grab")),
            MenuItem(tr("Rotate (R)"), lambda: self.start_modal(bone_id, "rotate")),
            MenuItem(tr("Scale (S)"), lambda: self.start_modal(bone_id, "scale")),
            SEPARATOR,
            MenuItem(tr("Clear Move (Alt+G)"), lambda: self.clear(bone_id, "move")),
            MenuItem(tr("Clear Rotation (Alt+R)"), lambda: self.clear(bone_id, "rotation")),
            MenuItem(tr("Clear Scale (Alt+S)"), lambda: self.clear(bone_id, "scale")),
            SEPARATOR,
            MenuItem(tr("Copy Pose (Ctrl+C)"), self.copy_pose),
            MenuItem(tr("Paste Pose (Ctrl+V)"), self.paste_pose, enabled=bool(self._copied)),
            MenuItem(
                tr("Paste Mirrored (Ctrl+Shift+V)"),
                lambda: self.paste_pose(flipped=True),
                enabled=bool(self._copied),
            ),
        ]

    def clear(self, bone_id: str, what: str) -> None:
        """Take the bone's move, rotation or scale back to rest (Alt+G, Alt+R, Alt+S)."""
        doc, rig = self.session.document, self.session.rig
        found = find_bone(doc, bone_id)
        if found is None:
            return
        skeleton, bone = found
        offset = rig.displayed_pose(doc, skeleton).offset(bone_id)
        if what == "move":
            offset = replace(offset, x=0.0, y=0.0)
        elif what == "rotation":
            offset = replace(offset, rotation=0.0)
        else:
            offset = replace(offset, scale_x=1.0, scale_y=1.0)
        self._pose(bone_id, apply_offset(bone.bind, offset))
        self._finish()

    def _skeleton(self) -> Skeleton | None:
        """The selected bone's skeleton, or the only one."""
        doc = self.session.document
        found = find_bone(doc, self.session.rig.selected_bone_id or "")
        if found is not None:
            return found[0]
        return doc.skeletons[0] if len(doc.skeletons) == 1 else None

    def copy_pose(self) -> None:
        skeleton = self._skeleton()
        if skeleton is None:
            self.ctx.set_status(tr("Select a bone of the skeleton whose pose to copy"))
            return
        pose = self.session.rig.displayed_pose(self.session.document, skeleton)
        self._copied = {b.id: pose.offset(b.id) for b in skeleton.bones}
        self.ctx.set_status(tr("Copied the pose of {0}").format(skeleton.name))

    def paste_pose(self, flipped: bool = False) -> None:
        """Pose the skeleton as copied, as one undo step (keyed when animating)."""
        if not self._copied:
            self.ctx.set_status(tr("Copy a pose first (Ctrl+C)"))
            return
        doc = self.session.document
        skeleton = next((s for s in doc.skeletons if s.bone(next(iter(self._copied)))), None)
        if skeleton is None:
            self.ctx.set_status(tr("The copied bones no longer exist"))
            return
        offsets = mirrored_offsets(skeleton, self._copied) if flipped else self._copied
        label = "Paste mirrored pose" if flipped else "Paste pose"
        with self.session.history.transaction(label):
            for bone in skeleton.bones:
                if bone.id in offsets:
                    self._pose(bone.id, apply_offset(bone.bind, offsets[bone.id]))
        self._edited = False
        self.session.history.end_merge()
        self.ctx.request_redraw()

    # --- handles of the selected bone -------------------------------------------

    def _selected(self) -> PlacedBone | None:
        rig = self.session.rig
        if not rig.show_bones or rig.selected_bone_id is None:
            return None
        return next((p for p in placed_bones(self.session)
                     if p.bone.id == rig.selected_bone_id), None)  # fmt: skip

    def _handles(self, pixel_size: float) -> list[tuple[str, Point, float]]:
        """Part ("tip" rotates, "origin" moves), position and angle of the
        selected bone's handles."""
        placed = self._selected()
        if placed is None:
            return []
        axis = placed.world.map_vector((1.0, 0.0))
        angle = math.degrees(math.atan2(axis.y, axis.x))
        length = math.hypot(axis.x, axis.y) or 1.0
        offset = ROTATE_HANDLE_OFFSET_PX * pixel_size / length
        rotate = placed.tip + Point(axis.x * offset, axis.y * offset)
        handles = [("tip", rotate, angle)]
        if placed.bone.parent is None:
            handles.append(("origin", placed.origin, 0.0))
        return handles

    def handle_at(self, pos: Point, pixel_size: float) -> BoneHit | None:
        """The selected bone's handle under ``pos``, as a hit on that bone."""
        placed = self._selected()
        for part, at, _angle in self._handles(pixel_size):
            if placed is not None and at.distance_to(pos) <= HANDLE_RADIUS_PX * pixel_size:
                return BoneHit(placed, part)
        return None

    def overlays(self, pixel_size: float) -> list[Overlay]:
        active = self._hit.part if self._hit is not None else self._hot_handle
        kinds = {"tip": HandleKind.ROTATE, "origin": HandleKind.MOVE}
        return [OverlayHandle(at, kinds[part], angle, part == active)
                for part, at, angle in self._handles(pixel_size)]  # fmt: skip
