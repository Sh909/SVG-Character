"""Smooth bindings: outlines bent by several bones (linear blend skinning).

Each point of an outline follows a weighted mix of its bones' pose deltas, the
same deltas rigid bindings use. Weights come from the distance to each bone at
rest and are never stored, so editing the art or a bone at rest cannot leave them
stale. Segments are split into short cubics first: moving only a rectangle's four
corners could not bend it in the middle. Nothing here changes the stored art.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

from chareditor.core.geometry.bezier import Cubic, Segment
from chareditor.core.geometry.path import PathData, Subpath
from chareditor.core.geometry.transform import Point, Transform

type Capsule = tuple[Point, Point]  # a bone at rest: from its origin to its tip
type Weights = tuple[tuple[int, float], ...]  # (index of the bone, weight)

# Higher: a bone rules its neighbourhood more sharply, so joints bend in less space.
FALLOFF = 4.0
MAX_INFLUENCES = 4
MIN_DISTANCE = 1e-3
# Longest piece of a segment, as a fraction of the shortest bone; and most pieces.
PIECE_OF_BONE = 0.25
MAX_PIECES = 32


def distance_to_segment(point: Point, capsule: Capsule) -> float:
    a, b = capsule
    dx, dy = b.x - a.x, b.y - a.y
    squared = dx * dx + dy * dy
    t = 0.0
    if squared > 0.0:
        t = max(0.0, min(1.0, ((point.x - a.x) * dx + (point.y - a.y) * dy) / squared))
    return math.hypot(point.x - (a.x + t * dx), point.y - (a.y + t * dy))


def weights_at(point: Point, capsules: Sequence[Capsule]) -> Weights:
    """The bones that rule ``point`` with their weights, which add up to 1."""
    raw = [
        (index, 1.0 / max(distance_to_segment(point, capsule), MIN_DISTANCE) ** FALLOFF)
        for index, capsule in enumerate(capsules)
    ]
    raw.sort(key=lambda pair: pair[1], reverse=True)
    kept = raw[:MAX_INFLUENCES]
    total = sum(weight for _index, weight in kept)
    return tuple((index, weight / total) for index, weight in kept)


def _pieces(cubic: Cubic, count: int) -> list[Cubic]:
    """``cubic`` in ``count`` pieces of equal parameter range."""
    pieces: list[Cubic] = []
    rest = cubic
    for k in range(count, 1, -1):
        left, rest = rest.split(1.0 / k)
        pieces.append(left)
    pieces.append(rest)
    return pieces


def split_segment(segment: Segment, longest: float) -> list[Cubic]:
    """``segment`` as cubics no longer than ``longest``, up to ``MAX_PIECES``."""
    count = math.ceil(segment.length() / longest) if longest > 0.0 else 1
    return _pieces(segment.to_cubic(), max(1, min(count, MAX_PIECES)))


@dataclass(frozen=True, slots=True)
class RestSkin:
    """An outline ready to deform: its points (for each subpath the start, then the two
    handles and the end of each cubic), the weights of each, and how they are grouped."""

    points: tuple[Point, ...]
    weights: tuple[Weights, ...]
    # (cubics, closed) of each subpath.
    shape: tuple[tuple[int, bool], ...]


@lru_cache(maxsize=1024)
def rest_skin(outline: PathData, capsules: tuple[Capsule, ...]) -> RestSkin:
    """Subdivide ``outline`` and weigh its points (both in document space at rest)."""
    lengths = [a.distance_to(b) for a, b in capsules if a.distance_to(b) > 0.0]
    longest_piece = min(lengths, default=1.0) * PIECE_OF_BONE
    points: list[Point] = []
    shape: list[tuple[int, bool]] = []
    for subpath in outline.subpaths:
        points.append(subpath.start)
        cubics = 0
        for segment in subpath.segments:
            for piece in split_segment(segment, longest_piece):
                points += [piece.p1, piece.p2, piece.p3]
                cubics += 1
        shape.append((cubics, subpath.closed))
    weights = tuple(weights_at(point, capsules) for point in points)
    return RestSkin(tuple(points), weights, tuple(shape))


def deform(skin: RestSkin, deltas: Sequence[Transform]) -> PathData:
    """The outline of ``skin`` with each bone moved by its delta (in ``capsules`` order)."""
    matrices = [(t.a, t.b, t.c, t.d, t.e, t.f) for t in deltas]
    moved: list[Point] = []
    for point, weights in zip(skin.points, skin.weights, strict=True):
        x = y = 0.0
        for index, weight in weights:
            a, b, c, d, e, f = matrices[index]
            x += weight * (a * point.x + c * point.y + e)
            y += weight * (b * point.x + d * point.y + f)
        moved.append(Point(x, y))
    subpaths: list[Subpath] = []
    at = 0
    for cubics, closed in skin.shape:
        start = current = moved[at]
        at += 1
        segments = []
        for _ in range(cubics):
            end = moved[at + 2]
            segments.append(Cubic(current, moved[at], moved[at + 1], end))
            current = end
            at += 3
        subpaths.append(Subpath(start, tuple(segments), closed))
    return PathData(tuple(subpaths))
