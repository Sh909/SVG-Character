"""Tools that create and edit the art."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from chareditor.api.base import (
    ApiBase,
    ApiError,
    MeshPoint,
    StyleSpec,
    parse_paint,
    parse_point,
    rounded_point,
    tool,
)
from chareditor.api.summary import GEOMETRY_FIELDS
from chareditor.core.align import (
    AlignTo,
    Edge,
    Spacing,
    align_moves,
    distribute_moves,
    move_nodes,
)
from chareditor.core.clipboard import duplicate_nodes
from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.clip_cmds import release_clip_nodes, set_clip_nodes
from chareditor.core.commands.document_cmds import (
    InsertNode,
    SetProperties,
    delete_nodes,
    lower_nodes,
    nodes_to_back,
    nodes_to_front,
    objects_to_paths,
    raise_nodes,
    transform_nodes,
)
from chareditor.core.commands.mesh_cmds import (
    add_mesh_point,
    apply_mesh,
    contour_mesh,
    create_mesh,
    remove_mesh,
    remove_mesh_points,
    set_mesh_offsets,
    to_grid,
)
from chareditor.core.commands.path_cmds import boolean_nodes
from chareditor.core.commands.structure_cmds import (
    add_layer,
    group_nodes,
    reparent_nodes,
    ungroup_nodes,
)
from chareditor.core.document import Group, Node
from chareditor.core.elements import (
    Element,
    Ellipse,
    Path,
    Polygon,
    Rect,
    Star,
    Text,
    node_bbox,
)
from chareditor.core.geometry.boolean import BooleanOp
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.mesh import AnyMesh, Mesh, PointMesh
from chareditor.core.style import FillRule, LineCap, LineJoin, Style
from chareditor.core.svg.path_data import parse_path_data
from chareditor.core.text import TextAnchor

_STYLE_ENUMS = {
    "stroke_linecap": LineCap,
    "stroke_linejoin": LineJoin,
    "fill_rule": FillRule,
}
_STYLE_NUMBERS = ("stroke_width", "opacity", "stroke_miterlimit")
_REORDER = {
    "raise": raise_nodes,
    "lower": lower_nodes,
    "front": nodes_to_front,
    "back": nodes_to_back,
}


def style_changes(spec: StyleSpec | dict[str, Any]) -> dict[str, Any]:
    """``Style`` field values from their JSON form."""
    changes: dict[str, Any] = {}
    for name, value in spec.items():
        if name in ("fill", "stroke"):
            changes[name] = parse_paint(value)
        elif name in _STYLE_ENUMS:
            try:
                changes[name] = _STYLE_ENUMS[name](value)
            except ValueError as exc:
                options = ", ".join(e.value for e in _STYLE_ENUMS[name])
                raise ApiError(f"{name} must be one of {options}") from exc
        elif name in _STYLE_NUMBERS:
            changes[name] = float(value)
        else:
            raise ApiError(f"Unknown style field {name!r}")
    if not 0.0 <= changes.get("opacity", 1.0) <= 1.0:
        raise ApiError("opacity must be from 0 to 1")
    if changes.get("stroke_width", 0.0) < 0.0:
        raise ApiError("stroke_width cannot be negative")
    return changes


def _choice[E](enum: type[E], value: str, what: str) -> E:
    try:
        return enum(value)  # type: ignore[call-arg]
    except ValueError as exc:
        options = ", ".join(e.value for e in enum)  # type: ignore[attr-defined]
        raise ApiError(f"{what} must be one of {options}") from exc


def _described(nodes: list[Node]) -> list[dict[str, str]]:
    return [{"id": n.id, "name": n.name, "type": n.TYPE} for n in nodes]


class ArtTools(ApiBase):
    def _create(
        self, node: Node, parent: str | None, name: str, style: StyleSpec | None = None
    ) -> dict[str, Any]:
        """Insert ``node`` (geometry in page coordinates) on top of ``parent``."""
        target = self.container(parent)
        node.name = name
        if isinstance(node, Element):
            base = node.style
            node.style = replace(base, **style_changes(style)) if style else base
        world = target.world_transform()
        if not world.is_identity():
            node.transform = world.inverted()
        self.execute(InsertNode(target.id, len(target.children), node, f"Create {node.TYPE}"))
        return {"id": node.id, "name": node.name, "type": node.TYPE, "parent": target.id}

    @property
    def _default_style(self) -> Style:
        return self.session.settings.default_style

    @tool
    def create_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        rx: float = 0.0,
        ry: float = 0.0,
        name: str = "",
        parent: str | None = None,
        style: StyleSpec | None = None,
    ) -> dict[str, Any]:
        """Add a rectangle (page coordinates; `rx`, `ry` round the corners) on top of `parent`
        (a layer or group; default: the current layer, the last one added or the first)."""
        if width <= 0 or height <= 0:
            raise ApiError("A rectangle needs a positive width and height")
        rect = Rect(x=x, y=y, width=width, height=height, rx=rx, ry=ry, style=self._default_style)
        return self._create(rect, parent, name, style)

    @tool
    def create_ellipse(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        name: str = "",
        parent: str | None = None,
        style: StyleSpec | None = None,
    ) -> dict[str, Any]:
        """Add an ellipse or circle (page coordinates) on top of `parent`."""
        if rx <= 0 or ry <= 0:
            raise ApiError("An ellipse needs positive radii")
        ellipse = Ellipse(cx=cx, cy=cy, rx=rx, ry=ry, style=self._default_style)
        return self._create(ellipse, parent, name, style)

    @tool
    def create_polygon(
        self,
        points: list[list[float]],
        name: str = "",
        parent: str | None = None,
        style: StyleSpec | None = None,
    ) -> dict[str, Any]:
        """Add a closed polygon through `points` [[x, y], ...] (page coordinates)."""
        if len(points) < 3:
            raise ApiError("A polygon needs at least 3 points")
        polygon = Polygon(points=[parse_point(p) for p in points], style=self._default_style)
        return self._create(polygon, parent, name, style)

    @tool
    def create_star(
        self,
        cx: float,
        cy: float,
        radius: float,
        corners: int = 5,
        inner_ratio: float = 0.5,
        angle: float = -90.0,
        is_star: bool = True,
        name: str = "",
        parent: str | None = None,
        style: StyleSpec | None = None,
    ) -> dict[str, Any]:
        """Add a star, or a regular polygon with `is_star` false. `inner_ratio` is the inner
        radius over `radius`; `angle` is the direction of the first corner in degrees."""
        if radius <= 0 or corners < 3:
            raise ApiError("A star needs a positive radius and at least 3 corners")
        star = Star(
            cx=cx,
            cy=cy,
            radius=radius,
            corners=corners,
            inner_ratio=inner_ratio,
            angle=angle,
            is_star=is_star,
            style=self._default_style,
        )
        return self._create(star, parent, name, style)

    @tool
    def create_path(
        self,
        d: str,
        name: str = "",
        parent: str | None = None,
        style: StyleSpec | None = None,
    ) -> dict[str, Any]:
        """Add a path from SVG path data (`M L H V C S Q T A Z`, page coordinates). Open
        paths get no fill unless `style` sets one."""
        data = parse_path_data(d)
        if data.is_empty():
            raise ApiError("The path data draws nothing")
        closed = all(s.closed for s in data.subpaths)
        path = Path(data=data, style=self.session.settings.drawn_path_style(closed))
        return self._create(path, parent, name, style)

    @tool
    def create_text(
        self,
        text: str,
        x: float,
        y: float,
        font_family: str = "",
        font_size: float = 0.0,
        bold: bool = False,
        italic: bool = False,
        anchor: str = "start",
        name: str = "",
        parent: str | None = None,
        style: StyleSpec | None = None,
    ) -> dict[str, Any]:
        """Add text with its baseline at (`x`, `y`); lines separated by a newline. `anchor`:
        `start`, `middle` or `end`. Font and size default to the editor's."""
        fields: dict[str, Any] = {
            "anchor": _choice(TextAnchor, anchor, "anchor"),
            "font_weight": 700 if bold else 400,
            "italic": italic,
        }
        if font_family:
            fields["font_family"] = font_family
        if font_size > 0:
            fields["font_size"] = font_size
        element = Text(x=x, y=y, text=text, style=self._default_style, **fields)
        return self._create(element, parent, name, style)

    @tool
    def add_layer(self, name: str = "") -> dict[str, Any]:
        """Add a layer on top of the others."""
        cmd, layer_id = add_layer(self.doc, None, name)
        self.execute(cmd)
        self.session.selection.set_current_layer(layer_id)
        layer = self.doc.get(layer_id)
        return {"id": layer.id, "name": layer.name, "type": layer.TYPE}

    # --- edits ----------------------------------------------------------------------

    @tool
    def set_style(self, refs: list[str], style: StyleSpec) -> dict[str, Any]:
        """Change style fields of objects and of everything inside the given groups."""
        changes = style_changes(style)
        if not changes:
            raise ApiError("Give at least one style field")
        elements = [e for n in self.nodes(refs) for e in n.walk() if isinstance(e, Element)]
        if not elements:
            raise ApiError("None of those objects has a style")
        cmds: list[Command] = [
            SetProperties(e.id, {"style": replace(e.style, **changes)}, "Change style")
            for e in elements
        ]
        self.execute(CompoundCommand(cmds, "Change style"))
        return {"changed": [e.id for e in elements]}

    @tool
    def set_geometry(self, ref: str, values: dict[str, Any]) -> dict[str, Any]:
        """Change an element's geometry, in its local coordinates (as `get_node` shows them).
        Fields: rect `x y width height rx ry`; ellipse `cx cy rx ry`; star `cx cy radius corners
        inner_ratio angle is_star`; spiral `cx cy radius revolutions expansion argument`; polygon
        `points`; path `d`; text `x y text font_family font_size font_weight italic anchor
        line_height letter_spacing`."""
        node = self.node(ref)
        fields = GEOMETRY_FIELDS.get(type(node), ())
        props: dict[str, Any] = {}
        for name, value in values.items():
            if name not in fields:
                raise ApiError(f"A {node.TYPE} has no field {name!r}: use {', '.join(fields)}")
            if name == "d":
                props["data"] = parse_path_data(value)
            elif name == "points":
                props["points"] = [parse_point(p) for p in value]
            elif name == "anchor":
                props["anchor"] = _choice(TextAnchor, value, "anchor")
            else:
                props[name] = type(getattr(node, name))(value)
        if not props:
            raise ApiError("Give at least one field")
        self.execute(SetProperties(node.id, props, "Edit geometry"))
        return {"changed": [node.id]}

    @tool
    def set_node(
        self,
        ref: str,
        name: str | None = None,
        visible: bool | None = None,
        locked: bool | None = None,
        pivot: list[float] | str | None = None,
    ) -> dict[str, Any]:
        """Rename an object, show or hide it, lock it, or set its `pivot`: the centre the
        selector's rotate handle uses in the app, [x, y] in page coordinates, or `"center"` for
        its bounding box centre. Rigging does not need it: a bound object turns around its bone's
        start."""
        node = self.node(ref)
        props: dict[str, Any] = {}
        if name is not None:
            props["name"] = name
        if visible is not None:
            props["visible"] = visible
        if locked is not None:
            props["locked"] = locked
        if pivot is not None:
            if not isinstance(node, Element | Group):
                raise ApiError(f"A {node.TYPE} has no pivot")
            props["pivot"] = (
                None
                if pivot == "center"
                else node.world_transform().inverted().map(parse_point(pivot, "pivot"))
            )
        if not props:
            raise ApiError("Give at least one property")
        self.execute(SetProperties(node.id, props, "Change object"))
        return {"changed": [node.id]}

    def _nodes_box(self, nodes: list[Node]) -> BBox:
        result: BBox | None = None
        for node in nodes:
            box = node_bbox(node)
            if box is not None:
                result = box if result is None else result.united(box)
        if result is None:
            raise ApiError("Those objects are empty or hidden")
        return result

    @tool
    def transform(
        self,
        refs: list[str],
        translate: list[float] | None = None,
        rotate: float = 0.0,
        scale: float | list[float] | None = None,
        about: list[float] | None = None,
    ) -> dict[str, Any]:
        """Move, rotate (degrees, clockwise) and / or scale objects in page coordinates. Scale
        and rotation are around `about` [x, y] (default: the centre of all of them), applied
        before `translate` [dx, dy]. `scale` is a factor or [sx, sy]. This edits the art at its
        rest pose; use `set_pose` or `key_bones` to pose bound objects."""
        nodes = self.nodes(refs)
        result = Transform()
        if scale is not None or rotate:
            center = (
                parse_point(about, "about") if about is not None else self._nodes_box(nodes).center
            )
            if scale is not None:
                sx, sy = (scale, scale) if isinstance(scale, int | float) else parse_point(scale)
                if sx == 0 or sy == 0:
                    raise ApiError("The scale cannot be 0")
                result = Transform.scale(sx, sy, center.x, center.y)
            if rotate:
                result = Transform.rotate(rotate, center.x, center.y) @ result
        if translate is not None:
            d = parse_point(translate, "translate")
            result = Transform.translate(d.x, d.y) @ result
        if result.is_identity():
            raise ApiError("Give translate, rotate or scale")
        ids = [n.id for n in nodes]
        self.execute(transform_nodes(self.doc, ids, result))
        return {"changed": ids}

    @tool
    def create_mesh(self, ref: str, rows: int = 3, cols: int = 3) -> dict[str, Any]:
        """Put a deformation grid of `rows` by `cols` cells over an object or group, at rest, so it
        has points numbered 0 to `rows` down and 0 to `cols` across. Its
        points then bend what is under them smoothly, and the stroke follows the edge with its
        width. The art stays as drawn until `apply_mesh`. Shapes need no extra nodes. Move points
        with `set_mesh`, or animate them with `key_mesh`. Gradients bend too, and export to SVG as
        thin flat bands instead of a gradient while bent; clips and masks do not bend."""
        node = self.node(ref)
        self.execute(create_mesh(self.doc, node.id, rows, cols))
        return {"id": node.id, "rows": node.mesh.rows, "cols": node.mesh.cols}

    # A contour mesh's tools are below; they share set_mesh, key_mesh, apply_mesh and remove_mesh.

    def _mesh_offsets(
        self, node: Node, points: list[MeshPoint], base: tuple[Point, ...]
    ) -> tuple[Point, ...]:
        """``base`` with each of ``points`` set; their moves are in page units."""
        mesh = node.mesh
        if mesh is None:
            raise ApiError(f"{node.name or node.id!r} has no mesh: call create_mesh first")
        page_to_grid = to_grid(node.world_transform(), mesh)
        offsets = list(base)
        for point in points:
            offsets[self._mesh_index(mesh, point)] = page_to_grid.map_vector(
                (point["x"], point["y"])
            )
        return tuple(offsets)

    @staticmethod
    def _mesh_index(mesh: AnyMesh, point: MeshPoint) -> int:
        if isinstance(mesh, PointMesh):
            index = point.get("index")
            if index is None or not 0 <= index < len(mesh.rest):
                raise ApiError(
                    f"A contour mesh names its points by `index`, 0 to {len(mesh.rest) - 1}"
                )
            return index
        assert isinstance(mesh, Mesh)
        row, col = point.get("row"), point.get("col")
        if row is None or col is None:
            raise ApiError("A grid mesh names its points by `row` and `col`")
        if not (0 <= row <= mesh.rows and 0 <= col <= mesh.cols):
            raise ApiError(
                f"No mesh point at row {row}, col {col}: "
                f"rows go to {mesh.rows}, cols to {mesh.cols}"
            )
        return mesh.index(row, col)

    @tool
    def create_contour_mesh(self, ref: str, count: int = 12) -> dict[str, Any]:
        """Put a mesh of `count` points (up to 64) along the contour of an object or group, on
        its corners first, in place of any points it has. On a group the points go around the
        joined outline of its shapes, and what is inside, like a face, moves along with them.
        Better than a grid to shape an outline:
        the shape passes exactly through each point, and points can be anywhere, so add more where
        you need detail with `add_mesh_point`. Move them with `set_mesh` or `key_mesh`, giving
        each point's `index`. Returns the points on the page, by index."""
        node = self.node(ref)
        self.execute(contour_mesh(self.doc, node.id, count))
        return {"id": node.id, "points": self._page_mesh_points(node)}

    @tool
    def add_mesh_point(self, ref: str, x: float, y: float) -> dict[str, Any]:
        """Add a point to an object's contour mesh (made if it has none) at `x`, `y` on the page,
        which is usually on its outline. The shape does not change, in any key of an animation.
        Returns the new point's `index`."""
        node = self.node(ref)
        mesh = node.mesh
        if mesh is not None and not isinstance(mesh, PointMesh):
            raise ApiError(f"{node.name or node.id!r} has a grid mesh: call remove_mesh first")
        world = node.world_transform()
        if abs(world.determinant()) < 1e-12:
            raise ApiError(f"{node.name or node.id!r} has no size")
        local = world.inverted().map((x, y))
        rest = local if mesh is None else mesh.rest_of(mesh.transform.inverted().map(local))
        self.execute(add_mesh_point(self.doc, node.id, rest))
        return {"index": len(node.mesh.rest) - 1}

    @tool
    def remove_mesh_points(self, ref: str, indexes: list[int]) -> dict[str, Any]:
        """Take points out of a contour mesh; the shape relaxes where they held it. The indexes of
        the points after them go down."""
        node = self.node(ref)
        mesh = node.mesh
        if not isinstance(mesh, PointMesh):
            raise ApiError(f"{node.name or node.id!r} has no contour mesh")
        wrong = [i for i in indexes if not 0 <= i < len(mesh.rest)]
        if wrong:
            raise ApiError(f"No mesh points at {wrong}: indexes go to {len(mesh.rest) - 1}")
        self.execute(remove_mesh_points(self.doc, node.id, set(indexes)))
        return {"points": self._page_mesh_points(node)}

    def _page_mesh_points(self, node: Node) -> list[list[float]]:
        world = node.world_transform()
        return [rounded_point(world.map(p)) for p in node.mesh.points()]

    @tool
    def set_mesh(self, ref: str, points: list[MeshPoint]) -> dict[str, Any]:
        """Move points of an object's mesh for good, each as `{"row", "col", "x", "y"}` (on a
        contour mesh `{"index", "x", "y"}`) with its move from where it starts, in page units.
        Points left out stay where they are. For animation use `key_mesh`."""
        node = self.node(ref)
        base = node.mesh.offsets if node.mesh is not None else ()
        offsets = self._mesh_offsets(node, points, base)
        self.execute(set_mesh_offsets(self.doc, node.id, offsets))
        return {"changed": node.id}

    @tool
    def apply_mesh(self, ref: str) -> dict[str, Any]:
        """Fold a mesh's resting deformation into the art: shapes become paths, and the mesh and
        its animation keys go. It fails on a bent gradient, which a path cannot hold: keep the
        mesh, as it renders and exports as shown."""
        node = self.node(ref)
        self.execute(apply_mesh(self.doc, node.id))
        return {"changed": node.id}

    @tool
    def remove_mesh(self, ref: str) -> dict[str, Any]:
        """Take a mesh and its animation keys off; the art goes back to how it was drawn."""
        node = self.node(ref)
        self.execute(remove_mesh(self.doc, node.id))
        return {"changed": node.id}

    @tool
    def delete(self, refs: list[str]) -> dict[str, Any]:
        """Delete objects, groups or layers with everything inside."""
        ids = self.node_ids(refs)
        self.execute(delete_nodes(self.doc, ids))
        return {"deleted": ids}

    @tool
    def duplicate(self, refs: list[str], names: list[str] | None = None) -> dict[str, Any]:
        """Copy objects, each right above its original. `names`, in the order of `refs`,
        names the copies (otherwise they keep the name, which then needs ids to refer to)."""
        ids = self.node_ids(refs)
        if names is not None and len(names) != len(ids):
            raise ApiError("Give one name per object")
        cmd, new_ids = duplicate_nodes(self.doc, ids)
        copies: list[Node] = []
        for child in cmd.children:
            assert isinstance(child, InsertNode)
            copies.append(child.node)
        by_id = {n.id: n for n in copies}
        ordered = [by_id[i] for i in new_ids]
        if names is not None:
            if len(ordered) != len(names):
                raise ApiError("Do not list an object together with a group that holds it")
            # The copies are in paint order; match them to their originals in ``refs``.
            order = {node_id: k for k, node_id in enumerate(self._paint_sorted(ids))}
            for node_id, name in zip(ids, names, strict=True):
                ordered[order[node_id]].name = name
        self.execute(cmd)
        return {"created": _described(ordered)}

    def _paint_sorted(self, ids: list[str]) -> list[str]:
        order = {n.id: k for k, n in enumerate(self.doc.walk())}
        return sorted(ids, key=order.__getitem__)

    @tool
    def reorder(self, refs: list[str], to: str) -> dict[str, Any]:
        """Change the stacking among siblings; `to`: `raise` (one step up), `lower` (one step
        down), `front` or `back`."""
        move = _REORDER.get(to)
        if move is None:
            raise ApiError(f"to must be one of {', '.join(_REORDER)}")
        ids = self.node_ids(refs)
        self.execute(move(self.doc, ids))
        return {"changed": ids}

    @tool
    def group(self, refs: list[str], name: str = "") -> dict[str, Any]:
        """Put objects in a new group where the topmost one was."""
        cmd, group_id = group_nodes(self.doc, self.node_ids(refs))
        with self.session.history.transaction("Group"):
            self.execute(cmd)
            if name:
                self.execute(SetProperties(group_id, {"name": name}, "Group"))
        node = self.doc.get(group_id)
        return {"id": node.id, "name": node.name, "type": node.TYPE}

    @tool
    def ungroup(self, refs: list[str]) -> dict[str, Any]:
        """Dissolve groups; their children take their place and keep their looks."""
        cmd, child_ids = ungroup_nodes(self.doc, self.node_ids(refs))
        self.execute(cmd)
        return {"children": child_ids}

    @tool
    def reparent(self, refs: list[str], parent: str) -> dict[str, Any]:
        """Move objects to the top of another layer or group; they stay where they are on the
        page."""
        target = self.container(parent)
        ids = self.node_ids(refs)
        self.execute(reparent_nodes(self.doc, ids, target.id, len(target.children)))
        return {"changed": ids, "parent": target.id}

    @tool
    def boolean(self, refs: list[str], op: str) -> dict[str, Any]:
        """Combine two or more shapes by stacking order. `op`: `union`, `difference` (the
        top ones cut the bottom one), `intersection` or `exclusion`. Groups are not accepted."""
        cmd, ids = boolean_nodes(self.doc, self.node_ids(refs), _choice(BooleanOp, op, "op"))
        self.execute(cmd)
        return {"result": ids}

    @tool
    def to_path(self, refs: list[str]) -> dict[str, Any]:
        """Turn shapes (also inside groups) into editable paths, keeping their ids."""
        ids = self.node_ids(refs)
        self.execute(objects_to_paths(self.doc, ids))
        return {"changed": ids}

    def _boxes(self, nodes: list[Node]) -> list[BBox]:
        return [self._nodes_box([n]) for n in nodes]

    @staticmethod
    def _horizontal(axis: str) -> bool:
        if axis not in ("x", "y"):
            raise ApiError("axis must be 'x' or 'y'")
        return axis == "x"

    @tool
    def align(
        self,
        refs: list[str],
        axis: str,
        edge: str = "center",
        to: str = "selection",
        as_group: bool = False,
    ) -> dict[str, Any]:
        """Line objects up along `axis` (`x` moves them sideways, `y` up and down). `edge`:
        `start`, `center`, `end`, or `before` / `after` to place them beside the anchor. `to` is
        the anchor: `selection`, `page`, `drawing`, `first`, `last`, `biggest` or `smallest`
        (first and last in the order of `refs`). `as_group` moves them together."""
        nodes = self.nodes(refs)
        drawing = self._nodes_box(list(self.doc.children))
        moves = align_moves(
            self._boxes(nodes),
            _choice(Edge, edge, "edge"),
            self._horizontal(axis),
            _choice(AlignTo, to, "to"),
            BBox(0.0, 0.0, self.doc.width, self.doc.height),
            drawing,
            as_group,
        )
        ids = [n.id for n in nodes]
        self.execute(move_nodes(self.doc, ids, moves, "Align"))
        return {"changed": ids}

    @tool
    def distribute(self, refs: list[str], axis: str, spacing: str = "gaps") -> dict[str, Any]:
        """Space objects evenly along `axis` between the two outermost. `spacing`: `gaps`
        (equal space between neighbours), or evenly spaced `start`, `center` or `end` edges."""
        nodes = self.nodes(refs)
        moves = distribute_moves(
            self._boxes(nodes), _choice(Spacing, spacing, "spacing"), self._horizontal(axis)
        )
        ids = [n.id for n in nodes]
        self.execute(move_nodes(self.doc, ids, moves, "Distribute"))
        return {"changed": ids}

    @tool
    def set_clip(self, refs: list[str], clip: str, kind: str = "clip") -> dict[str, Any]:
        """Clip objects to the shape of `clip`, or use its brightness as a mask with `kind`
        `mask`. The `clip` object is consumed: it stops being a separate object."""
        if kind not in ("clip", "mask"):
            raise ApiError("kind must be 'clip' or 'mask'")
        targets = self.nodes(refs)
        holder = self.node(clip)
        if holder in targets:
            raise ApiError("An object cannot clip itself")
        order = {n.id: k for k, n in enumerate(self.doc.walk())}
        top = max(targets, key=lambda n: order[n.id])
        assert top.parent is not None
        with self.session.history.transaction(f"Set {kind}"):
            # The commands take the topmost object as the clip.
            self.execute(
                reparent_nodes(self.doc, [holder.id], top.parent.id, len(top.parent.children))
            )
            cmd, ids = set_clip_nodes(self.doc, [*(t.id for t in targets), holder.id], kind)
            self.execute(cmd)
        return {"changed": ids}

    @tool
    def release_clip(self, refs: list[str], kind: str = "clip") -> dict[str, Any]:
        """Take the clip (or `kind` `mask`) off objects; it becomes a separate object again."""
        if kind not in ("clip", "mask"):
            raise ApiError("kind must be 'clip' or 'mask'")
        cmd, ids = release_clip_nodes(self.doc, self.node_ids(refs), kind)
        self.execute(cmd)
        return {"selected": ids}
