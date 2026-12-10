"""Save and load ``.chrproj`` project files (JSON).

Layout::

    {
      "format": "chareditor-project",
      "format_version": 1,
      "document": { "type": "document", ..., "children": [ ... ] }
    }

Nodes are encoded generically from their dataclass fields; every node dict has
a ``type`` key matching ``Node.TYPE``. Unknown fields are ignored on load and
missing ones take their defaults, so adding fields does not break old files.
Breaking changes must bump ``FORMAT_VERSION`` and add a migration in ``_migrate``.
"""

from __future__ import annotations

import dataclasses
import json
import math
import types
import typing
from enum import Enum
from functools import cache
from pathlib import Path
from typing import Any

from chareditor.core.animation import Animation
from chareditor.core.clipping import all_nodes
from chareditor.core.document import Container, Document, Group, Layer, Node
from chareditor.core.elements import Ellipse, Polygon, Rect, Spiral, Star, Text
from chareditor.core.elements import Path as PathElement
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.i18n import tr
from chareditor.core.ids import new_id
from chareditor.core.mesh import AnyMesh, mesh_from_dict
from chareditor.core.skeleton.bone import BoneTransform, offset_from
from chareditor.core.skeleton.skeleton import Skeleton
from chareditor.core.style import Color, Style
from chareditor.core.svg.path_data import format_path_data, parse_path_data

FORMAT_NAME = "chareditor-project"
# 2: skeleton poses and animation bone keys are offsets from the bind pose.
FORMAT_VERSION = 2
FILE_EXTENSION = ".chrproj"

NODE_TYPES: dict[str, type[Node]] = {
    cls.TYPE: cls
    for cls in (Document, Layer, Group, Rect, Ellipse, Polygon, Star, Spiral, PathElement, Text)
}

_SKIP_FIELDS = {"parent", "children"}


class ProjectFormatError(ValueError):
    pass


# --- value encoding ----------------------------------------------------------


def _encode(value: Any) -> Any:
    if isinstance(value, Transform):
        return value.to_list()
    if isinstance(value, Style):
        return value.to_dict()
    if isinstance(value, Color):
        return value.to_hex(True)
    if isinstance(value, Point):
        return [value.x, value.y]
    if isinstance(value, PathData):
        return {"d": format_path_data(value), "node_types": value.node_types_string()}
    if isinstance(value, Node):  # clip / mask
        return node_to_dict(value)
    if isinstance(value, Skeleton | Animation | AnyMesh):
        return value.to_dict()
    if isinstance(value, list):
        return [_encode(v) for v in value]
    return value


def _decode(value: Any, hint: Any) -> Any:
    if value is None:
        return None
    origin = typing.get_origin(hint)
    args = typing.get_args(hint)
    if origin in (typing.Union, types.UnionType):
        non_none = [a for a in args if a is not type(None)]
        return _decode(value, non_none[0]) if non_none else value
    if origin is list:
        return [_decode(v, args[0]) for v in value]
    if hint is Transform:
        return Transform.from_list(value)
    if hint is Style:
        return Style.from_dict(value)
    if hint is Color:
        return Color.from_hex(value)
    if hint is Point:
        return Point(float(value[0]), float(value[1]))
    if hint is PathData:
        return parse_path_data(value["d"]).with_node_types(value.get("node_types"))
    if isinstance(hint, type) and issubclass(hint, Node):
        return node_from_dict(value)
    if hint is Skeleton:
        return Skeleton.from_dict(value)
    if hint is Animation:
        return Animation.from_dict(value)
    if hint is AnyMesh:
        return mesh_from_dict(value)
    if isinstance(hint, type) and issubclass(hint, Enum):
        return hint(value)
    if hint is float:
        number = float(value)
        if not math.isfinite(number):
            raise ProjectFormatError(f"Invalid number in the project: {value!r}")
        return number
    if hint is int:
        return int(value)
    if hint is str:
        return str(value)
    return value


@cache
def _field_hints(cls: type[Node]) -> dict[str, Any]:
    hints = typing.get_type_hints(cls)
    return {f.name: hints[f.name] for f in dataclasses.fields(cls) if f.name not in _SKIP_FIELDS}


# --- nodes --------------------------------------------------------------------


def node_to_dict(node: Node) -> dict[str, Any]:
    data: dict[str, Any] = {"type": node.TYPE}
    for name in _field_hints(type(node)):
        data[name] = _encode(getattr(node, name))
    if isinstance(node, Container):
        data["children"] = [node_to_dict(c) for c in node.children]
    return data


def node_from_dict(data: dict[str, Any]) -> Node:
    type_name = data.get("type")
    cls = NODE_TYPES.get(str(type_name))
    if cls is None:
        raise ProjectFormatError(f"Unknown node type: {type_name!r}")
    kwargs = {
        name: _decode(data[name], hint) for name, hint in _field_hints(cls).items() if name in data
    }
    node = cls(**kwargs)
    if isinstance(node, Container):
        for child_data in data.get("children", []):
            node.append(node_from_dict(child_data))
    return node


def clone_with_new_ids(node: Node) -> Node:
    """Deep copy of ``node`` whose subtree has fresh ids (for copy/paste)."""
    copy = node_from_dict(node_to_dict(node))
    for n in all_nodes(copy):  # clips and masks too
        n.id = new_id(n.TYPE)
    return copy


# --- documents ----------------------------------------------------------------


def document_to_dict(doc: Document) -> dict[str, Any]:
    return {
        "format": FORMAT_NAME,
        "format_version": FORMAT_VERSION,
        "document": node_to_dict(doc),
    }


def document_from_dict(data: dict[str, Any]) -> Document:
    if not isinstance(data, dict) or data.get("format") != FORMAT_NAME:
        raise ProjectFormatError(tr("Not a chareditor project file"))
    try:
        doc = node_from_dict(_migrate(data)["document"])
    except ProjectFormatError:
        raise
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as exc:
        raise ProjectFormatError(tr("Damaged project file: {0!r}").format(exc)) from exc
    if not isinstance(doc, Document):
        raise ProjectFormatError("Root node is not a document")
    return doc


def _migrate(data: dict[str, Any]) -> dict[str, Any]:
    version = int(data.get("format_version", 0))
    if version > FORMAT_VERSION:
        raise ProjectFormatError(
            tr("Project format {0} is newer than supported ({1})").format(version, FORMAT_VERSION)
        )
    if version < 2:
        _poses_to_offsets(data.get("document", {}))
    return data


def _poses_to_offsets(document: dict[str, Any]) -> None:
    """Format 1 stored poses and bone keys as absolute local transforms; turn
    them into offsets from each bone's bind transform."""
    binds: dict[str, BoneTransform] = {}
    for skeleton in document.get("skeletons", []):
        for bone in skeleton.get("bones", []):
            binds[str(bone["id"])] = BoneTransform.from_list(bone.get("bind", [0, 0, 0, 1, 1]))

    def offset(bone_id: str, local: list[Any]) -> list[float]:
        bind = binds.get(bone_id, BoneTransform())
        return offset_from(bind, BoneTransform.from_list(local)).to_list()

    for skeleton in document.get("skeletons", []):
        pose = skeleton.get("pose", {})
        skeleton["pose"] = {b: offset(b, v) for b, v in pose.items()}
    for animation in document.get("animations", []):
        for bone_id, keys in animation.get("bones", {}).items():
            for key in keys:
                if "local" in key:
                    key["offset"] = offset(bone_id, key.pop("local"))


def save(doc: Document, path: str | Path) -> None:
    text = json.dumps(document_to_dict(doc), indent=2, ensure_ascii=False)
    Path(path).write_text(text + "\n", encoding="utf-8")


def load(path: str | Path) -> Document:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ProjectFormatError(tr("Invalid JSON: {0}").format(exc)) from exc
    except UnicodeDecodeError as exc:
        raise ProjectFormatError(tr("Not a chareditor project file")) from exc
    return document_from_dict(data)
