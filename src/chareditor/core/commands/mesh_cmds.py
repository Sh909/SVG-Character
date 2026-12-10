"""Mesh commands: create, move points, change the grid, place points, key, apply and remove."""

from __future__ import annotations

from dataclasses import replace

from chareditor.core.animation import DEFAULT_INTERPOLATION as INTERPOLATION
from chareditor.core.animation import Animation, KeyframeLocks, MeshKey
from chareditor.core.commands.animation_cmds import NO_LOCKS, locked, update_animation
from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import InsertNode, RemoveNode, SetProperties
from chareditor.core.document import Document, Group, Node
from chareditor.core.elements import Element, Path
from chareditor.core.geometry.boolean import DEFAULT_BACKEND, BooleanOp
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.i18n import tr
from chareditor.core.mesh import (
    DEFAULT_COLS,
    DEFAULT_POINTS,
    DEFAULT_ROWS,
    MAX_POINTS,
    AnyMesh,
    Mesh,
    PointMesh,
    contour_samples,
)
from chareditor.core.style import LinearGradient, RadialGradient


class MeshError(ValueError):
    """The mesh cannot be made or changed (message for the user)."""


def _meshable(doc: Document, node_id: str) -> Element | Group:
    node = doc.find(node_id)
    if not isinstance(node, Element | Group):
        raise MeshError(tr("Only objects and groups can have a mesh"))
    return node


def rest_box(node: Element | Group) -> BBox | None:
    """What the node covers at rest, in its local coordinates, leaving out meshes."""
    if isinstance(node, Element):
        return node.outline().bbox()
    box: BBox | None = None
    to_local = node.world_transform()
    if abs(to_local.determinant()) < 1e-12:
        return None
    inverse = to_local.inverted()
    for child in node.walk():
        if isinstance(child, Element):
            part = child.outline().transformed(inverse @ child.world_transform()).bbox()
            if part is not None:
                box = part if box is None else box.united(part)
    return box


def create_mesh(
    doc: Document, node_id: str, rows: int = DEFAULT_ROWS, cols: int = DEFAULT_COLS
) -> SetProperties:
    node = _meshable(doc, node_id)
    if isinstance(node.mesh, PointMesh):
        raise MeshError(tr("The object has a contour mesh: remove it first to use a grid"))
    box = rest_box(node)
    if box is None:
        raise MeshError(tr("The object is empty: there is nothing to deform"))
    return SetProperties(node.id, {"mesh": Mesh.create(box, rows, cols)}, "Create mesh")


def _point_mesh(node: Element | Group) -> PointMesh:
    """The node's contour mesh, or a new one."""
    if node.mesh is None:
        return PointMesh()
    if not isinstance(node.mesh, PointMesh):
        raise MeshError(tr("The object has a grid mesh: remove it first to place points"))
    return node.mesh


def _with_rest(
    doc: Document, node: Element | Group, rest: tuple[Point, ...], label: str
) -> Command:
    """The contour mesh with other points, keeping the shape it shows at rest and in every
    animation key as far as those points allow."""
    mesh = _point_mesh(node)
    animations = []
    for animation in doc.animations:
        keys = animation.mesh_tracks.get(node.id)
        if keys:
            tracks = dict(animation.mesh_tracks)
            tracks[node.id] = tuple(
                replace(k, offsets=replace(mesh, offsets=k.offsets).with_rest(rest).offsets)
                for k in keys
            )
            animation = replace(animation, mesh_tracks=tracks)
        animations.append(animation)
    return CompoundCommand(
        [
            SetProperties(node.id, {"mesh": mesh.with_rest(rest)}, label),
            SetProperties(doc.id, {"animations": animations}, label),
        ],
        label,
    )


def add_mesh_point(doc: Document, node_id: str, rest: Point) -> Command:
    """One more point, at ``rest`` in the mesh's space. The shape does not change."""
    node = _meshable(doc, node_id)
    points = _point_mesh(node).rest
    if len(points) >= MAX_POINTS:
        raise MeshError(tr("A contour mesh can have up to {0} points").format(MAX_POINTS))
    if any(p.distance_to(rest) < 1e-6 for p in points):
        raise MeshError(tr("There is a point there already"))
    return _with_rest(doc, node, (*points, rest), "Add mesh point")


def remove_mesh_points(doc: Document, node_id: str, indexes: set[int]) -> Command:
    """Take points out of a contour mesh; the shape relaxes where they held it."""
    node = _meshable(doc, node_id)
    points = _point_mesh(node).rest
    kept = tuple(p for i, p in enumerate(points) if i not in indexes)
    return _with_rest(doc, node, kept, "Remove mesh points")


def _outer_outline(node: Element | Group, to_mesh: Transform) -> PathData:
    """The art at rest in the mesh's space, with the closed shapes of a group joined."""
    if isinstance(node, Element):
        return node.outline().transformed(to_mesh)
    to_local = node.world_transform().inverted()
    joined = PathData()
    open_parts: list = []
    for child in node.walk():
        if not isinstance(child, Element):
            continue
        part = child.outline().transformed(to_mesh @ to_local @ child.world_transform())
        closed = PathData(tuple(s for s in part.subpaths if s.closed))
        open_parts += [s for s in part.subpaths if not s.closed]
        if not closed.is_empty():
            joined = (
                closed
                if joined.is_empty()
                else DEFAULT_BACKEND.apply(BooleanOp.UNION, joined, closed)
            )
    return PathData((*joined.subpaths, *open_parts))


def contour_mesh(doc: Document, node_id: str, count: int = DEFAULT_POINTS) -> Command:
    """Points along the contour of the art, corners first, in place of any there are."""
    node = _meshable(doc, node_id)
    mesh = _point_mesh(node)
    if (
        abs(mesh.transform.determinant()) < 1e-12
        or abs(node.world_transform().determinant()) < 1e-12
    ):
        raise MeshError(tr("The object has no size: there is nothing to deform"))
    outline = _outer_outline(node, mesh.transform.inverted())
    rest = tuple(contour_samples(outline, max(1, min(MAX_POINTS, count))))
    if not rest:
        raise MeshError(tr("The object is empty: there is nothing to deform"))
    return _with_rest(doc, node, rest, "Mesh points on the contour")


def set_mesh_offsets(
    doc: Document, node_id: str, offsets: tuple[Point, ...], merge_key: str | None = None
) -> SetProperties:
    """Move the mesh's points at rest (not keyed): a lasting deformation."""
    node = _meshable(doc, node_id)
    if node.mesh is None:
        raise MeshError(tr("The object has no mesh"))
    mesh = replace(node.mesh, offsets=offsets)
    return SetProperties(node.id, {"mesh": mesh}, "Move mesh points", merge_key)


def _without_track(animation: Animation, node_id: str) -> Animation:
    tracks = {k: v for k, v in animation.mesh_tracks.items() if k != node_id}
    return replace(animation, mesh_tracks=tracks)


def resize_mesh(doc: Document, node_id: str, rows: int, cols: int) -> Command:
    """A different grid with the same deformation, also in the animation keys."""
    node = _meshable(doc, node_id)
    mesh = node.mesh
    if not isinstance(mesh, Mesh):
        raise MeshError(tr("The object has no grid mesh"))
    new = mesh.resampled(rows, cols)

    def resampled_key(key: MeshKey) -> MeshKey:
        keyed = replace(mesh, offsets=key.offsets).resampled(rows, cols)
        return replace(key, offsets=keyed.offsets)

    animations = []
    for animation in doc.animations:
        keys = animation.mesh_tracks.get(node_id)
        if keys:
            tracks = dict(animation.mesh_tracks)
            tracks[node_id] = tuple(resampled_key(k) for k in keys)
            animation = replace(animation, mesh_tracks=tracks)
        animations.append(animation)
    cmds: list[Command] = [
        SetProperties(node.id, {"mesh": new}, "Change mesh grid"),
        SetProperties(doc.id, {"animations": animations}, "Change mesh grid"),
    ]
    return CompoundCommand(cmds, "Change mesh grid")


def remove_mesh(doc: Document, node_id: str) -> Command:
    """Back to the art as drawn; the mesh's animation keys go too."""
    node = _meshable(doc, node_id)
    animations = [_without_track(a, node_id) for a in doc.animations]
    cmds: list[Command] = [
        SetProperties(node.id, {"mesh": None}, "Remove mesh"),
        SetProperties(doc.id, {"animations": animations}, "Remove mesh"),
    ]
    return CompoundCommand(cmds, "Remove mesh")


def _baked(element: Element, top: Node) -> Path:
    """``element`` as a path with the meshes from it up to ``top`` folded in."""
    return Path(
        id=element.id,
        name=element.name,
        transform=element.transform,
        visible=element.visible,
        locked=element.locked,
        style=element.style,
        clip=element.clip,
        mask=element.mask,
        pivot=element.pivot,
        data=element.shown_outline(upto=top),
    )


def _has_gradient(node: Node) -> bool:
    return any(
        isinstance(paint, LinearGradient | RadialGradient)
        for element in node.walk()
        if isinstance(element, Element)
        for paint in (element.style.fill, element.style.stroke)
    )


def apply_mesh(doc: Document, node_id: str) -> Command:
    """Fold the deformation into the art for good: shapes become paths. The mesh and its
    animation keys go, so an animated mesh keeps only its resting deformation."""
    node = _meshable(doc, node_id)
    if node.mesh is None:
        raise MeshError(tr("The object has no mesh"))
    if not node.mesh.is_rest() and _has_gradient(node):
        raise MeshError(
            tr(
                "A path cannot hold a bent gradient: keep the mesh, it exports as shown, "
                "or remove the gradient to apply it"
            )
        )
    label = "Apply mesh"
    cmds: list[Command] = []
    for element in node.walk():
        if isinstance(element, Element) and element.parent is not None:
            index = element.parent.index_of(element)
            parent_id = element.parent.id
            cmds.append(RemoveNode(element.id, label))
            cmds.append(InsertNode(parent_id, index, _baked(element, node), label))
    if isinstance(node, Group):
        cmds.append(SetProperties(node.id, {"mesh": None}, label))
    animations = [_without_track(a, node_id) for a in doc.animations]
    cmds.append(SetProperties(doc.id, {"animations": animations}, label))
    return CompoundCommand(cmds, label)


def key_mesh(
    doc: Document,
    animation_id: str,
    node_id: str,
    offsets: tuple[Point, ...],
    frame: int,
    merge_key: str | None = None,
    locks: KeyframeLocks = NO_LOCKS,
) -> Command:
    """Key the mesh's points at ``frame``; a key already there keeps its interpolation."""

    def edit(a: Animation) -> Animation:
        old = next((k for k in a.mesh_tracks.get(node_id, ()) if k.frame == frame), None)
        key = replace(old, offsets=offsets) if old else MeshKey(frame, offsets, INTERPOLATION)
        return locked(doc, a, "mesh", node_id, frame, locks).with_key("mesh", node_id, key)

    return update_animation(doc, animation_id, edit, "Key mesh", merge_key)


def to_grid(world: Transform, mesh: AnyMesh) -> Transform:
    """From the page to grid space, for a node whose world transform is ``world``."""
    return (world @ mesh.transform).inverted()
