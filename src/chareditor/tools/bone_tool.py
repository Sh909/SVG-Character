"""Bone tool (J): build skeletons in edit mode.

- Drag from a bone's tip: new child bone connected to that tip.
- Drag elsewhere: a child of the selected bone (not connected), or, with no
  bone selected, the root bone of a new skeleton.
- Drag a bone's origin or body: move the bone (its children follow; the art
  stays, its bindings are implicit). Alt+drag a tip: change the bone's
  direction and length (connected children stay on the tip).
- Click selects a bone, click on empty canvas deselects; Delete removes the
  selected bone and its children. Shift snaps angles to 15°; points snap
  like the other drawing tools.
- G (Blender's grab): the selected bone follows the pointer; with snapping
  on its origin sticks to other bones' tips, and confirming there makes it
  a connected child of that bone. R asks whether to rotate around the
  bone's origin (head) or tip (tail), then the bone turns with the pointer
  (Shift snaps to 15°). Click or Enter confirms, Esc or right click cancels.
- E extrudes a new bone from the selected bone's tip, Shift+D duplicates it with its
  children, and S changes its length, all following the pointer as in Blender. While G,
  R, S or E run, type a value and press X or Y to lock an axis.
- Alt+F makes the bone point the other way.
- Right click a bone: Clear Parent, Connect to Parent, Set Parent, the moves above,
  Subdivide, Switch Direction, Symmetrize, Rename, Delete.

Every drag, G and R is one undo step. Editing bones only changes the bind
pose.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import replace

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.skeleton_cmds import (
    add_bone,
    add_skeleton,
    connect_bone,
    remove_bones,
    reparent_bone,
    set_bone,
    set_skeletons,
)
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.i18n import N_, tr
from chareditor.core.rig import find_bone
from chareditor.core.skeleton import Bone, Skeleton, SkeletonError
from chareditor.core.skeleton.bone_ops import (
    duplicated,
    extruded,
    flipped,
    is_connected,
    local_bind,
    subdivided,
    symmetrized,
    with_length,
)
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    SEPARATOR,
    KeyEvent,
    MenuItem,
    Overlay,
    OverlayLine,
    OverlaySnap,
    PointerEvent,
    Tool,
    ToolContext,
)
from chareditor.tools.bones import BoneHit, PlacedBone, bone_at, placed_bones
from chareditor.tools.modal_input import TIMELINE_KEYS, ModalInput
from chareditor.tools.snapping import SnapKind, Snapper, SnapResult

STATUS = N_(
    "Drag to create a bone (from a tip: connected child); drag a bone to move it, "
    "Alt+drag its tip to aim it; with a bone selected: G move, R rotate, S length, E extrude, "
    "Shift+D duplicate; right click: bone menu"
)
MODAL_STATUS = N_(
    "Move the pointer, type a value, X / Y lock the axis; "
    "click or Enter confirms, Esc or right click cancels"
)
SNAP_DEGREES = 15.0
MERGE_KEY = "bone-tool"


def _angle(p0: Point, p1: Point, snap: bool) -> float:
    angle = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
    return round(angle / SNAP_DEGREES) * SNAP_DEGREES if snap else angle


class BoneTool(Tool):
    name = "bone"
    label = "Bone"
    shortcut = "J"
    cursor = "cross"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._start: Point | None = None
        self._mode = ""  # "create", "move" or "aim"
        self._hit: BoneHit | None = None
        self._bone_id: str | None = None  # bone being created
        self._parent_id: str | None = None
        self._connected = False
        self._snapper: Snapper | None = None
        self._snap: SnapResult | None = None
        self._hover: str | None = None
        self._edited = False  # this drag executed a command (undone on cancel)
        self._pointer: Point | None = None  # last pointer position
        # G / R (modal, no button held): "grab" or "rotate".
        self._modal = ""
        self._modal_bone: str | None = None
        self._modal_pointer = Point(0, 0)  # pointer when it started
        self._modal_origin = Point(0, 0)  # bone origin when it started
        self._modal_angle = 0.0  # bone direction when it started
        self._pivot = Point(0, 0)  # rotate around this point
        self._tips: list[tuple[Point, str, str]] = []  # (tip, bone id, skeleton id)
        self._attach_to: str | None = None  # bone whose tip the grabbed origin is on
        self._confirmed = False  # the press that confirmed G / R (its release is ignored)
        self._input = ModalInput()
        self._modal_at = Point(0, 0)  # the pointer now
        self._modal_pixel = 1.0
        self._modal_shift = False
        self._modal_length = 0.0  # bone length when it started
        self._modal_reselect: str | None = None  # selected again if the modal is cancelled

    def activate(self) -> None:
        # Bones are built at rest.
        self.session.rig.set_pose_mode(False)
        self.ctx.set_status(STATUS)

    # --- pointer ----------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        self._pointer = event.pos
        if self._modal:
            self.confirm_modal()
            self._confirmed = True
            return
        rig = self.session.rig
        self._snapper = Snapper(self.session)
        hit = bone_at(self.session, event.pos, event.pixel_size)
        self._hit = hit
        self._bone_id = None
        if hit is not None and not (hit.part == "tip" and not event.modifiers.alt):
            rig.select_bone(hit.placed.bone.id)
            self._mode = "aim" if hit.part == "tip" else "move"
            self._start = event.pos
            return
        self._mode = "create"
        if hit is not None:  # from a tip: connected child
            self._parent_id, self._connected = hit.placed.bone.id, True
            self._start = hit.placed.tip
        else:
            self._parent_id, self._connected = rig.selected_bone_id, False
            self._start = self._snapped(event)

    def move(self, event: PointerEvent) -> None:
        self._pointer = event.pos
        if self._modal:
            self._modal_move(event)
            return
        if self._start is None:
            hover = bone_at(self.session, event.pos, event.pixel_size)
            hot = hover.placed.bone.id if hover is not None else None
            if hot != self._hover:
                self._hover = hot
                self.ctx.request_redraw()
            return
        pos = self._snapped(event)
        if self._mode == "create":
            if self._bone_id is None and (
                self._start.distance_to(event.pos) <= DRAG_TOLERANCE_PX * event.pixel_size
            ):
                return
            self._drag_create(pos, event.modifiers.shift)
        elif self._mode == "move":
            self._drag_move(pos)
        elif self._mode == "aim":
            self._drag_aim(pos, event.modifiers.shift)
        self._edited = True
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        if self._confirmed:
            self._confirmed = False
            return
        if self._mode == "create" and self._bone_id is None:
            if self._hit is not None:  # click on a tip selects that bone
                self.session.rig.select_bone(self._hit.placed.bone.id)
            else:
                self.session.rig.select_bone(None)
        self._finish()

    def cancel(self) -> None:
        if self._modal:
            self.cancel_modal()
            return
        if self._edited:
            self.session.history.end_merge()
            self.session.history.undo()
        self._finish()

    def _finish(self) -> None:
        self.session.history.end_merge()
        self._start = None
        self._edited = False
        self._mode = ""
        self._hit = None
        self._bone_id = None
        self._snapper = None
        self._snap = None
        self.ctx.request_redraw()

    def _snapped(self, event: PointerEvent) -> Point:
        self._snap = (
            self._snapper.snap_point(event.pos, event.pixel_size) if self._snapper else None
        )
        return self._snap.point if self._snap is not None else event.pos

    # --- edits ------------------------------------------------------------------

    def _parent_world(self, bone_id: str | None) -> Transform | None:
        if bone_id is None:
            return None
        found = find_bone(self.session.document, bone_id)
        return found[0].world_transforms(False)[bone_id] if found else None

    def _drag_create(self, pos: Point, snap: bool) -> None:
        assert self._start is not None
        doc = self.session.document
        angle = _angle(self._start, pos, snap)
        length = self._start.distance_to(pos)
        bind = local_bind(self._parent_world(self._parent_id), self._start, angle)
        if self._bone_id is None:
            found = find_bone(doc, self._parent_id) if self._parent_id else None
            if found is None:
                skeleton = Skeleton(name=f"Skeleton {len(doc.skeletons) + 1}")
                bone = Bone(name="Bone 1", length=length, bind=bind)
                cmd: Command = add_skeleton(doc, skeleton.with_bone(bone))
            else:
                skeleton = found[0]
                name = f"Bone {len(skeleton.bones) + 1}"
                bone = Bone(name=name, parent=self._parent_id, length=length, bind=bind)
                cmd = add_bone(doc, skeleton.id, bone)
            self.ctx.execute(CompoundCommand([cmd], "Create bone", MERGE_KEY))
            self._bone_id = bone.id
            self.session.rig.select_bone(bone.id)
            return
        found = find_bone(doc, self._bone_id)
        assert found is not None
        bone = replace(found[1], length=length, bind=bind)
        self.ctx.execute(set_bone(doc, bone, "Create bone", MERGE_KEY))

    def _drag_move(self, pos: Point) -> None:
        hit = self._hit
        assert hit is not None and self._start is not None
        doc = self.session.document
        found = find_bone(doc, hit.placed.bone.id)
        if found is None:
            return
        bone = found[1]
        # Keep the grabbed point under the pointer: move the origin by the drag.
        origin = hit.placed.origin + (pos - self._start)
        axis = hit.placed.world.map_vector((1.0, 0.0))
        angle = math.degrees(math.atan2(axis.y, axis.x))
        bind = local_bind(self._parent_world(bone.parent), origin, angle)
        self.ctx.execute(set_bone(doc, replace(bone, bind=bind), "Move bone", MERGE_KEY))

    def _drag_aim(self, pos: Point, snap: bool) -> None:
        hit = self._hit
        assert hit is not None
        doc = self.session.document
        found = find_bone(doc, hit.placed.bone.id)
        if found is None:
            return
        skeleton, bone = found
        origin = hit.placed.origin
        bind = local_bind(self._parent_world(bone.parent), origin, _angle(origin, pos, snap))
        edited = with_length(skeleton, bone.id, origin.distance_to(pos))
        edited = edited.with_bone(replace(edited.get_bone(bone.id), bind=bind))
        self._replace_skeleton(edited, "Aim bone")

    def _replace_skeleton(self, edited: Skeleton, label: str) -> None:
        doc = self.session.document
        skeletons = [edited if s.id == edited.id else s for s in doc.skeletons]
        self.ctx.execute(set_skeletons(doc, skeletons, label, MERGE_KEY))

    def delete_selected(self) -> None:
        bone_id = self.session.rig.selected_bone_id
        if bone_id is None or find_bone(self.session.document, bone_id) is None:
            return
        self.ctx.execute(remove_bones(self.session.document, [bone_id]))
        self.session.rig.select_bone(None)

    # --- keys and feedback ------------------------------------------------------

    def wants_key(self, event: KeyEvent) -> bool:
        if self._modal:
            # The timeline's keys do nothing until this ends.
            return event.key in ("Escape", "Enter", *TIMELINE_KEYS) or self._input.wants(event)
        has_bone = self.session.rig.selected_bone_id is not None
        mods = event.modifiers
        plain = not (mods.ctrl or mods.alt or mods.shift)
        idle = has_bone and self._start is None
        if event.key in ("G", "R", "S", "E"):
            return plain and idle
        if event.key == "D":
            return mods.shift and not (mods.ctrl or mods.alt) and idle
        if event.key == "F":
            return mods.alt and not (mods.ctrl or mods.shift) and idle
        return event.key in ("Delete", "Backspace") and has_bone

    def key_press(self, event: KeyEvent) -> bool:
        if self._modal:
            if event.key == "Enter":
                self.confirm_modal()
            elif event.key == "Escape":
                self.cancel_modal()
            elif event.key in TIMELINE_KEYS:
                return True
            elif self._input.key(event):
                self._modal_apply()
                self._modal_status()
                return True
            return event.key in ("Enter", "Escape")
        bone_id = self.session.rig.selected_bone_id
        if bone_id is not None and event.key in ("G", "R", "S", "E", "D", "F"):
            if not self.wants_key(event):
                return False
            if event.key == "G":
                self.start_grab(bone_id)
            elif event.key == "R":
                self.ctx.show_menu(self._rotate_items(bone_id))
            elif event.key == "S":
                self.start_scale(bone_id)
            elif event.key == "E":
                self.extrude(bone_id)
            elif event.key == "D":
                self.duplicate(bone_id)
            else:
                self.switch_direction(bone_id)
            return True
        if event.key in ("Delete", "Backspace") and self.session.rig.selected_bone_id:
            self.delete_selected()
            return True
        if event.key == "Escape":
            if self._start is not None:
                self.cancel()
            else:
                self.session.rig.select_bone(None)
            return True
        return False

    def hot_bone(self) -> str | None:
        return self._hover

    def overlays(self, pixel_size: float) -> list[Overlay]:
        items: list[Overlay] = []
        if self._modal == "rotate" and self._pointer is not None:
            items.append(OverlayLine(self._pivot, self._pointer))
        snap = self._snap
        if (self._start is not None or self._modal) and snap is not None:
            items.append(OverlaySnap(snap.point, snap.kind.value))
        return items

    # --- G / R (modal) ----------------------------------------------------------

    def _placed(self, bone_id: str) -> PlacedBone | None:
        return next((p for p in placed_bones(self.session) if p.bone.id == bone_id), None)

    def _start_modal(self, kind: str, placed: PlacedBone) -> None:
        self._modal = kind
        self._modal_bone = placed.bone.id
        self._modal_pointer = self._pointer if self._pointer is not None else placed.tip
        self._modal_origin = placed.origin
        axis = placed.world.map_vector((1.0, 0.0))
        self._modal_angle = math.degrees(math.atan2(axis.y, axis.x))
        self._modal_length = placed.bone.length
        self._modal_at = self._modal_pointer
        self._input = ModalInput()
        self._edited = False
        self.session.rig.select_bone(placed.bone.id)
        self.ctx.set_status(MODAL_STATUS)

    def _modal_status(self) -> None:
        typed = self._input.describe()
        self.ctx.set_status(f"{tr(self._modal.capitalize())} {typed}" if typed else MODAL_STATUS)

    def start_grab(self, bone_id: str) -> None:
        """Move the bone with the pointer until a click (G)."""
        placed = self._placed(bone_id)
        if placed is None:
            return
        self._start_modal("grab", placed)
        moving = {bone_id, *placed.skeleton.descendants(bone_id)}
        self._tips = [
            (p.tip, p.bone.id, p.skeleton.id)
            for p in placed_bones(self.session)
            if p.bone.id not in moving
        ]
        self._snapper = Snapper(self.session)

    def start_rotate(self, bone_id: str, around: str) -> None:
        """Turn the bone around its ``"origin"`` or ``"tip"`` with the pointer (R)."""
        placed = self._placed(bone_id)
        if placed is None:
            return
        self._start_modal("rotate", placed)
        self._pivot = placed.origin if around == "origin" else placed.tip

    def start_scale(self, bone_id: str) -> None:
        """Change the bone's length with the pointer's distance from its head (S)."""
        placed = self._placed(bone_id)
        if placed is not None:
            self._start_modal("scale", placed)

    def extrude(self, bone_id: str) -> None:
        """A new bone from the tip, whose own tip follows the pointer (E)."""
        found = find_bone(self.session.document, bone_id)
        if found is None:
            return
        edited, new = extruded(found[0], bone_id)
        self._replace_skeleton(edited, "Extrude bone")
        placed = self._placed(new.id)
        assert placed is not None
        self._start_modal("aim", placed)
        self._edited = True
        self._modal_reselect = bone_id

    def duplicate(self, bone_id: str) -> None:
        """A copy of the bone and its children, moved with the pointer (Shift+D)."""
        found = find_bone(self.session.document, bone_id)
        if found is None:
            return
        edited, new = duplicated(found[0], bone_id)
        self._replace_skeleton(edited, "Duplicate bone")
        self.start_grab(new.id)
        self._edited = True
        self._modal_reselect = bone_id

    def switch_direction(self, bone_id: str) -> None:
        """Swap the bone's head and tail (Alt+F)."""
        found = find_bone(self.session.document, bone_id)
        if found is not None:
            self._edit_now(lambda: flipped(found[0], bone_id), "Switch direction")

    def subdivide(self, bone_id: str) -> None:
        found = find_bone(self.session.document, bone_id)
        if found is not None:
            self._edit_now(lambda: subdivided(found[0], bone_id), "Subdivide bone")

    def symmetrize(self, bone_id: str) -> None:
        found = find_bone(self.session.document, bone_id)
        if found is not None:
            self._edit_now(lambda: symmetrized(found[0], bone_id), "Symmetrize")

    def _edit_now(self, make: Callable[[], Skeleton], label: str) -> None:
        try:
            edited = make()
        except SkeletonError as exc:
            self.ctx.set_status(str(exc))
            return
        doc = self.session.document
        skeletons = [edited if s.id == edited.id else s for s in doc.skeletons]
        self.ctx.execute(set_skeletons(doc, skeletons, label))
        self.ctx.request_redraw()

    def _rotate_items(self, bone_id: str) -> list[MenuItem]:
        return [
            MenuItem(tr("Rotate around Head"), lambda: self.start_rotate(bone_id, "origin")),
            MenuItem(tr("Rotate around Tail"), lambda: self.start_rotate(bone_id, "tip")),
        ]

    def _modal_move(self, event: PointerEvent) -> None:
        self._modal_at = event.pos
        self._modal_pixel = event.pixel_size
        self._modal_shift = event.modifiers.shift
        self._modal_apply()

    def _modal_apply(self) -> None:
        doc = self.session.document
        found = find_bone(doc, self._modal_bone) if self._modal_bone else None
        if found is None:
            return
        skeleton, bone = found
        if self._modal in ("scale", "aim"):
            self._apply_length(skeleton, bone)
            self._edited = True
            self.ctx.request_redraw()
            return
        angle = self._modal_angle
        typed = self._input.value()
        if self._modal == "grab":
            delta = self._input.move(self._modal_at - self._modal_pointer)
            moved = self._modal_origin + delta
            if typed is None and self._input.axis is None:
                origin = self._grab_target(moved, skeleton.id, self._modal_pixel)
            else:  # exact: no snapping
                origin, self._attach_to, self._snap = moved, None, None
        else:
            p = self._pivot
            turn = _angle(p, self._modal_at, False) - _angle(p, self._modal_pointer, False)
            angle = self._modal_angle + (turn if typed is None else typed)
            if typed is None and self._modal_shift:
                angle = round(angle / SNAP_DEGREES) * SNAP_DEGREES
            around = (
                Transform.translate(p.x, p.y)
                @ Transform.rotate(angle - self._modal_angle)
                @ Transform.translate(-p.x, -p.y)
            )
            origin = around.map(self._modal_origin)
        bind = local_bind(self._parent_world(bone.parent), origin, angle)
        label = "Move bone" if self._modal == "grab" else "Rotate bone"
        self.ctx.execute(set_bone(doc, replace(bone, bind=bind), label, MERGE_KEY))
        self._edited = True
        self.ctx.request_redraw()

    def _apply_length(self, skeleton: Skeleton, bone: Bone) -> None:
        """S: length by the pointer's distance from the head, or a typed factor. E: the tip
        goes with the pointer, or a typed length along the bone."""
        head, typed = self._modal_origin, self._input.value()
        if self._modal == "scale":
            start = head.distance_to(self._modal_pointer) or 1.0
            factor = typed if typed is not None else head.distance_to(self._modal_at) / start
            edited = with_length(skeleton, bone.id, self._modal_length * abs(factor))
            self._replace_skeleton(edited, "Bone length")
            return
        length = typed if typed is not None else head.distance_to(self._modal_at)
        angle = self._modal_angle
        if typed is None and length > 1e-6:
            angle = _angle(head, self._modal_at, self._modal_shift)
        edited = with_length(skeleton, bone.id, abs(length))
        bind = local_bind(self._parent_world(bone.parent), head, angle)
        edited = edited.with_bone(replace(edited.get_bone(bone.id), bind=bind))
        self._replace_skeleton(edited, "Extrude bone")

    def _grab_target(self, origin: Point, skeleton_id: str, pixel_size: float) -> Point:
        """Where the grabbed origin goes: the nearest other bone's tip within
        the snap distance (remembered for attaching), else the usual snapping."""
        self._attach_to = None
        self._snap = None
        settings = self.session.settings.snap
        if not settings.enabled:
            return origin
        tolerance = settings.tolerance_px * pixel_size
        near = [(t.distance_to(origin), t, b, s) for t, b, s in self._tips]
        near = [n for n in near if n[0] <= tolerance]
        if near:
            distance, tip, bone_id, owner = min(near, key=lambda n: n[0])
            self._snap = SnapResult(tip, SnapKind.BONE_TIP, distance)
            # Only bones of the same skeleton can become its parent.
            self._attach_to = bone_id if owner == skeleton_id else None
            return tip
        if self._snapper is not None:
            self._snap = self._snapper.snap_point(origin, pixel_size)
        return self._snap.point if self._snap is not None else origin

    def confirm_modal(self) -> None:
        bone_id, parent_id = self._modal_bone, self._attach_to
        if self._modal == "grab" and bone_id is not None and parent_id is not None:
            try:
                cmd = connect_bone(self.session.document, bone_id, parent_id, MERGE_KEY)
                self.ctx.execute(cmd)
            except SkeletonError as exc:
                self.ctx.set_status(str(exc))
        self._end_modal()

    def cancel_modal(self) -> None:
        if self._edited:
            self.session.history.end_merge()
            self.session.history.undo()
            if self._modal_reselect is not None:  # the new bone is gone
                self.session.rig.select_bone(self._modal_reselect)
        self._end_modal()

    def _end_modal(self) -> None:
        self._modal = ""
        self._modal_bone = None
        self._modal_reselect = None
        self._attach_to = None
        self._tips = []
        self.ctx.set_status(STATUS)
        self._finish()

    # --- right click --------------------------------------------------------------

    def context_click(self, event: PointerEvent) -> None:
        self._pointer = event.pos
        if self._modal:
            self.cancel_modal()
            return
        hit = bone_at(self.session, event.pos, event.pixel_size)
        if hit is None:
            return
        self.session.rig.select_bone(hit.placed.bone.id)
        self.ctx.request_redraw()
        self.ctx.show_menu(self.bone_menu(hit.placed.bone.id))

    def bone_menu(self, bone_id: str) -> list[MenuItem]:
        """Right-click menu of a bone."""
        found = find_bone(self.session.document, bone_id)
        if found is None:
            return []
        skeleton, bone = found
        parent = skeleton.bone(bone.parent) if bone.parent else None
        connected = parent is not None and is_connected(bone, parent)
        family = skeleton.descendants(bone_id) | {bone_id}

        def reparent(parent_id: str | None) -> Callable[[], None]:
            return lambda: self._run(
                lambda: reparent_bone(self.session.document, bone_id, parent_id)
            )

        parents = tuple(
            MenuItem(b.name or b.id, reparent(b.id), checked=b.id == bone.parent)
            for b in skeleton.bones
            if b.id not in family
        )
        return [
            MenuItem(tr("Clear Parent"), reparent(None), enabled=parent is not None),
            MenuItem(
                tr("Connect to Parent"),
                lambda: self._run(lambda: connect_bone(self.session.document, bone_id)),
                enabled=parent is not None and not connected,
            ),
            MenuItem(tr("Set Parent"), children=parents, enabled=bool(parents)),
            SEPARATOR,
            MenuItem(tr("Move (G)"), lambda: self.start_grab(bone_id)),
            MenuItem(tr("Rotate (R)"), children=tuple(self._rotate_items(bone_id))),
            MenuItem(tr("Length (S)"), lambda: self.start_scale(bone_id)),
            SEPARATOR,
            MenuItem(tr("Extrude (E)"), lambda: self.extrude(bone_id)),
            MenuItem(tr("Duplicate (Shift+D)"), lambda: self.duplicate(bone_id)),
            MenuItem(tr("Subdivide"), lambda: self.subdivide(bone_id)),
            MenuItem(tr("Switch Direction (Alt+F)"), lambda: self.switch_direction(bone_id)),
            MenuItem(tr("Symmetrize (.L / .R)"), lambda: self.symmetrize(bone_id)),
            SEPARATOR,
            MenuItem(tr("Rename…"), lambda: self.rename(bone_id)),
            MenuItem(tr("Delete Bone"), self.delete_selected),
        ]

    def _run(self, make: Callable[[], Command]) -> None:
        try:
            self.ctx.execute(make())
        except SkeletonError as exc:
            self.ctx.set_status(str(exc))
        self.ctx.request_redraw()

    def rename(self, bone_id: str) -> None:
        found = find_bone(self.session.document, bone_id)
        if found is None:
            return
        bone = found[1]
        name = self.ctx.ask_text(tr("Rename bone"), tr("Name:"), bone.name)
        if name is not None and name.strip():
            renamed = replace(bone, name=name.strip())
            self.ctx.execute(set_bone(self.session.document, renamed, "Rename bone"))
