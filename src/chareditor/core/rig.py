"""Skeletons and animations applied to the drawing.

The art always stays in the bind pose. In pose mode a bound node (and with it
its subtree) is drawn with the delta of its bone (see ``skeleton/binding.py``),
and the active animation may show or hide nodes, switch the child of switch
groups and change opacity / flat colours at the current frame. A ``Display``
holds all of it, and the canvas, rendering, SVG export and posed hit testing
draw with it.

Which pose is shown: with an active animation, the animation's pose at the
current frame (plus bones moved but not keyed yet, when auto-key is off);
without one, each skeleton's free ``pose``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace

from chareditor.core.animation import Animation, KeyframeLocks
from chareditor.core.document import Document, Node
from chareditor.core.elements import Element
from chareditor.core.events import Signal
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import Transform
from chareditor.core.mesh import AnyMesh
from chareditor.core.skeleton import SMOOTH, Bone, BoneTransform, Pose, Skeleton
from chareditor.core.skeleton.skinning import deform, rest_skin
from chareditor.core.style import Color, Style


def node_deltas(doc: Document) -> dict[str, Transform]:
    """Pose delta of every bound node, over all skeletons (their free poses)."""
    result: dict[str, Transform] = {}
    for skeleton in doc.skeletons:
        result |= skeleton.node_deltas()
    return result


def skinned_outlines(
    doc: Document, skeletons: Iterable[Skeleton], meshes: Mapping[str, AnyMesh] | None = None
) -> dict[str, PathData]:
    """Outline of every smoothly bound element as ``skeletons`` pose it, in the element's
    local coordinates: the mesh shapes it first, then the bones carry it. Skeletons at
    rest bend nothing."""
    result: dict[str, PathData] = {}
    for skeleton in skeletons:
        bindings = [b for b in skeleton.bindings if b.kind == SMOOTH]
        if not bindings or skeleton.pose.is_rest():
            continue
        rest, deltas = skeleton.world_transforms(False), skeleton.bone_deltas()
        for binding in bindings:
            node = doc.find(binding.node_id)
            if node is None:
                continue
            bones = [
                bone
                for bone in skeleton.bones
                if bone.id in deltas and (not binding.bones or bone.id in binding.bones)
            ]
            if not bones:
                continue
            capsules = tuple((rest[b.id].map((0.0, 0.0)), b.tip(rest[b.id])) for b in bones)
            moves = [deltas[b.id] for b in bones]
            for element in node.walk():
                if not isinstance(element, Element):
                    continue
                world = element.world_transform()
                if abs(world.determinant()) < 1e-12:
                    continue
                outline = element.shown_outline(meshes).transformed(world)
                if not outline.is_empty():
                    bent = deform(rest_skin(outline, capsules), moves)
                    result[element.id] = bent.transformed(world.inverted())
    return result


def delta_for(node: Node, deltas: Mapping[str, Transform]) -> Transform | None:
    """Delta that moves ``node``: its own or that of its nearest bound ancestor."""
    if node.id in deltas:
        return deltas[node.id]
    for ancestor in node.ancestors():
        if ancestor.id in deltas:
            return deltas[ancestor.id]
    return None


def display_world(node: Node, deltas: Mapping[str, Transform]) -> Transform:
    """World transform as drawn (posed when ``deltas`` come from a pose)."""
    delta = delta_for(node, deltas)
    world = node.world_transform()
    return delta @ world if delta is not None else world


@dataclass(frozen=True)
class Display:
    """What is shown instead of the stored art: pose deltas of bound nodes
    and visibility / switch / property overrides from the animation."""

    deltas: Mapping[str, Transform] = field(default_factory=dict)
    visibility: Mapping[str, bool] = field(default_factory=dict)
    # Switch group id -> active child id.
    switches: Mapping[str, str] = field(default_factory=dict)
    # Animated opacity (an element's own; a multiplier on groups) and flat
    # fill / stroke colours, by node id.
    opacity: Mapping[str, float] = field(default_factory=dict)
    fills: Mapping[str, Color] = field(default_factory=dict)
    strokes: Mapping[str, Color] = field(default_factory=dict)
    # Bent outlines of smoothly bound elements, in their local coordinates. Keeping them
    # local leaves the transform, stroke and colours of the element working as usual.
    deformed: Mapping[str, PathData] = field(default_factory=dict)
    # Meshes as an animation shows them, by node id.
    meshes: Mapping[str, AnyMesh] = field(default_factory=dict)

    def is_rest(self) -> bool:
        return not (
            self.deltas or self.visibility or self.switches
            or self.opacity or self.fills or self.strokes or self.deformed
        )  # fmt: skip

    def style(self, element: Element, inherited: bool = True) -> Style:
        """The element's style as displayed (animated opacity and colours);
        ``inherited`` False leaves out the opacity animated on its groups."""
        style = element.style
        if not (self.opacity or self.fills or self.strokes):
            return style
        changes: dict[str, object] = {}
        opacity = self.opacity.get(element.id, style.opacity)
        for ancestor in element.ancestors() if inherited else ():
            opacity *= self.opacity.get(ancestor.id, 1.0)
        if opacity != style.opacity:
            changes["opacity"] = opacity
        if element.id in self.fills:
            changes["fill"] = self.fills[element.id]
        if element.id in self.strokes:
            changes["stroke"] = self.strokes[element.id]
        return replace(style, **changes) if changes else style  # type: ignore[arg-type]

    def world(self, node: Node) -> Transform:
        return display_world(node, self.deltas)

    def shown(self, node: Node) -> bool:
        """The node's own visibility as displayed."""
        if not self.visibility.get(node.id, node.visible):
            return False
        parent = node.parent
        return node.is_switched_on(self.switches.get(parent.id) if parent is not None else None)

    def visible(self, node: Node) -> bool:
        """Effective visibility (the node and its ancestors) as displayed."""
        return self.shown(node) and all(self.shown(a) for a in node.ancestors())


REST = Display()


def outside_of(doc: Document, ids: Iterable[str]) -> frozenset[str]:
    """Every node that is neither one of ``ids``, nor inside one, nor around one."""
    keep: set[str] = set()
    for node_id in ids:
        node = doc.find(node_id)
        if node is not None:
            keep.update(n.id for n in node.walk())
            keep.update(a.id for a in node.ancestors())
    return frozenset(n.id for n in doc.walk() if n.id not in keep)


def isolated(doc: Document, display: Display, ids: Iterable[str]) -> Display:
    """``display`` with everything but ``ids`` hidden (Inkscape's "hide all except selected")."""
    hidden = dict.fromkeys(outside_of(doc, ids), False)
    return replace(display, visibility={**display.visibility, **hidden})


def find_skeleton(doc: Document, skeleton_id: str) -> Skeleton | None:
    return next((s for s in doc.skeletons if s.id == skeleton_id), None)


def find_bone(doc: Document, bone_id: str) -> tuple[Skeleton, Bone] | None:
    for skeleton in doc.skeletons:
        bone = skeleton.bone(bone_id)
        if bone is not None:
            return skeleton, bone
    return None


def binding_of(doc: Document, node_id: str) -> tuple[Skeleton, str] | None:
    """Skeleton and bone id that ``node_id`` is bound to."""
    for skeleton in doc.skeletons:
        binding = skeleton.binding_for(node_id)
        if binding is not None:
            return skeleton, binding.bone_id
    return None


def find_animation(doc: Document, animation_id: str | None) -> Animation | None:
    if animation_id is None:
        return None
    return next((a for a in doc.animations if a.id == animation_id), None)


def animation_display(doc: Document, animation: Animation, frame: float) -> Display:
    """What ``animation`` shows at ``frame`` (export and playback without
    editor state)."""
    skeletons = [s.with_pose(animation.pose_for(s, frame)) for s in doc.skeletons]
    return _animated(doc, skeletons, animation, frame)


def posed_display(
    doc: Document,
    skeletons: Iterable[Skeleton] | None = None,
    meshes: Mapping[str, AnyMesh] | None = None,
) -> Display:
    """The art as ``skeletons`` (default: the document's) pose it and ``meshes`` bend it."""
    shown = list(doc.skeletons if skeletons is None else skeletons)
    deltas: dict[str, Transform] = {}
    for skeleton in shown:
        deltas |= skeleton.node_deltas()
    overrides = dict(meshes or {})
    deformed: dict[str, PathData] = {}
    for node_id in overrides:
        node = doc.find(node_id)
        for element in node.walk() if node is not None else ():
            if isinstance(element, Element):
                deformed[element.id] = element.shown_outline(overrides)
    deformed |= skinned_outlines(doc, shown, overrides)
    return Display(deltas, deformed=deformed, meshes=overrides)


def animated_meshes(doc: Document, animation: Animation, frame: float) -> dict[str, AnyMesh]:
    """The meshes as ``animation`` shows them at ``frame``."""
    result: dict[str, AnyMesh] = {}
    for node_id, offsets in animation.mesh_at(frame).items():
        mesh = getattr(doc.find(node_id), "mesh", None)
        if mesh is not None and len(mesh.offsets) == len(offsets):
            result[node_id] = replace(mesh, offsets=offsets)
    return result


def _animated(
    doc: Document, skeletons: list[Skeleton], animation: Animation, frame: float
) -> Display:
    """``skeletons`` posing the art, plus what ``animation`` shows at ``frame``."""
    posed = posed_display(doc, skeletons, animated_meshes(doc, animation, frame))
    opacity = {n: float(v) for n, v in animation.property_at("opacity", frame).items()
               if not isinstance(v, Color)}  # fmt: skip
    fills = {n: v for n, v in animation.property_at("fill", frame).items() if isinstance(v, Color)}
    strokes = {
        n: v for n, v in animation.property_at("stroke", frame).items() if isinstance(v, Color)
    }
    return Display(
        posed.deltas,
        animation.visibility_at(frame),
        animation.switch_at(frame),
        opacity,
        fills,
        strokes,
        posed.deformed,
        posed.meshes,
    )


class RigState:
    """Editor state of skeletons and animations (not saved, not undoable):
    edit or pose mode, bone visibility, selected bone, active animation,
    current frame, auto-key, keyframe locks and the bones moved but not keyed
    yet."""

    def __init__(self) -> None:
        self.changed: Signal[None] = Signal()
        self.pose_mode = False
        self.show_bones = True
        self.selected_bone_id: str | None = None
        self.active_animation_id: str | None = None
        self.frame = 0
        self.auto_key = True
        self.playing = False  # the UI advances the frame while True
        # Bone offsets changed with auto-key off; keyed with K, lost on frame change.
        self.pending: dict[str, BoneTransform] = {}
        # Keying between keyframes keeps what the neighbouring ones show (Synfig).
        self.keyframe_locks = KeyframeLocks(past=True, future=True)

    def set_pose_mode(self, on: bool) -> None:
        if on != self.pose_mode:
            self.pose_mode = on
            self.changed.emit(None)

    def set_show_bones(self, on: bool) -> None:
        if on != self.show_bones:
            self.show_bones = on
            self.changed.emit(None)

    def select_bone(self, bone_id: str | None) -> None:
        if bone_id != self.selected_bone_id:
            self.selected_bone_id = bone_id
            self.changed.emit(None)

    def set_animation(self, animation_id: str | None) -> None:
        if animation_id != self.active_animation_id:
            self.active_animation_id = animation_id
            self.frame = 0
            self.pending = {}
            self.changed.emit(None)

    def set_frame(self, frame: int, doc: Document | None = None) -> None:
        """Go to ``frame`` (clamped to the active animation when ``doc`` is given)."""
        animation = find_animation(doc, self.active_animation_id) if doc is not None else None
        if animation is not None:
            frame = min(max(frame, 0), animation.length - 1)
        frame = max(frame, 0)
        if frame != self.frame:
            self.frame = frame
            self.pending = {}
            self.changed.emit(None)

    def set_playing(self, on: bool) -> None:
        if on != self.playing:
            self.playing = on
            self.changed.emit(None)

    def step(self, doc: Document, delta: int) -> None:
        """Move ``delta`` frames; with looping animations it wraps around."""
        animation = self.animation(doc)
        if animation is None:
            return
        frame = self.frame + delta
        if animation.loop:
            frame %= animation.length
        self.set_frame(frame, doc)

    def set_auto_key(self, on: bool) -> None:
        if on != self.auto_key:
            self.auto_key = on
            self.changed.emit(None)

    def set_keyframe_locks(self, locks: KeyframeLocks) -> None:
        if locks != self.keyframe_locks:
            self.keyframe_locks = locks
            self.changed.emit(None)

    def set_pending(self, bone_id: str, offset: BoneTransform) -> None:
        self.pending[bone_id] = offset
        self.changed.emit(None)

    def clear_pending(self) -> None:
        if self.pending:
            self.pending = {}
            self.changed.emit(None)

    def reset(self) -> None:
        """New document: back to edit mode, nothing selected or active."""
        self.pose_mode = False
        self.selected_bone_id = None
        self.active_animation_id = None
        self.frame = 0
        self.pending = {}
        self.playing = False
        self.changed.emit(None)

    # --- what is shown --------------------------------------------------------------

    def animation(self, doc: Document) -> Animation | None:
        return find_animation(doc, self.active_animation_id)

    def displayed_pose(self, doc: Document, skeleton: Skeleton) -> Pose:
        animation = self.animation(doc)
        if animation is None:
            return skeleton.pose
        pose = animation.pose_for(skeleton, self.frame)
        for bone_id, offset in self.pending.items():
            if skeleton.bone(bone_id) is not None:
                pose = pose.with_offset(bone_id, offset)
        return pose

    def displayed(self, doc: Document, skeleton: Skeleton) -> Skeleton:
        """``skeleton`` with the pose that is shown in pose mode."""
        return skeleton.with_pose(self.displayed_pose(doc, skeleton))

    def display(self, doc: Document) -> Display:
        """What to draw: the rest pose in edit mode, else the shown pose and
        the animation's visibility at the current frame."""
        if not self.pose_mode:
            return REST
        skeletons = [self.displayed(doc, s) for s in doc.skeletons]
        animation = self.animation(doc)
        if animation is None:
            return posed_display(doc, skeletons)
        return _animated(doc, skeletons, animation, self.frame)
