"""Mesh deformation: points that bend the outlines under them.

A mesh is stored beside the art and never changes it: the outline is replaced when shown.
Each point of an outline moves by the offset the mesh gives there. Long segments are split
first, so a rectangle curves with no extra nodes. The stroke follows because it is drawn
along the bent outline, with its usual width.

There are two kinds, with the same deformation path:

- ``Mesh``: a grid over the object, interpolated with Catmull-Rom so the art flows through
  the moved points with no creases.
- ``PointMesh``: points the user places, usually along the object's contour. A thin-plate
  spline carries the art through them exactly, and a point added where the shape already
  passes does not change the shape.

What stays the same between animation frames (a mesh's ``shape``) is cached: for each
coefficient of the mesh, which points of an outline it moves and by how much. A frame then
only pays for multiplying those by the current coefficients.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Any, Protocol

from chareditor.core.geometry.bezier import Cubic, Line, Segment
from chareditor.core.geometry.path import PathData, Subpath
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.skeleton.skinning import split_segment

DEFAULT_ROWS = 3
DEFAULT_COLS = 3
MAX_CELLS = 32
# Longest piece of an outline's segment, as a fraction of a grid cell.
PIECE_OF_CELL = 0.25
DEFAULT_POINTS = 12
MAX_POINTS = 64
CORNER_DEGREES = 30.0
_SINGULAR = 1e-9

type Influence = tuple[tuple[tuple[int, float], ...], ...]


class _Shape(Protocol):
    def longest_piece(self) -> float: ...

    def influence(self, points: Sequence[Point]) -> Influence: ...


class AnyMesh:
    """What every kind of mesh offers. ``offsets`` are in the mesh's own space, and
    ``transform`` takes that to the node's local coordinates, which change when an element
    folds a transform into its geometry."""

    __slots__ = ()
    offsets: tuple[Point, ...]
    transform: Transform

    @property
    def shape(self) -> _Shape:
        """The part of the mesh that stays the same when its points move."""
        raise NotImplementedError

    def coefficients(self) -> tuple[Point, ...]:
        """The numbers that multiply ``shape.influence``, from the offsets."""
        raise NotImplementedError

    def points(self) -> list[Point]:
        """Every point as moved, in the node's local coordinates."""
        raise NotImplementedError

    def offset_at(self, point: Point) -> Point:
        """How far a point in the mesh's space moves."""
        raise NotImplementedError

    def detail(self) -> int:
        """Cells along its longer side: how finely a line must be cut to bend with it."""
        raise NotImplementedError

    def to_dict(self) -> dict[str, Any]:
        raise NotImplementedError

    def is_rest(self) -> bool:
        return all(o.x == 0.0 and o.y == 0.0 for o in self.offsets)

    def transformed(self, t: Transform) -> Any:
        """The mesh after ``t`` changed the node's local coordinates."""
        return replace(self, transform=t @ self.transform)  # type: ignore[type-var]


def _weights(t: float) -> tuple[float, float, float, float]:
    """Catmull-Rom: the curve goes through the two middle values at t = 0 and 1."""
    t2, t3 = t * t, t * t * t
    return (
        -0.5 * t + t2 - 0.5 * t3,
        1.0 - 2.5 * t2 + 1.5 * t3,
        0.5 * t + 2.0 * t2 - 1.5 * t3,
        -0.5 * t2 + 0.5 * t3,
    )


def _cell(value: float, cells: int) -> tuple[int, float]:
    """Cell index and position inside it of ``value`` in [0, 1]; outside, the edge holds."""
    position = max(0.0, min(1.0, value)) * cells
    index = min(int(position), cells - 1)
    return index, position - index


@dataclass(frozen=True, slots=True)
class _GridShape:
    rows: int
    cols: int
    box: BBox

    def longest_piece(self) -> float:
        return min(self.box.width / self.cols, self.box.height / self.rows) * PIECE_OF_CELL

    def influence(self, points: Sequence[Point]) -> Influence:
        rows, cols, box = self.rows, self.cols, self.box
        influence: list[list[tuple[int, float]]] = [[] for _ in range((rows + 1) * (cols + 1))]
        for at, point in enumerate(points):
            col, s = _cell((point.x - box.x) / box.width, cols)
            row, u = _cell((point.y - box.y) / box.height, rows)
            across, down = _weights(s), _weights(u)
            for i, weight_row in enumerate(down):
                r = min(max(row - 1 + i, 0), rows)
                for j, weight_col in enumerate(across):
                    weight = weight_row * weight_col
                    if weight != 0.0:
                        c = min(max(col - 1 + j, 0), cols)
                        influence[r * (cols + 1) + c].append((at, weight))
        return tuple(tuple(i) for i in influence)


@dataclass(frozen=True, slots=True)
class Mesh(AnyMesh):
    """``rows`` by ``cols`` cells over ``box``, with an offset for each of their corners, row
    by row. ``box`` and the offsets are in grid space."""

    rows: int
    cols: int
    box: BBox
    offsets: tuple[Point, ...]
    transform: Transform = field(default_factory=Transform)

    @staticmethod
    def create(box: BBox, rows: int = DEFAULT_ROWS, cols: int = DEFAULT_COLS) -> Mesh:
        rows, cols = _clamped(rows), _clamped(cols)
        width, height = max(box.width, 1e-6), max(box.height, 1e-6)
        rest = BBox(box.x, box.y, width, height)
        return Mesh(rows, cols, rest, (Point(0.0, 0.0),) * ((rows + 1) * (cols + 1)))

    @property
    def shape(self) -> _GridShape:
        return _GridShape(self.rows, self.cols, self.box)

    def coefficients(self) -> tuple[Point, ...]:
        return self.offsets

    def index(self, row: int, col: int) -> int:
        return row * (self.cols + 1) + col

    def rest_point(self, row: int, col: int) -> Point:
        return Point(
            self.box.x + self.box.width * col / self.cols,
            self.box.y + self.box.height * row / self.rows,
        )

    def points(self) -> list[Point]:
        """Every point of the grid as moved, in local coordinates, row by row."""
        return [
            self.transform.map(self.rest_point(r, c) + self.offsets[self.index(r, c)])
            for r in range(self.rows + 1)
            for c in range(self.cols + 1)
        ]

    def offset_at(self, point: Point) -> Point:
        """How far a point in grid space moves."""
        col, s = _cell((point.x - self.box.x) / self.box.width, self.cols)
        row, t = _cell((point.y - self.box.y) / self.box.height, self.rows)
        across, down = _weights(s), _weights(t)
        x = y = 0.0
        for i, weight_row in enumerate(down):
            r = min(max(row - 1 + i, 0), self.rows)
            for j, weight_col in enumerate(across):
                c = min(max(col - 1 + j, 0), self.cols)
                offset = self.offsets[r * (self.cols + 1) + c]
                weight = weight_row * weight_col
                x += weight * offset.x
                y += weight * offset.y
        return Point(x, y)

    def resampled(self, rows: int, cols: int) -> Mesh:
        """The same deformation on a different grid, as near as the new grid allows."""
        new = Mesh.create(self.box, rows, cols)
        offsets = tuple(
            self.offset_at(new.rest_point(r, c))
            for r in range(new.rows + 1)
            for c in range(new.cols + 1)
        )
        return replace(new, offsets=offsets, transform=self.transform)

    def detail(self) -> int:
        return max(self.rows, self.cols)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "rows": self.rows,
            "cols": self.cols,
            "box": [self.box.x, self.box.y, self.box.width, self.box.height],
            "offsets": [[o.x, o.y] for o in self.offsets],
        }
        if not self.transform.is_identity():
            data["transform"] = self.transform.to_list()
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Mesh:
        rows, cols = int(data["rows"]), int(data["cols"])
        offsets = tuple(Point(float(x), float(y)) for x, y in data["offsets"])
        if rows < 1 or cols < 1 or len(offsets) != (rows + 1) * (cols + 1):
            raise ValueError("A mesh needs one offset per point of its grid")
        return Mesh(
            rows,
            cols,
            BBox(*(float(v) for v in data["box"])),
            offsets,
            Transform.from_list(data.get("transform", [1, 0, 0, 1, 0, 0])),
        )


def _clamped(cells: int) -> int:
    return max(1, min(MAX_CELLS, cells))


# --- points the user places -----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Spline:
    """A thin-plate spline through some points, with their coordinates scaled to about -1..1.
    ``inverse`` gives the spline's coefficients from the offsets; None means the points lie on
    a line, or are too few, so a spline does not exist and nearer points simply count more."""

    x: float
    y: float
    scale: float
    inverse: tuple[tuple[float, ...], ...] | None


def _invert(matrix: list[list[float]]) -> tuple[tuple[float, ...], ...] | None:
    """Gauss-Jordan with partial pivoting; None if singular."""
    size = len(matrix)
    rows = [[*row, *(1.0 if i == k else 0.0 for i in range(size))] for k, row in enumerate(matrix)]
    for col in range(size):
        pivot = max(range(col, size), key=lambda r: abs(rows[r][col]))
        if abs(rows[pivot][col]) < _SINGULAR:
            return None
        rows[col], rows[pivot] = rows[pivot], rows[col]
        divisor = rows[col][col]
        lead = [v / divisor for v in rows[col]]
        rows[col] = lead
        for r in range(size):
            factor = rows[r][col]
            if r != col and factor != 0.0:
                rows[r] = [a - factor * b for a, b in zip(rows[r], lead, strict=True)]
    return tuple(tuple(row[size:]) for row in rows)


def _kernel(r2: float) -> float:
    return r2 * math.log(r2) / 2.0 if r2 > 1e-18 else 0.0


@lru_cache(maxsize=256)
def _spline(rest: tuple[Point, ...]) -> _Spline:
    if not rest:
        return _Spline(0.0, 0.0, 1.0, None)
    box = BBox.from_points(list(rest))
    scale = max(box.width, box.height) / 2.0 or 1.0
    cx, cy = box.x + box.width / 2.0, box.y + box.height / 2.0
    points = [((p.x - cx) / scale, (p.y - cy) / scale) for p in rest]
    n = len(points)
    if n < 3:
        return _Spline(cx, cy, scale, None)
    matrix = [[0.0] * (n + 3) for _ in range(n + 3)]
    for i, (xi, yi) in enumerate(points):
        for j, (xj, yj) in enumerate(points):
            matrix[i][j] = _kernel((xi - xj) ** 2 + (yi - yj) ** 2)
        matrix[i][n], matrix[i][n + 1], matrix[i][n + 2] = 1.0, xi, yi
        matrix[n][i], matrix[n + 1][i], matrix[n + 2][i] = 1.0, xi, yi
    return _Spline(cx, cy, scale, _invert(matrix))


@dataclass(frozen=True, slots=True)
class _PointShape:
    rest: tuple[Point, ...]

    def longest_piece(self) -> float:
        box = BBox.from_points(list(self.rest)) if self.rest else BBox(0.0, 0.0, 1.0, 1.0)
        return max(box.width, box.height, 1e-6) / _point_detail(len(self.rest)) * PIECE_OF_CELL

    def basis(self, point: Point) -> list[float]:
        """What each coefficient contributes at ``point``."""
        spline = _spline(self.rest)
        if spline.inverse is None:
            return self._by_distance(point)
        x, y = (point.x - spline.x) / spline.scale, (point.y - spline.y) / spline.scale
        basis = []
        for p in self.rest:
            dx, dy = x - (p.x - spline.x) / spline.scale, y - (p.y - spline.y) / spline.scale
            basis.append(_kernel(dx * dx + dy * dy))
        basis += [1.0, x, y]
        return basis

    def _by_distance(self, point: Point) -> list[float]:
        weights = []
        for p in self.rest:
            d2 = (p.x - point.x) ** 2 + (p.y - point.y) ** 2
            if d2 < 1e-18:
                return [1.0 if q == p else 0.0 for q in self.rest]
            weights.append(1.0 / d2)
        total = sum(weights) or 1.0
        return [w / total for w in weights]

    def influence(self, points: Sequence[Point]) -> Influence:
        spline = _spline(self.rest)
        extra = 0 if spline.inverse is None else 3
        influence: list[list[tuple[int, float]]] = [[] for _ in range(len(self.rest) + extra)]
        for at, point in enumerate(points):
            for k, value in enumerate(self.basis(point)):
                if value != 0.0:
                    influence[k].append((at, value))
        return tuple(tuple(i) for i in influence)


def _point_detail(count: int) -> int:
    return max(2, math.ceil(count / 4))


@lru_cache(maxsize=1024)
def _point_coefficients(rest: tuple[Point, ...], offsets: tuple[Point, ...]) -> tuple[Point, ...]:
    inverse = _spline(rest).inverse
    if inverse is None:
        return offsets
    n = len(offsets)
    result = []
    for row in inverse:
        x = sum(row[j] * offsets[j].x for j in range(n))
        y = sum(row[j] * offsets[j].y for j in range(n))
        result.append(Point(x, y))
    return tuple(result)


@dataclass(frozen=True, slots=True)
class PointMesh(AnyMesh):
    """Points at ``rest`` in the mesh's space, each with its offset. They can be anywhere,
    in any number up to ``MAX_POINTS``, and the shape passes exactly through them."""

    rest: tuple[Point, ...] = ()
    offsets: tuple[Point, ...] = ()
    transform: Transform = field(default_factory=Transform)

    def __post_init__(self) -> None:
        if len(self.rest) != len(self.offsets):
            raise ValueError("A mesh needs one offset per point")

    @staticmethod
    def create(rest: Sequence[Point] = ()) -> PointMesh:
        return PointMesh(tuple(rest), (Point(0.0, 0.0),) * len(rest))

    @property
    def shape(self) -> _PointShape:
        return _PointShape(self.rest)

    def coefficients(self) -> tuple[Point, ...]:
        return _point_coefficients(self.rest, self.offsets)

    def points(self) -> list[Point]:
        return [self.transform.map(p + o) for p, o in zip(self.rest, self.offsets, strict=True)]

    def offset_at(self, point: Point) -> Point:
        x = y = 0.0
        for value, c in zip(self.shape.basis(point), self.coefficients(), strict=True):
            x += value * c.x
            y += value * c.y
        return Point(x, y)

    def rest_of(self, shown: Point) -> Point:
        """The point at rest that the mesh shows at ``shown``, in the mesh's space."""
        rest = shown
        for _ in range(40):
            error = rest + self.offset_at(rest) - shown
            if abs(error.x) + abs(error.y) < 1e-6:
                break
            rest = Point(rest.x - 0.7 * error.x, rest.y - 0.7 * error.y)
        return rest

    def with_rest(self, rest: Sequence[Point]) -> PointMesh:
        """Other points in the same deformation: where they already are in it."""
        points = tuple(rest)
        return replace(self, rest=points, offsets=tuple(self.offset_at(p) for p in points))

    def detail(self) -> int:
        return _point_detail(len(self.rest))

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "points": [[p.x, p.y] for p in self.rest],
            "offsets": [[o.x, o.y] for o in self.offsets],
        }
        if not self.transform.is_identity():
            data["transform"] = self.transform.to_list()
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> PointMesh:
        return PointMesh(
            tuple(Point(float(x), float(y)) for x, y in data["points"]),
            tuple(Point(float(x), float(y)) for x, y in data["offsets"]),
            Transform.from_list(data.get("transform", [1, 0, 0, 1, 0, 0])),
        )


def mesh_from_dict(data: dict[str, Any]) -> AnyMesh:
    return PointMesh.from_dict(data) if "points" in data else Mesh.from_dict(data)


# --- bending -------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _RestOutline:
    """An outline ready to bend: ``points`` are in the mesh's space, for each subpath the
    start, then each cubic's two handles and end."""

    points: tuple[Point, ...]
    subpaths: tuple[tuple[int, bool], ...]  # (cubics, closed) of each subpath
    influence: Influence


@lru_cache(maxsize=2048)
def _rest_outline(outline: PathData, shape: _Shape, transform: Transform) -> _RestOutline:
    longest = shape.longest_piece()
    grid = outline if transform.is_identity() else outline.transformed(transform.inverted())
    points: list[Point] = []
    subpaths: list[tuple[int, bool]] = []
    for subpath in grid.subpaths:
        points.append(subpath.start)
        cubics = 0
        for segment in subpath.segments:
            for piece in split_segment(segment, longest):
                points += [piece.p1, piece.p2, piece.p3]
                cubics += 1
        subpaths.append((cubics, subpath.closed))
    return _RestOutline(tuple(points), tuple(subpaths), shape.influence(points))


def _moved(points: tuple[Point, ...], influence: Influence, mesh: AnyMesh) -> list[Point]:
    """``points`` in the mesh's space after its offsets, in the node's local coordinates."""
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    for coefficient, moved in zip(mesh.coefficients(), influence, strict=True):
        ox, oy = coefficient
        if ox or oy:
            for at, weight in moved:
                xs[at] += weight * ox
                ys[at] += weight * oy
    t = mesh.transform
    if t.is_identity():
        return [Point(x, y) for x, y in zip(xs, ys, strict=True)]
    return [t.map((x, y)) for x, y in zip(xs, ys, strict=True)]


@lru_cache(maxsize=512)
def _rest_points(
    points: tuple[Point, ...], shape: _Shape, transform: Transform
) -> tuple[tuple[Point, ...], Influence]:
    inverse = transform.inverted()
    grid = points if transform.is_identity() else tuple(inverse.map(p) for p in points)
    return grid, shape.influence(grid)


@lru_cache(maxsize=512)
def deform_points(points: tuple[Point, ...], mesh: AnyMesh) -> tuple[Point, ...]:
    """``points`` (in the node's local coordinates) moved by ``mesh``."""
    grid, influence = _rest_points(points, mesh.shape, mesh.transform)
    return tuple(_moved(grid, influence, mesh))


@lru_cache(maxsize=1024)
def deform_outline(outline: PathData, mesh: AnyMesh) -> PathData:
    """``outline`` (in the node's local coordinates) bent by ``mesh``."""
    rest = _rest_outline(outline, mesh.shape, mesh.transform)
    final = _moved(rest.points, rest.influence, mesh)
    subpaths: list[Subpath] = []
    at = 0
    for cubics, closed in rest.subpaths:
        start = current = final[at]
        at += 1
        segments = []
        for _ in range(cubics):
            end = final[at + 2]
            segments.append(Cubic(current, final[at], final[at + 1], end))
            current = end
            at += 3
        subpaths.append(Subpath(start, tuple(segments), closed))
    return PathData(tuple(subpaths))


# --- points along a contour ------------------------------------------------------------


def _segments_of(subpath: Subpath) -> list[Segment]:
    segments = [s for s in subpath.segments if s.length() > 1e-9]
    if subpath.closed and segments and segments[-1].end.distance_to(subpath.start) > 1e-9:
        segments.append(Line(segments[-1].end, subpath.start))
    return segments


def _is_corner(before: Segment, after: Segment) -> bool:
    a, b = before.tangent_at(1.0), after.tangent_at(0.0)
    turn = abs(math.atan2(a.x * b.y - a.y * b.x, a.x * b.x + a.y * b.y))
    return math.degrees(turn) > CORNER_DEGREES


def _at_length(segments: list[Segment], lengths: list[float], position: float) -> Point:
    for segment, length in zip(segments, lengths, strict=True):
        if position <= length:
            samples = segment.flatten(max(length / 256.0, 1e-4))
            walked = 0.0
            for a, b in itertools.pairwise(samples):
                step = a.distance_to(b)
                if walked + step >= position and step > 0.0:
                    u = (position - walked) / step
                    return Point(a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u)
                walked += step
            return segment.end
        position -= length
    return segments[-1].end


def _share_out(count: int, sizes: list[float]) -> list[int]:
    """``count`` split in proportion to ``sizes``, by largest remainder."""
    total = sum(sizes) or 1.0
    exact = [count * s / total for s in sizes]
    shares = [math.floor(e) for e in exact]
    order = sorted(range(len(sizes)), key=lambda i: exact[i] - shares[i], reverse=True)
    for i in order[: count - sum(shares)]:
        shares[i] += 1
    return shares


def _sample(subpath: Subpath, count: int) -> list[Point]:
    """``count`` points along a subpath: on its corners first, the rest evenly between them."""
    segments = _segments_of(subpath)
    if not segments or count <= 0:
        return []
    lengths = [s.length() for s in segments]
    total = sum(lengths)
    closed = subpath.closed
    corners: list[float] = []
    walked = 0.0
    for i, segment in enumerate(segments):
        before = segments[i - 1] if i > 0 or closed else None
        if before is None or _is_corner(before, segment):
            corners.append(walked)
        walked += lengths[i]
    if not closed:
        corners.append(total)
    if not corners:
        ends = count if closed else count - 1
        spots = [total * k / max(ends, 1) for k in range(count)]
        return [_at_length(segments, lengths, s) for s in spots]
    if len(corners) >= count:
        chosen = [corners[k * len(corners) // count] for k in range(count)]
        return [_at_length(segments, lengths, s) for s in chosen]
    spans = (
        list(itertools.pairwise([*corners, corners[0] + total]))
        if closed
        else list(itertools.pairwise(corners))
    )
    extra = _share_out(count - len(corners), [b - a for a, b in spans])
    spots = []
    for (a, b), more in zip(spans, extra, strict=True):
        spots += [a + (b - a) * k / (more + 1) for k in range(more + 1)]
    if not closed:
        spots.append(total)
    return [_at_length(segments, lengths, s % total if closed else s) for s in spots]


def _inside(point: Point, polygon: list[Point]) -> bool:
    crossings = False
    for a, b in itertools.pairwise([*polygon, polygon[0]]):
        crosses = (a.y > point.y) != (b.y > point.y)
        if crosses and point.x < a.x + (point.y - a.y) * (b.x - a.x) / (b.y - a.y):
            crossings = not crossings
    return crossings


def contour_samples(data: PathData, count: int) -> list[Point]:
    """``count`` points along the outer contours of ``data``, shared out by length; holes
    get none."""
    subpaths = [s for s in data.subpaths if s.segments]
    polygons = [s.flatten(1.0) for s in subpaths]
    outer = [
        s
        for i, s in enumerate(subpaths)
        if not any(
            j != i and other.closed and len(polygons[j]) > 2 and _inside(s.start, polygons[j])
            for j, other in enumerate(subpaths)
        )
    ]
    if not outer:
        return []
    shares = _share_out(count, [s.length() for s in outer])
    return [p for s, share in zip(outer, shares, strict=True) for p in _sample(s, share)]
