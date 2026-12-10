"""Clip paths and masks (Object ▸ Clip / Mask).

An ``Element`` or ``Group`` can hold a ``clip`` and a ``mask``: a detached node
(element or group, not in the tree) in the owner's local coordinates, as SVG's
``clipPathUnits="userSpaceOnUse"``. Being local, they follow the owner when it
moves, which keeps clips working with bone animation later.

- Clip: only the part of the owner inside the clip's fill area is drawn
  (vector, exact). Hit testing and bounding boxes use the clipped area.
- Mask: the owner's opacity is multiplied by the mask's luminance times its
  alpha (SVG ``mask-type: luminance``): white shows, black hides.

The canvas draws one item per element, so an element applies its own clip and
mask and those of its groups. For masks on groups whose children overlap this
is an approximation (like group opacity, see ``docs/decisions.md``).
"""

from __future__ import annotations

from collections.abc import Iterator
from copy import deepcopy
from dataclasses import replace
from typing import Any

from chareditor.core.document import Container, Group, Node
from chareditor.core.elements import Element
from chareditor.core.geometry.boolean import BooleanOp, boolean, combine
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import Transform
from chareditor.core.ids import new_id

CLIP_FIELDS = ("clip", "mask")
_IDENTITY = Transform()


def has_clip_or_mask(node: Node) -> bool:
    return isinstance(node, Element | Group) and (node.clip is not None or node.mask is not None)


def all_nodes(node: Node) -> Iterator[Node]:
    """``node``, its subtree and the subtrees of every clip and mask in it."""
    for n in node.walk():
        yield n
        if isinstance(n, Element | Group):
            for holder in (n.clip, n.mask):
                if holder is not None:
                    yield from all_nodes(holder)


def clone_with_new_ids(node: Node) -> Node:
    """Deep copy of a detached node (clip or mask) whose ids are all fresh."""
    copy = deepcopy(node)
    for n in all_nodes(copy):
        n.id = new_id(n.TYPE)
    return copy


def attachments(node: Node, fresh_ids: bool = False) -> dict[str, Any]:
    """Clip, mask and pivot of ``node``, for a node that replaces it in the same
    local coordinates (object to path, path operations). ``fresh_ids`` copies
    the clip and mask for an extra piece, so no two objects share ids."""
    if not isinstance(node, Element | Group):
        return {}
    result: dict[str, Any] = {"pivot": node.pivot}
    for name in CLIP_FIELDS:
        holder = getattr(node, name)
        result[name] = clone_with_new_ids(holder) if holder is not None and fresh_ids else holder
    return result


def node_area(node: Node, to_owner: Transform = _IDENTITY) -> PathData:
    """Union of the fill outlines of ``node``'s visible elements, mapped by
    ``to_owner`` @ ``node.transform`` (strokes do not count, as in SVG clips)."""
    t = to_owner @ node.transform
    if not node.visible:
        return PathData()
    if isinstance(node, Element):
        area = node.outline().transformed(t)
        own = clip_area_of(node)
        return boolean(BooleanOp.INTERSECTION, area, own.transformed(t)) if own else area
    if isinstance(node, Container):
        parts = [node_area(c, t) for c in node.children]
        parts = [p for p in parts if not p.is_empty()]
        if len(parts) <= 1:
            return parts[0] if parts else PathData()
        return combine(BooleanOp.UNION, parts)
    return PathData()


def clip_area_of(node: Node) -> PathData | None:
    """``node``'s own clip region in its local coordinates (None without clip)."""
    if not isinstance(node, Element | Group) or node.clip is None:
        return None
    return node_area(node.clip)


def clip_area(element: Element) -> PathData | None:
    """Region the element may paint in, in its local coordinates: its clip
    intersected with the clips of its groups. None when nothing clips it."""
    to_local = element.world_transform().inverted()
    region = clip_area_of(element)
    for ancestor in element.ancestors():
        own = clip_area_of(ancestor)
        if own is None:
            continue
        mapped = own.transformed(to_local @ ancestor.world_transform())
        region = mapped if region is None else boolean(BooleanOp.INTERSECTION, region, mapped)
    return region


def masks_for(element: Element) -> list[tuple[Node, Transform]]:
    """Masks that apply to ``element`` (its own and its groups'), each with the
    transform from its owner's local coordinates to the element's."""
    result: list[tuple[Node, Transform]] = []
    if element.mask is not None:
        result.append((element.mask, Transform()))
    to_local = element.world_transform().inverted()
    for ancestor in element.ancestors():
        if isinstance(ancestor, Group) and ancestor.mask is not None:
            result.append((ancestor.mask, to_local @ ancestor.world_transform()))
    return result


def transform_properties(node: Node, transform: Transform) -> dict[str, Any]:
    """Properties that apply ``transform`` (parent space) to ``node``.

    Elements may fold the transform into their geometry, which changes their
    local coordinates; their clip, mask and pivot are moved so they stay in
    place.
    """
    if not isinstance(node, Element):
        return {"transform": transform @ node.transform}
    props = node.transformed_properties(transform)
    new_transform = props.get("transform", node.transform)
    fix = new_transform.inverted() @ transform @ node.transform
    if not fix.is_identity():
        for name in CLIP_FIELDS:
            holder = getattr(node, name)
            if holder is not None:
                # A new node: the old one stays untouched for undo.
                props[name] = replace(holder, transform=fix @ holder.transform)
        if node.pivot is not None:
            props["pivot"] = fix.map(node.pivot)
        if node.mesh is not None:
            props["mesh"] = node.mesh.transformed(fix)
    return props
