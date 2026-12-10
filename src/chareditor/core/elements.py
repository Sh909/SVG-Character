"""Drawable elements.

Parametric shapes (``Rect``, ``Ellipse``, ``Polygon``, ``Star``, ``Spiral``),
the Bézier ``Path`` and ``Text``. Geometry is expressed in the element's local
space; ``Node.transform`` maps it into the parent's space. Every element can
describe its outline as ``PathData`` (used for rendering, hit testing and
"object to path").
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, ClassVar

from chareditor.core.document import Node
from chareditor.core.geometry.bezier import Cubic, Line, Segment
from chareditor.core.geometry.path import (
    NodeType,
    PathData,
    Subpath,
    ellipse_subpath,
    polyline,
)
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.mesh import AnyMesh, deform_outline, deform_points
from chareditor.core.style import Style
from chareditor.core.text import (
    DEFAULT_FONT_FAMILY,
    DEFAULT_FONT_SIZE,
    DEFAULT_LINE_HEIGHT,
    NORMAL_WEIGHT,
    TextAnchor,
    TextLayout,
    text_outline,
)


@dataclass(kw_only=True, eq=False)
class Element(Node):
    TYPE: ClassVar[str] = "element"

    style: Style = field(default_factory=Style)
    # Detached clip / mask nodes in local coordinates (see core/clipping.py).
    clip: Node | None = None
    mask: Node | None = None
    # Rotation center (joint) in local coordinates; None = bounding box center.
    pivot: Point | None = None
    # Bends the outline when it is shown; the geometry stays as drawn.
    mesh: AnyMesh | None = None

    def shown_outline(
        self, meshes: Mapping[str, AnyMesh] | None = None, upto: Node | None = None
    ) -> PathData:
        """``outline`` through its mesh and those of its groups, in local coordinates.
        ``meshes`` replaces meshes by node id (animated ones); ``upto`` stops at that node."""
        data = self.outline()
        for mesh, to_mesh in self.mesh_chain(meshes, upto):
            if to_mesh is None:
                data = deform_outline(data, mesh)
            else:
                data = deform_outline(data.transformed(to_mesh), mesh).transformed(
                    to_mesh.inverted()
                )
        return data

    def mesh_chain(
        self, meshes: Mapping[str, AnyMesh] | None = None, upto: Node | None = None
    ) -> list[tuple[AnyMesh, Transform | None]]:
        """The meshes that bend it, first to last, each with the transform from the element's
        coordinates to those of the mesh's node (None for its own mesh)."""
        overrides = meshes or {}
        chain: list[tuple[AnyMesh, Transform | None]] = []
        own = overrides.get(self.id, self.mesh)
        if own is not None and not own.is_rest():
            chain.append((own, None))
        if upto is self:
            return chain
        for ancestor in self.ancestors():
            mesh = overrides.get(ancestor.id, getattr(ancestor, "mesh", None))
            if mesh is not None and not mesh.is_rest():
                chain.append((mesh, ancestor.world_transform().inverted() @ self.world_transform()))
            if ancestor is upto:
                break
        return chain

    def bend_points(
        self, points: tuple[Point, ...], meshes: Mapping[str, AnyMesh] | None = None
    ) -> tuple[Point, ...]:
        """Points in local coordinates, through the same meshes as the outline."""
        for mesh, to_mesh in self.mesh_chain(meshes):
            if to_mesh is None:
                points = deform_points(points, mesh)
            else:
                back = to_mesh.inverted()
                moved = deform_points(tuple(to_mesh.map(p) for p in points), mesh)
                points = tuple(back.map(p) for p in moved)
        return points

    def has_active_mesh(self) -> bool:
        """Its mesh or one of its groups' bends it at rest."""
        chain = [self, *self.ancestors()]
        meshes = (getattr(n, "mesh", None) for n in chain)
        return any(m is not None and not m.is_rest() for m in meshes)

    def transformed_properties(self, transform: Transform) -> dict[str, Any]:
        """Properties that result from applying ``transform`` (in parent space).

        Subclasses fold the transform into their geometry when the shape can
        represent it exactly, so simple moves and scales keep clean values.
        """
        return {"transform": transform @ self.transform}

    def outline(self) -> PathData:
        """Geometry as Bézier subpaths, in local coordinates."""
        return PathData()


def node_bbox(node: Node) -> BBox | None:
    """Geometric bounding box of ``node``'s visible elements in document
    coordinates (without strokes or clips; ``render.geometry`` has those)."""
    result: BBox | None = None
    for n in node.walk():
        if isinstance(n, Element) and n.visible:
            box = n.shown_outline().transformed(n.world_transform()).bbox()
            if box is not None:
                result = box if result is None else result.united(box)
    return result


def _scaled_stroke(style: Style, t: Transform) -> Style:
    """Style after baking ``t`` into geometry (stroke width scales as in SVG)."""
    return style.transformed(t)


@dataclass(kw_only=True, eq=False)
class Rect(Element):
    TYPE: ClassVar[str] = "rect"

    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    rx: float = 0.0
    ry: float = 0.0

    def transformed_properties(self, transform: Transform) -> dict[str, Any]:
        full = transform @ self.transform
        if full.has_rotation_or_skew():
            return {"transform": full}
        p0 = full.map((self.x, self.y))
        p1 = full.map((self.x + self.width, self.y + self.height))
        return {
            "x": min(p0.x, p1.x),
            "y": min(p0.y, p1.y),
            "width": abs(p1.x - p0.x),
            "height": abs(p1.y - p0.y),
            "rx": self.rx * abs(full.a),
            "ry": self.ry * abs(full.d),
            "style": _scaled_stroke(self.style, full),
            "transform": Transform(),
        }

    def corner_radii(self) -> tuple[float, float]:
        """Effective radii (SVG: a missing one takes the other; clamped to half size)."""
        rx = self.rx or self.ry
        ry = self.ry or self.rx
        return min(rx, self.width / 2), min(ry, self.height / 2)

    def outline(self) -> PathData:
        x0, y0 = self.x, self.y
        x1, y1 = self.x + self.width, self.y + self.height
        rx, ry = self.corner_radii()
        if rx <= 0 or ry <= 0:
            corners = [Point(x0, y0), Point(x1, y0), Point(x1, y1), Point(x0, y1)]
            return PathData((polyline(corners, closed=True),))
        k = 1 - _KAPPA
        # Clockwise from the end of the top-left corner arc.
        pts = [
            Point(x0 + rx, y0),
            Point(x1 - rx, y0),
            Point(x1, y0 + ry),
            Point(x1, y1 - ry),
            Point(x1 - rx, y1),
            Point(x0 + rx, y1),
            Point(x0, y1 - ry),
            Point(x0, y0 + ry),
        ]
        arcs = [
            (Point(x1 - rx * k, y0), Point(x1, y0 + ry * k)),
            (Point(x1, y1 - ry * k), Point(x1 - rx * k, y1)),
            (Point(x0 + rx * k, y1), Point(x0, y1 - ry * k)),
            (Point(x0, y0 + ry * k), Point(x0 + rx * k, y0)),
        ]
        segments: list[Segment] = []
        types: list[NodeType] = []
        for i in range(4):
            a, b = pts[2 * i], pts[2 * i + 1]
            nxt = pts[(2 * i + 2) % 8]
            c1, c2 = arcs[i]
            if a != b:
                segments.append(Line(a, b))
                types.append(NodeType.SMOOTH)
            segments.append(Cubic(b, c1, c2, nxt))
            types.append(NodeType.SMOOTH)
        return PathData((Subpath(pts[0], tuple(segments), True, tuple(types)),))


# Handle length ratio of a cubic approximating a quarter circle.
_KAPPA = 4 * (math.sqrt(2) - 1) / 3


@dataclass(kw_only=True, eq=False)
class Ellipse(Element):
    TYPE: ClassVar[str] = "ellipse"

    cx: float = 0.0
    cy: float = 0.0
    rx: float = 0.0
    ry: float = 0.0

    def transformed_properties(self, transform: Transform) -> dict[str, Any]:
        full = transform @ self.transform
        if full.has_rotation_or_skew():
            return {"transform": full}
        c = full.map((self.cx, self.cy))
        return {
            "cx": c.x,
            "cy": c.y,
            "rx": self.rx * abs(full.a),
            "ry": self.ry * abs(full.d),
            "style": _scaled_stroke(self.style, full),
            "transform": Transform(),
        }

    def outline(self) -> PathData:
        if self.rx <= 0 or self.ry <= 0:
            return PathData()
        return PathData((ellipse_subpath(self.cx, self.cy, self.rx, self.ry),))


@dataclass(kw_only=True, eq=False)
class Polygon(Element):
    """Closed polyline with explicit points (also used for SVG ``<polygon>``)."""

    TYPE: ClassVar[str] = "polygon"

    points: list[Point] = field(default_factory=list)

    def transformed_properties(self, transform: Transform) -> dict[str, Any]:
        full = transform @ self.transform
        return {
            "points": [full.map(p) for p in self.points],
            "style": _scaled_stroke(self.style, full),
            "transform": Transform(),
        }

    def outline(self) -> PathData:
        return PathData((polyline(self.points, closed=True),)) if self.points else PathData()


@dataclass(kw_only=True, eq=False)
class Star(Element):
    """Regular polygon (``is_star=False``) or star, like Inkscape's star tool.

    ``angle`` is the direction of the first outer vertex in degrees.
    ``inner_ratio`` is inner radius / outer radius (stars only).
    """

    TYPE: ClassVar[str] = "star"

    cx: float = 0.0
    cy: float = 0.0
    radius: float = 0.0
    corners: int = 5
    inner_ratio: float = 0.5
    angle: float = -90.0
    is_star: bool = True

    def vertices(self) -> list[Point]:
        n = max(3, self.corners)
        pts: list[Point] = []
        step = 360.0 / n
        for i in range(n):
            a = math.radians(self.angle + i * step)
            pts.append(
                Point(self.cx + self.radius * math.cos(a), self.cy + self.radius * math.sin(a))
            )
            if self.is_star:
                a2 = math.radians(self.angle + (i + 0.5) * step)
                r2 = self.radius * self.inner_ratio
                pts.append(Point(self.cx + r2 * math.cos(a2), self.cy + r2 * math.sin(a2)))
        return pts

    def transformed_properties(self, transform: Transform) -> dict[str, Any]:
        full = transform @ self.transform
        is_similarity = abs(full.a - full.d) < 1e-9 and abs(full.b + full.c) < 1e-9
        if not is_similarity:
            return {"transform": full}
        dec = full.decompose()
        c = full.map((self.cx, self.cy))
        return {
            "cx": c.x,
            "cy": c.y,
            "radius": self.radius * dec.scale_x,
            "angle": self.angle + dec.rotation,
            "style": _scaled_stroke(self.style, full),
            "transform": Transform(),
        }

    def outline(self) -> PathData:
        if self.radius <= 0:
            return PathData()
        return PathData((polyline(self.vertices(), closed=True),))


SPIRAL_SEGMENTS_PER_TURN = 16


@dataclass(kw_only=True, eq=False)
class Spiral(Element):
    """Archimedean-style spiral with Inkscape's parameters (``sodipodi:type="spiral"``).

    The point at ``t`` in [``t0``, 1] lies at distance ``radius * t**expansion``
    from the center and at angle ``2π * revolutions * t + argument`` (radians).
    ``t0`` is the inner radius as a fraction of the outer one.
    """

    TYPE: ClassVar[str] = "spiral"

    cx: float = 0.0
    cy: float = 0.0
    radius: float = 0.0
    revolutions: float = 3.0
    expansion: float = 1.0
    argument: float = 0.0
    t0: float = 0.0

    def point_at(self, t: float) -> Point:
        r = self.radius * t**self.expansion
        a = 2 * math.pi * self.revolutions * t + self.argument
        return Point(self.cx + r * math.cos(a), self.cy + r * math.sin(a))

    def _derivative(self, t: float) -> Point:
        w = 2 * math.pi * self.revolutions
        a = w * t + self.argument
        dr = self.radius * self.expansion * t ** (self.expansion - 1) if t > 0 else 0.0
        if t == 0 and self.expansion == 1:
            dr = self.radius
        r = self.radius * t**self.expansion
        return Point(dr * math.cos(a) - r * w * math.sin(a), dr * math.sin(a) + r * w * math.cos(a))

    def transformed_properties(self, transform: Transform) -> dict[str, Any]:
        full = transform @ self.transform
        is_similarity = abs(full.a - full.d) < 1e-9 and abs(full.b + full.c) < 1e-9
        if not is_similarity:
            return {"transform": full}
        dec = full.decompose()
        c = full.map((self.cx, self.cy))
        return {
            "cx": c.x,
            "cy": c.y,
            "radius": self.radius * dec.scale_x,
            "argument": self.argument + math.radians(dec.rotation),
            "style": _scaled_stroke(self.style, full),
            "transform": Transform(),
        }

    def outline(self) -> PathData:
        """Cubic Hermite approximation, 16 segments per turn (open path)."""
        if self.radius <= 0 or self.revolutions <= 0:
            return PathData()
        start = min(max(self.t0, 0.0), 0.999)
        if start == 0 and self.expansion < 1:
            start = 1e-3  # the derivative is infinite at the center
        count = max(2, math.ceil((1 - start) * self.revolutions * SPIRAL_SEGMENTS_PER_TURN))
        step = (1 - start) / count
        segments: list[Segment] = []
        t = start
        p0, d0 = self.point_at(t), self._derivative(t)
        for i in range(count):
            t1 = 1.0 if i == count - 1 else start + (i + 1) * step
            p1, d1 = self.point_at(t1), self._derivative(t1)
            k = (t1 - t) / 3
            segments.append(Cubic(p0, p0 + d0 * k, p1 - d1 * k, p1))
            t, p0, d0 = t1, p1, d1
        types = (NodeType.SMOOTH,) * (count + 1)
        return PathData((Subpath(segments[0].p0, tuple(segments), False, types),))


@dataclass(kw_only=True, eq=False)
class Path(Element):
    """Free-form Bézier path (SVG ``<path>``)."""

    TYPE: ClassVar[str] = "path"

    data: PathData = field(default_factory=PathData)

    def transformed_properties(self, transform: Transform) -> dict[str, Any]:
        full = transform @ self.transform
        return {
            "data": self.data.transformed(full),
            "style": _scaled_stroke(self.style, full),
            "transform": Transform(),
        }

    def outline(self) -> PathData:
        return self.data


@dataclass(kw_only=True, eq=False)
class Text(Element):
    """Text for UI elements (SVG ``<text>`` with one ``<tspan>`` per line).

    One style for the whole text. ``(x, y)`` is the baseline origin of the
    first line; see ``core/text.py`` for the layout rules.
    """

    TYPE: ClassVar[str] = "text"

    x: float = 0.0
    y: float = 0.0
    text: str = ""  # lines separated by "\n"
    font_family: str = DEFAULT_FONT_FAMILY
    font_size: float = DEFAULT_FONT_SIZE
    font_weight: int = NORMAL_WEIGHT
    italic: bool = False
    anchor: TextAnchor = TextAnchor.START
    line_height: float = DEFAULT_LINE_HEIGHT
    letter_spacing: float = 0.0

    @property
    def lines(self) -> list[str]:
        return self.text.split("\n")

    def layout(self) -> TextLayout:
        return TextLayout(
            lines=tuple(self.lines),
            font_family=self.font_family,
            font_size=self.font_size,
            font_weight=self.font_weight,
            italic=self.italic,
            anchor=self.anchor,
            line_height=self.line_height,
            letter_spacing=self.letter_spacing,
        )

    def transformed_properties(self, transform: Transform) -> dict[str, Any]:
        full = transform @ self.transform
        # Moves and uniform scales are folded into the position and font size.
        if abs(full.b) > 1e-9 or abs(full.c) > 1e-9 or full.a <= 0 or abs(full.a - full.d) > 1e-9:
            return {"transform": full}
        origin = full.map((self.x, self.y))
        return {
            "x": origin.x,
            "y": origin.y,
            "font_size": self.font_size * full.a,
            "letter_spacing": self.letter_spacing * full.a,
            "style": _scaled_stroke(self.style, full),
            "transform": Transform(),
        }

    def outline(self) -> PathData:
        return text_outline(self.layout()).transformed(Transform.translate(self.x, self.y))
