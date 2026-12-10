"""Tree structure commands: group, ungroup, reparent, layers.

Moving a node to another parent keeps its position on the canvas: its
transform is recomputed so that its world transform does not change.
"""

from __future__ import annotations

from chareditor.core.clipping import transform_properties
from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import (
    InsertNode,
    MoveNode,
    RemoveNode,
    SetProperties,
    top_level_ids,
)
from chareditor.core.document import Container, Document, Group, Layer, Node
from chareditor.core.elements import Element
from chareditor.core.geometry.transform import Transform
from chareditor.core.i18n import tr
from chareditor.core.project import serializer
from chareditor.core.rig import binding_of


class StructureError(ValueError):
    pass


def _keep_world(node: Node, new_parent_world: Transform, label: str) -> Command | None:
    """Command giving ``node`` the transform that keeps its world placement."""
    new_local = new_parent_world.inverted() @ node.world_transform()
    if new_local.almost_equal(node.transform):
        return None
    return SetProperties(node.id, {"transform": new_local}, label)


def _is_inside(node: Node, ancestor: Node) -> bool:
    return node is ancestor or any(a is ancestor for a in node.ancestors())


def reparent_nodes(
    doc: Document, ids: list[str], parent_id: str, index: int, label: str = "Move"
) -> CompoundCommand:
    """Move nodes into ``parent_id`` starting at ``index`` (index in the final order).

    Layers can only live in the document and objects only inside layers or groups.
    """
    parent = doc.get(parent_id)
    if not isinstance(parent, Container):
        raise StructureError("Target cannot contain objects")
    nodes = [doc.get(i) for i in top_level_ids(doc, ids)]
    for node in nodes:
        if _is_inside(parent, node):
            raise StructureError(tr("Cannot move an object into itself"))
        if isinstance(node, Layer) != isinstance(parent, Document):
            raise StructureError(tr("Layers stay at the top level; objects go inside layers"))
    # ``index`` counts the current children; translate it to the staying ones.
    base = len([c for c in parent.children[:index] if c not in nodes])
    parent_world = parent.world_transform()
    cmds: list[Command] = []
    # Phase 1: append every node to the parent, in order. After it the children
    # are ``staying + nodes``. (MoveNode's index is the position after removal.)
    count = len(parent.children)
    for node in nodes:
        if node.parent is not parent:
            count += 1
        cmds.append(MoveNode(node.id, parent.id, count - 1, label))
        fix = _keep_world(node, parent_world, label)
        if fix is not None:
            cmds.append(fix)
    # Phase 2: node k is still after the staying children; move it to base + k.
    staying_count = count - len(nodes)
    for k, node in enumerate(nodes):
        if staying_count + k != base + k:
            cmds.append(MoveNode(node.id, parent.id, base + k, label))
    return CompoundCommand(cmds, label)


def group_nodes(doc: Document, ids: list[str]) -> tuple[CompoundCommand, str]:
    """Put the selected objects in a new group placed where the topmost one was."""
    nodes = [doc.get(i) for i in top_level_ids(doc, ids)]
    nodes = [n for n in nodes if not isinstance(n, Layer | Document)]
    if not nodes:
        raise StructureError(tr("Nothing to group"))
    top = nodes[-1]
    parent = top.parent
    assert parent is not None
    group = Group(name="Group")
    index = parent.index_of(top) + 1
    cmds: list[Command] = [InsertNode(parent.id, index, group, "Group")]
    parent_world = parent.world_transform()
    for k, node in enumerate(nodes):
        cmds.append(MoveNode(node.id, group.id, k, "Group"))
        fix = _keep_world(node, parent_world, "Group")
        if fix is not None:
            cmds.append(fix)
    return CompoundCommand(cmds, "Group"), group.id


def ungroup_nodes(doc: Document, ids: list[str]) -> tuple[CompoundCommand, list[str]]:
    """Dissolve the selected groups; their children take the group's place.

    The group transform is pushed into each child (folded into the geometry of
    elements when possible, as ``transform_nodes`` does). A group bound to a
    bone passes its binding to each child, so the drawing keeps moving.
    """
    groups = [n for n in (doc.get(i) for i in top_level_ids(doc, ids)) if isinstance(n, Group)]
    if not groups:
        raise StructureError(tr("Select a group to ungroup"))
    if any(g.mesh is not None for g in groups):
        raise StructureError(tr("Apply or remove the group's mesh before ungrouping it"))
    if any(g.clip is not None or g.mask is not None for g in groups):
        # Its children would lose it silently.
        raise StructureError(tr("Release the clip or mask of the group before ungrouping"))
    cmds: list[Command] = []
    released: list[str] = []
    for group in groups:
        parent = group.parent
        assert parent is not None
        index = parent.index_of(group)
        for k, child in enumerate(list(group.children)):
            cmds.append(MoveNode(child.id, parent.id, index + 1 + k, "Ungroup"))
            if not group.transform.is_identity():
                props = transform_properties(child, group.transform)
                cmds.append(SetProperties(child.id, props, "Ungroup"))
            released.append(child.id)
        cmds.append(RemoveNode(group.id, "Ungroup"))
    if any(binding_of(doc, g.id) is not None for g in groups):
        cmds.append(_pass_bindings(doc, groups))
    return CompoundCommand(cmds, "Ungroup"), released


def _pass_bindings(doc: Document, groups: list[Group]) -> SetProperties:
    """Bind the children of bound groups as their group was."""
    skeletons = []
    for skeleton in doc.skeletons:
        bound = {g.id: skeleton.binding_for(g.id) for g in groups}
        skeleton = skeleton.without_bindings(bound)
        for group in groups:
            binding = bound[group.id]
            if binding is None or skeleton.bone(binding.bone_id) is None:
                continue
            for child in group.children:
                if isinstance(child, Element | Group):
                    skeleton = skeleton.with_binding(
                        child.id, binding.bone_id, binding.kind, binding.bones
                    )
        skeletons.append(skeleton)
    return SetProperties(doc.id, {"skeletons": skeletons}, "Ungroup")


def add_layer(doc: Document, above_id: str | None = None, name: str = "") -> tuple[InsertNode, str]:
    """New layer above ``above_id`` (or at the top)."""
    layers = doc.layers()
    index = len(doc.children)
    if above_id is not None:
        above = doc.find(above_id)
        if above is not None and above.parent is doc:
            index = doc.index_of(above) + 1
    layer = Layer(name=name or f"Layer {len(layers) + 1}")
    return InsertNode(doc.id, index, layer, "Add layer"), layer.id


def duplicate_layer(doc: Document, layer_id: str) -> tuple[InsertNode, str]:
    """Copy of the layer (new ids) right above it, named "<name> copy" as in Inkscape."""
    layer = doc.get(layer_id)
    if not isinstance(layer, Layer):
        raise StructureError(tr("Select a layer to duplicate"))
    copy = serializer.clone_with_new_ids(layer)
    copy.name = f"{layer.name} copy" if layer.name else ""
    return InsertNode(doc.id, doc.index_of(layer) + 1, copy, "Duplicate layer"), copy.id


def rename_node(doc: Document, node_id: str, name: str) -> SetProperties:
    return SetProperties(node_id, {"name": name}, "Rename")


def delete_layer(doc: Document, layer_id: str) -> RemoveNode:
    if len(doc.layers()) <= 1:
        raise StructureError(tr("The document needs at least one layer"))
    return RemoveNode(layer_id, "Delete layer")
