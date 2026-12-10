"""Path operations on ``PathData``: split, intersect, cut and simplify.

Modelled on Inkscape's path commands (reimplemented, see ``docs/decisions.md``):

- ``break_apart`` puts every subpath in its own path (Path ▸ Break Apart);
- ``split_islands`` keeps holes with the outline that contains them (Inkscape's
  ``split_non_intersecting_paths``, used by Division);
- ``segment_intersections`` finds crossings by recursive subdivision of the
  control boxes (2geom uses Bézier clipping; subdivision is simpler and exact
  enough for editing);
- ``cut_subpaths`` splits subpaths at the points where a cutter crosses them
  (Path ▸ Cut Path, livarot's ``bool_op_slice``);
- ``simplify`` refits each run between corners with Schneider's algorithm
  (Inkscape uses livarot's ``Simplify`` with a threshold relative to the
  selection size);
- ``fracture`` and ``region_at`` give the pieces used by the Shape Builder and
  the area filled by the Paint Bucket. Inkscape's bucket traces a rendered
  bitmap; working on the vector outlines keeps the result exact and with few
  nodes, which suits game assets.
"""

from __future__ import annotations

import math

from chareditor.core.geometry.bezier import Cubic, Line, Segment
from chareditor.core.geometry.boolean import BooleanOp, boolean
from chareditor.core.geometry.fitting import fit_curve_with_tangents
from chareditor.core.geometry.path import NodeType, PathData, Subpath
from chareditor.core.geometry.transform import BBox, Point

# --- break apart / islands ------------------------------------------------------------


def break_apart(data: PathData) -> list[PathData]:
    """One ``PathData`` per subpath."""
    return [PathData((sp,)) for sp in data.subpaths]


def _polygon(sp: Subpath) -> list[Point]:
    return sp.flatten(0.1)


def _signed_area(poly: list[Point]) -> float:
    total = 0.0
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        total += p.x * q.y - q.x * p.y
    return total / 2


def _winding(poly: list[Point], p: Point) -> int:
    """Winding number of the closed polygon around ``p``."""
    w = 0
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        cross = (b.x - a.x) * (p.y - a.y) - (p.x - a.x) * (b.y - a.y)
        if a.y <= p.y < b.y and cross > 0:
            w += 1
        elif b.y <= p.y < a.y and cross < 0:
            w -= 1
    return w


def _inside(inner: list[Point], outer: list[Point]) -> bool:
    """True if ``inner`` lies inside ``outer`` (tested on a vertex not on its border)."""
    # A vertex on the border can give 0, so any vertex inside is enough.
    return any(_winding(outer, p) != 0 for p in inner)


def split_islands(data: PathData) -> list[PathData]:
    """Split into connected filled regions, keeping each hole with its outline.

    Nesting is computed from containment: a subpath inside an odd number of
    others is a hole of the smallest one containing it; any other subpath
    starts a new region (also islands drawn inside holes).
    """
    sps = list(data.subpaths)
    polys = [_polygon(sp) for sp in sps]
    areas = [abs(_signed_area(p)) for p in polys]
    parents: list[int | None] = []
    depths: list[int] = []
    for i, poly in enumerate(polys):
        containers = [
            j for j in range(len(sps)) if j != i and areas[j] > areas[i] and _inside(poly, polys[j])
        ]
        depths.append(len(containers))
        parents.append(min(containers, key=areas.__getitem__) if containers else None)
    regions: dict[int, list[Subpath]] = {}
    order: list[int] = []
    for i in sorted(range(len(sps)), key=lambda k: depths[k]):
        parent = parents[i]
        if depths[i] % 2 == 1 and parent is not None:
            # Holes attach to the region of their direct container.
            root = parent
            while root not in regions:
                parent_of_root = parents[root]
                assert parent_of_root is not None
                root = parent_of_root
            regions[root].append(sps[i])
        else:
            regions[i] = [sps[i]]
            order.append(i)
    return [PathData(tuple(regions[i])) for i in sorted(order)]


# --- intersections --------------------------------------------------------------------

_INTERSECT_TOL = 1e-6
_MAX_DEPTH = 40
_MAX_RESULTS = 256


def _overlap(a: BBox, b: BBox, eps: float) -> bool:
    return (
        a.x <= b.right + eps
        and b.x <= a.right + eps
        and a.y <= b.bottom + eps
        and b.y <= a.bottom + eps
    )


def _line_line(a: Line, b: Line) -> list[tuple[float, float]]:
    d1, d2 = a.p1 - a.p0, b.p1 - b.p0
    denom = d1.x * d2.y - d1.y * d2.x
    if abs(denom) < 1e-12:
        return []  # parallel or collinear: no single crossing point
    w = b.p0 - a.p0
    t = (w.x * d2.y - w.y * d2.x) / denom
    u = (w.x * d1.y - w.y * d1.x) / denom
    eps = 1e-9
    if -eps <= t <= 1 + eps and -eps <= u <= 1 + eps:
        return [(min(max(t, 0.0), 1.0), min(max(u, 0.0), 1.0))]
    return []


def segment_intersections(a: Segment, b: Segment) -> list[tuple[float, float]]:
    """Parameters ``(ta, tb)`` where ``a`` and ``b`` cross, sorted by ``ta``."""
    if isinstance(a, Line) and isinstance(b, Line):
        return _line_line(a, b)
    found: list[tuple[float, float]] = []

    def size(s: Segment) -> float:
        box = s.control_bbox()
        return max(box.width, box.height)

    def rec(
        sa: Segment, a0: float, a1: float, sb: Segment, b0: float, b1: float, depth: int
    ) -> None:
        if len(found) >= _MAX_RESULTS:
            return
        if not _overlap(sa.control_bbox(), sb.control_bbox(), _INTERSECT_TOL):
            return
        small_a, small_b = size(sa) <= _INTERSECT_TOL, size(sb) <= _INTERSECT_TOL
        if depth >= _MAX_DEPTH or (small_a and small_b):
            found.append(((a0 + a1) / 2, (b0 + b1) / 2))
            return
        if isinstance(sa, Line) and isinstance(sb, Line):
            for ta, tb in _line_line(sa, sb):
                found.append((a0 + (a1 - a0) * ta, b0 + (b1 - b0) * tb))
            return
        am, bm = (a0 + a1) / 2, (b0 + b1) / 2
        parts_a = (
            [(sa, a0, a1)] if small_a else list(zip(sa.split(0.5), (a0, am), (am, a1), strict=True))
        )
        parts_b = (
            [(sb, b0, b1)] if small_b else list(zip(sb.split(0.5), (b0, bm), (bm, b1), strict=True))
        )
        for pa, pa0, pa1 in parts_a:
            for pb, pb0, pb1 in parts_b:
                rec(pa, pa0, pa1, pb, pb0, pb1, depth + 1)

    rec(a, 0.0, 1.0, b, 0.0, 1.0, 0)
    found.sort()
    result: list[tuple[float, float]] = []
    for ta, tb in found:
        if result and abs(ta - result[-1][0]) < 1e-4 and abs(tb - result[-1][1]) < 1e-4:
            continue
        result.append((ta, tb))
    return result


# --- cut ------------------------------------------------------------------------------

_END_EPS = 1e-6


def _cut_positions(sp: Subpath, cutter: PathData) -> list[float]:
    """Sorted global positions ``segment_index + t`` where ``cutter`` crosses ``sp``."""
    positions: set[float] = set()
    for index, seg in enumerate(sp.segments):
        box = seg.control_bbox()
        for csp in cutter.subpaths:
            for cseg in csp.segments:
                if not _overlap(box, cseg.control_bbox(), _INTERSECT_TOL):
                    continue
                for t, _ in segment_intersections(seg, cseg):
                    positions.add(round(index + t, 9))
    count = len(sp.segments)
    cleaned: list[float] = []
    for pos in sorted(positions):
        pos = 0.0 if pos >= count - _END_EPS and sp.closed else pos
        if cleaned and abs(pos - cleaned[-1]) < 1e-6:
            continue
        cleaned.append(pos)
    if sp.closed:
        return sorted(set(cleaned))
    # Cuts at the ends of an open subpath change nothing.
    return [p for p in cleaned if _END_EPS < p < count - _END_EPS]


def _pieces(sp: Subpath, cuts: list[float]) -> list[list[Segment]]:
    """Segments between consecutive cut positions."""
    by_segment: dict[int, list[float]] = {}
    for pos in cuts:
        index = math.floor(pos)
        t = pos - index
        if t > 1 - _END_EPS:
            index, t = index + 1, 0.0
        by_segment.setdefault(index, []).append(t)
    pieces: list[list[Segment]] = [[]]
    for index, seg in enumerate(sp.segments):
        rest, done = seg, 0.0
        for t in sorted(by_segment.get(index, [])):
            if t <= _END_EPS:  # cut at the node before this segment
                pieces.append([])
                continue
            head, rest = rest.split((t - done) / (1 - done))
            pieces[-1].append(head)
            pieces.append([])
            done = t
        pieces[-1].append(rest)
    pieces = [p for p in pieces if p]
    cut_at_start = any(t <= _END_EPS for t in by_segment.get(0, []))
    if sp.closed and len(pieces) > 1 and not cut_at_start:
        # The run through the start node continues into the first one.
        pieces[0] = pieces.pop() + pieces[0]
    return pieces


def cut_subpaths(data: PathData, cutter: PathData) -> list[Subpath] | None:
    """Open subpaths of ``data`` cut where ``cutter`` crosses it, or ``None`` when
    the cutter does not cross it. Uncut subpaths are returned unchanged."""
    result: list[Subpath] = []
    any_cut = False
    for sp in data.subpaths:
        cuts = _cut_positions(sp, cutter) if sp.segments else []
        if not cuts:
            result.append(sp)
            continue
        any_cut = True
        for segments in _pieces(sp, cuts):
            result.append(Subpath(segments[0].start, tuple(segments), False).with_inferred_types())
    return result if any_cut else None


# --- simplify -------------------------------------------------------------------------

CORNER_ANGLE = math.radians(30)


def _turn(seg_in: Segment, seg_out: Segment) -> float:
    a, b = seg_in.tangent_at(1.0), seg_out.tangent_at(0.0)
    if a.length() < 1e-12 or b.length() < 1e-12:
        return math.pi
    return abs(math.atan2(a.x * b.y - a.y * b.x, a.x * b.x + a.y * b.y))


def _runs(sp: Subpath) -> tuple[list[list[Segment]], bool]:
    """Runs of segments between corners; the flag says the subpath has none
    (a smooth closed loop)."""
    segs = list(sp.segments)
    n = len(segs)
    corner = [False] * n  # corner at the start of segment i
    for i in range(n):
        if i == 0 and not sp.closed:
            corner[i] = True
            continue
        corner[i] = _turn(segs[i - 1], segs[i]) > CORNER_ANGLE
    if not any(corner):
        return [segs], True
    first = corner.index(True)
    rotated = segs[first:] + segs[:first] if sp.closed else segs
    flags = corner[first:] + corner[:first] if sp.closed else corner
    runs: list[list[Segment]] = []
    for seg, starts in zip(rotated, flags, strict=True):
        if starts or not runs:
            runs.append([])
        runs[-1].append(seg)
    return runs, False


def _samples(run: list[Segment], tolerance: float) -> list[Point]:
    pts = [run[0].start]
    for seg in run:
        pts += seg.flatten(tolerance)[1:]
    return pts


def _unit(v: Point) -> Point:
    length = v.length()
    return v * (1 / length) if length > 1e-12 else Point(0.0, 0.0)


def _is_straight(points: list[Point], tolerance: float) -> bool:
    a, b = points[0], points[-1]
    if a.distance_to(b) < 1e-12:
        return False
    return all(Line(a, b).distance_to(p) <= tolerance for p in points)


def _fit_run(run: list[Segment], tolerance: float, t1: Point, t2: Point) -> list[Segment]:
    points = _samples(run, tolerance / 10)
    if _is_straight(points, tolerance):
        return [Line(points[0], points[-1])]
    cubics: list[Cubic] = fit_curve_with_tangents(points, t1, t2, tolerance)
    return list(cubics) or list(run)


def simplify_subpath(sp: Subpath, tolerance: float) -> Subpath:
    if len(sp.segments) < 2:
        return sp
    runs, smooth_loop = _runs(sp)
    segments: list[Segment] = []
    corner_starts: list[bool] = []
    for run in runs:
        if smooth_loop:
            seam = _unit(run[0].tangent_at(0.0) + run[-1].tangent_at(1.0))
            t1, t2 = seam, -seam
        else:
            t1, t2 = _unit(run[0].tangent_at(0.0)), -_unit(run[-1].tangent_at(1.0))
        fitted = _fit_run(run, tolerance, t1, t2)
        corner_starts += [not smooth_loop] + [False] * (len(fitted) - 1)
        segments += fitted
    start = segments[0].start
    result = Subpath(start, tuple(segments), sp.closed).with_inferred_types()
    count = result.node_count
    types = [
        NodeType.CORNER if i < len(corner_starts) and corner_starts[i] else result.node_type(i)
        for i in range(count)
    ]
    if not sp.closed:
        types[-1] = NodeType.CORNER
    return Subpath(start, result.segments, sp.closed, tuple(types))


def simplify(data: PathData, tolerance: float) -> PathData:
    """Fewer nodes within ``tolerance`` of the original shape; corners are kept."""
    return PathData(tuple(simplify_subpath(sp, tolerance) for sp in data.subpaths))


# --- regions (shape builder, paint bucket, eraser) -------------------------------------


def contains_point(data: PathData, p: Point) -> bool:
    """True if ``p`` is inside the filled area (nonzero rule; open subpaths are
    closed implicitly, as when filling)."""
    winding = 0
    for sp in data.subpaths:
        if sp.segments:
            winding += _winding(_polygon(sp), p)
    return winding != 0


def fracture[K](operands: list[tuple[PathData, K]]) -> list[tuple[PathData, K]]:
    """Split overlapping shapes into the pieces their outlines form (Inkscape's
    "fracture", the base of the Shape Builder).

    ``operands`` go bottom first; each piece carries the key of the topmost
    operand that covers it. Pieces are connected regions (holes included).
    """
    pieces: list[tuple[PathData, K]] = []
    covered = PathData()
    for shape, key in operands:
        if shape.is_empty():
            continue
        next_pieces: list[tuple[PathData, K]] = []
        for piece, piece_key in pieces:
            inside = boolean(BooleanOp.INTERSECTION, piece, shape)
            outside = boolean(BooleanOp.DIFFERENCE, piece, shape)
            next_pieces += [(d, key) for d in [inside] if not d.is_empty()]
            next_pieces += [(d, piece_key) for d in [outside] if not d.is_empty()]
        rest = boolean(BooleanOp.DIFFERENCE, shape, covered) if pieces else shape
        if not rest.is_empty():
            next_pieces.append((rest, key))
        covered = boolean(BooleanOp.UNION, covered, shape) if pieces else shape
        pieces = next_pieces
    return [(island, key) for data, key in pieces for island in split_islands(data)]


def component_at(data: PathData, p: Point) -> PathData | None:
    """The connected region of ``data`` that contains ``p``."""
    for island in split_islands(data):
        if contains_point(island, p):
            return island
    return None


def region_at(p: Point, shapes: list[PathData], bounds: PathData) -> PathData | None:
    """The visible area around ``p`` (Paint Bucket).

    ``shapes`` are the painted areas (fills and strokes), bottom first. If ``p``
    is on one of them, the region is the visible part of the topmost one there;
    otherwise it is the empty space around ``p`` inside ``bounds``. ``None``
    when nothing encloses ``p``.
    """
    top = next((i for i in range(len(shapes) - 1, -1, -1) if contains_point(shapes[i], p)), None)
    if top is None:
        area, above = bounds, shapes
    else:
        area, above = shapes[top], shapes[top + 1 :]
    for shape in above:
        if not shape.is_empty():
            area = boolean(BooleanOp.DIFFERENCE, area, shape)
    return component_at(area, p)
