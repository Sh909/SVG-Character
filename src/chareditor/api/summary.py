"""Compact JSON descriptions of a document for an AI to read."""

from __future__ import annotations

from typing import Any

from chareditor.api.base import rounded, rounded_point
from chareditor.core.animation import TRACK_FIELDS, Animation, BoneKey, MeshKey, PropertyKey
from chareditor.core.document import Container, Document, Group, Node
from chareditor.core.elements import (
    Element,
    Ellipse,
    Path,
    Polygon,
    Rect,
    Spiral,
    Star,
    Text,
    node_bbox,
)
from chareditor.core.mesh import PointMesh
from chareditor.core.rig import binding_of
from chareditor.core.skeleton import REST_OFFSET, SMOOTH, BoneTransform, Skeleton
from chareditor.core.style import Color, Paint, paint_to_data
from chareditor.core.svg.path_data import format_path_data

# Editable geometry of each element type (``Path`` and its ``d`` are special).
GEOMETRY_FIELDS: dict[type[Element], tuple[str, ...]] = {
    Rect: ("x", "y", "width", "height", "rx", "ry"),
    Ellipse: ("cx", "cy", "rx", "ry"),
    Star: ("cx", "cy", "radius", "corners", "inner_ratio", "angle", "is_star"),
    Spiral: ("cx", "cy", "radius", "revolutions", "expansion", "argument"),
    Polygon: ("points",),
    Path: ("d",),
    Text: ("x", "y", "text", "font_family", "font_size", "font_weight", "italic", "anchor",
           "line_height", "letter_spacing"),
}  # fmt: skip


def _bbox(node: Node) -> list[float] | None:
    box = node_bbox(node)
    if box is None:
        return None
    return [rounded(box.x), rounded(box.y), rounded(box.width), rounded(box.height)]


def _paint_summary(paint: Paint | None) -> str:
    if paint is None:
        return "none"
    return paint.to_hex() if isinstance(paint, Color) else "gradient"


def bone_name(doc: Document, node: Node) -> str | None:
    found = binding_of(doc, node.id)
    if found is None:
        return None
    bone = found[0].bone(found[1])
    return (bone.name or bone.id) if bone is not None else None


def _is_smooth(doc: Document, node: Node) -> bool:
    return any(
        b is not None and b.kind == SMOOTH for b in (s.binding_for(node.id) for s in doc.skeletons)
    )


def _node_summary(doc: Document, node: Node, full: bool) -> dict[str, Any]:
    data: dict[str, Any] = {"id": node.id, "type": node.TYPE, "name": node.name}
    box = _bbox(node)
    if box is not None:
        data["bbox"] = box
    if not node.visible:
        data["visible"] = False
    if node.locked:
        data["locked"] = True
    bone = bone_name(doc, node)
    if bone is not None:
        data["bone"] = bone
        if _is_smooth(doc, node):
            data["smooth"] = True
    if isinstance(node, Group) and node.switch:
        data["switch"] = True
        data["active"] = node.active_child_id()
    if isinstance(node, Element | Group) and node.mesh is not None:
        mesh = node.mesh
        data["mesh"] = (
            f"{len(mesh.rest)} points" if isinstance(mesh, PointMesh) else [mesh.rows, mesh.cols]
        )
    if full and isinstance(node, Element):
        data["fill"] = _paint_summary(node.style.fill)
        data["stroke"] = _paint_summary(node.style.stroke)
        if node.style.stroke is not None:
            data["stroke_width"] = rounded(node.style.stroke_width)
        if node.style.opacity != 1.0:
            data["opacity"] = rounded(node.style.opacity)
    if isinstance(node, Container):
        data["children"] = [_node_summary(doc, c, full) for c in node.children]
    return data


def _skeleton_summary(doc: Document, skeleton: Skeleton, full: bool) -> dict[str, Any]:
    worlds = skeleton.world_transforms(False)
    bones = []
    for bone in skeleton.bones:
        entry: dict[str, Any] = {"id": bone.id, "name": bone.name, "parent": bone.parent}
        if full:
            world = worlds.get(bone.id)
            if world is not None:
                entry["start"] = rounded_point(world.map((0.0, 0.0)))
                entry["end"] = rounded_point(bone.tip(world))
            # Deleting an object leaves its binding, for undo.
            entry["bound"] = [n for n in skeleton.bound_nodes(bone.id) if doc.find(n) is not None]
            offset = skeleton.pose.offset(bone.id)
            if offset != REST_OFFSET:
                entry["pose"] = offset_data(offset)
        bones.append(entry)
    return {"id": skeleton.id, "name": skeleton.name, "bones": bones}


def _animation_summary(animation: Animation) -> dict[str, Any]:
    return {
        "id": animation.id,
        "name": animation.name,
        "fps": animation.fps,
        "length": animation.length,
        "loop": animation.loop,
        "close_loop": animation.close_loop,
        "keyframes": [k.frame for k in animation.keyframes],
        "tracks": {
            kind: len(animation.tracks(kind)) for kind in TRACK_FIELDS if animation.tracks(kind)
        },
    }


def document_summary(doc: Document, detail: str = "full") -> dict[str, Any]:
    full = detail == "full"
    return {
        "page": [rounded(doc.width), rounded(doc.height)],
        "nodes": [_node_summary(doc, c, full) for c in doc.children],
        "skeletons": [_skeleton_summary(doc, s, full) for s in doc.skeletons],
        "animations": [_animation_summary(a) for a in doc.animations],
    }


def geometry_of(element: Element) -> dict[str, Any]:
    """The element's geometry in its local coordinates."""
    fields = GEOMETRY_FIELDS.get(type(element), ())
    data: dict[str, Any] = {}
    for name in fields:
        if name == "d":
            assert isinstance(element, Path)
            data["d"] = format_path_data(element.data, 3)
        elif name == "points":
            assert isinstance(element, Polygon)
            data["points"] = [rounded_point(p) for p in element.points]
        else:
            value = getattr(element, name)
            data[name] = rounded(value) if isinstance(value, float) else value
    return data


def node_details(doc: Document, node: Node) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": node.id,
        "type": node.TYPE,
        "name": node.name,
        "parent": node.parent.id if node.parent is not None else None,
        "visible": node.visible,
        "locked": node.locked,
        "bbox": _bbox(node),
        "transform": [rounded(v) for v in node.transform.to_list()],
        "bone": bone_name(doc, node),
        "smooth": _is_smooth(doc, node),
    }
    if isinstance(node, Container):
        data["children"] = [c.id for c in node.children]
    if isinstance(node, Group):
        data["switch"] = node.switch
        if node.switch:
            data["active"] = node.active_child_id()
    if isinstance(node, Element):
        data["geometry"] = geometry_of(node)
        style = node.style.to_dict()
        style["fill"] = paint_to_data(node.style.fill) or "none"
        style["stroke"] = paint_to_data(node.style.stroke) or "none"
        data["style"] = style
    if isinstance(node, Element | Group):
        if node.mesh is not None:
            world = node.world_transform()
            points = [rounded_point(world.map(p)) for p in node.mesh.points()]
            if isinstance(node.mesh, PointMesh):
                data["mesh"] = {"kind": "contour", "points": points}
            else:
                data["mesh"] = {
                    "rows": node.mesh.rows,
                    "cols": node.mesh.cols,
                    "points": points,
                }
        data["has_clip"] = node.clip is not None
        data["has_mask"] = node.mask is not None
        if node.pivot is not None:
            data["pivot"] = rounded_point(node.world_transform().map(node.pivot))
    return data


def offset_data(offset: BoneTransform) -> dict[str, float]:
    """An offset from the rest pose without the fields at rest (``BoneOffset``)."""
    rest = REST_OFFSET
    values = {
        "x": (offset.x, rest.x),
        "y": (offset.y, rest.y),
        "rotation": (offset.rotation, rest.rotation),
        "scale_x": (offset.scale_x, rest.scale_x),
        "scale_y": (offset.scale_y, rest.scale_y),
    }
    return {k: round(v, 3) + 0.0 for k, (v, r) in values.items() if abs(v - r) > 1e-9}


def key_data(key: Any) -> dict[str, Any]:
    """One animation key in the terms of the key tools."""
    data: dict[str, Any] = {"frame": key.frame}
    if isinstance(key, BoneKey):
        data["offset"] = offset_data(key.offset)
    elif isinstance(key, PropertyKey):
        value = key.value
        data["value"] = value.to_hex() if isinstance(value, Color) else round(value, 3)
    else:
        for name in ("visible", "child"):
            if hasattr(key, name):
                data[name] = getattr(key, name)
    if isinstance(key, MeshKey):
        data["offsets"] = [rounded_point(p) for p in key.offsets]
    if isinstance(key, BoneKey | PropertyKey | MeshKey):
        data["interpolation"] = key.interpolation.value
    return data
