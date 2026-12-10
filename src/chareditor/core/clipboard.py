"""Copy/paste payloads (JSON text, independent of the system clipboard)."""

from __future__ import annotations

import json

from chareditor.core.clipping import transform_properties
from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import InsertNode, top_level_ids
from chareditor.core.document import Container, Document, Node
from chareditor.core.geometry.transform import Transform
from chareditor.core.project import serializer

MIME_TYPE = "application/x-chareditor-nodes"


def copy_nodes(doc: Document, ids: list[str]) -> str:
    """Serialize the selected top-level nodes, baking in their parents' transforms."""
    items = []
    for node_id in top_level_ids(doc, ids):
        node = doc.get(node_id)
        data = serializer.node_to_dict(node)
        data["transform"] = node.world_transform().to_list()
        items.append(data)
    return json.dumps({"format": MIME_TYPE, "nodes": items})


def parse_nodes(text: str) -> list[Node]:
    """Nodes from a clipboard payload, with fresh ids. Empty list if not ours."""
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(data, dict) or data.get("format") != MIME_TYPE:
        return []
    return [serializer.clone_with_new_ids(serializer.node_from_dict(d)) for d in data["nodes"]]


def _offset(node: Node, transform: Transform) -> None:
    props = transform_properties(node, transform)
    for key, value in props.items():
        setattr(node, key, value)


def paste_nodes(
    parent: Container, nodes: list[Node], offset: tuple[float, float] = (0.0, 0.0)
) -> CompoundCommand:
    """Insert ``nodes`` (in document space) on top of ``parent``'s children."""
    to_local = parent.world_transform().inverted() @ Transform.translate(*offset)
    cmds: list[Command] = []
    for k, node in enumerate(nodes):
        _offset(node, to_local)
        cmds.append(InsertNode(parent.id, len(parent.children) + k, node, "Paste"))
    return CompoundCommand(cmds, "Paste")


def duplicate_nodes(doc: Document, ids: list[str]) -> tuple[CompoundCommand, list[str]]:
    """Copies placed right above each original. Returns the command and the new ids."""
    cmds: list[Command] = []
    new_ids: list[str] = []
    # Back to front so inserting above a node never shifts the ones still to process.
    for node_id in reversed(top_level_ids(doc, ids)):
        node = doc.get(node_id)
        assert node.parent is not None
        clone = serializer.clone_with_new_ids(node)
        cmds.append(InsertNode(node.parent.id, node.parent.index_of(node) + 1, clone, "Duplicate"))
        new_ids.append(clone.id)
    new_ids.reverse()
    return CompoundCommand(cmds, "Duplicate"), new_ids
