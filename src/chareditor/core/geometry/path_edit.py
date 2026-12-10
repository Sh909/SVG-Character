"""Node editing operations on ``PathData`` (pure functions, used by the node tool).

Nodes are addressed by ``NodeRef = (subpath index, node index)``. Each
operation returns a new ``PathData`` (and, when it changes the structure, the
refs of the nodes that should be selected afterwards).

Internally a subpath being edited becomes a list of ``EditNode`` (position plus
incoming/outgoing handles, as in Inkscape's node editor). A segment is a line
when both of its handles are ``None`` and a cubic otherwise; quadratics turn
into (exactly equivalent) cubics only when their subpath is edited.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Literal

from chareditor.core.geometry.bezier import Cubic, Line, Quadratic, Segment, lerp
from chareditor.core.geometry.fitting import fit_cubic_refined
from chareditor.core.geometry.path import NodeType, PathData, Subpath
from chareditor.core.geometry.transform import Point

type NodeRef = tuple[int, int]
type HandleSide = Literal["in", "out"]

_SAMPLES_PER_SEGMENT = 8


def _unit(v: Point) -> Point:
    n = v.length()
    return Point(v.x / n, v.y / n) if n > 1e-12 else Point(0.0, 0.0)


def _dot(a: Point, b: Point) -> float:
    return a.x * b.x + a.y * b.y


@dataclass(eq=False)
class EditNode:
    pos: Point
    handle_in: Point | None = None
    handle_out: Point | None = None
    type: NodeType = NodeType.CORNER

    def translate(self, d: Point) -> None:
        self.pos = self.pos + d
        if self.handle_in is not None:
            self.handle_in = self.handle_in + d
        if self.handle_out is not None:
            self.handle_out = self.handle_out + d

    def handle(self, side: HandleSide) -> Point | None:
        return self.handle_in if side == "in" else self.handle_out

    def set_handle(self, side: HandleSide, value: Point | None) -> None:
        if side == "in":
            self.handle_in = value
        else:
            self.handle_out = value

    def copy(self) -> EditNode:
        return replace(self)

    def reversed(self) -> EditNode:
        return EditNode(self.pos, self.handle_out, self.handle_in, self.type)


def segment_between(a: EditNode, b: EditNode) -> Segment:
    if a.handle_out is None and b.handle_in is None:
        return Line(a.pos, b.pos)
    return Cubic(a.pos, a.handle_out or a.pos, b.handle_in or b.pos, b.pos)


@dataclass(eq=False)
class EditSubpath:
    nodes: list[EditNode]
    closed: bool = False

    @staticmethod
    def from_subpath(sp: Subpath) -> EditSubpath:
        nodes = [EditNode(p, type=sp.node_type(i)) for i, p in enumerate(sp.nodes())]
        n = len(nodes)
        for i, seg in enumerate(sp.segments):
            a, b = i, (i + 1) % n
            cubic = seg.to_cubic() if isinstance(seg, Quadratic) else seg
            if isinstance(cubic, Cubic):
                nodes[a].handle_out = cubic.p1
                nodes[b].handle_in = cubic.p2
        return EditSubpath(nodes, sp.closed)

    def to_subpath(self) -> Subpath:
        nodes = self.nodes
        segments = [segment_between(a, b) for a, b in itertools.pairwise(nodes)]
        if self.closed and len(nodes) >= 2:
            segments.append(segment_between(nodes[-1], nodes[0]))
        elif self.closed and nodes[0].handle_out is not None:
            segments.append(segment_between(nodes[0], nodes[0]))
        types = tuple(n.type for n in nodes)
        return Subpath(nodes[0].pos, tuple(segments), self.closed, types)

    def prev(self, i: int) -> int | None:
        if i > 0:
            return i - 1
        return len(self.nodes) - 1 if self.closed and len(self.nodes) > 1 else None

    def next(self, i: int) -> int | None:
        if i < len(self.nodes) - 1:
            return i + 1
        return 0 if self.closed and len(self.nodes) > 1 else None

    def is_end(self, i: int) -> bool:
        return not self.closed and (i == 0 or i == len(self.nodes) - 1)

    def reversed(self) -> EditSubpath:
        return EditSubpath([n.reversed() for n in reversed(self.nodes)], self.closed)


class _Editor:
    """Converts subpaths lazily and tracks node identity across structural edits."""

    def __init__(self, data: PathData) -> None:
        self.items: list[Subpath | EditSubpath] = list(data.subpaths)

    def edit(self, s: int) -> EditSubpath:
        item = self.items[s]
        if isinstance(item, Subpath):
            item = EditSubpath.from_subpath(item)
            self.items[s] = item
        return item

    def node(self, ref: NodeRef) -> EditNode:
        return self.edit(ref[0]).nodes[ref[1]]

    def nodes(self, refs: Iterable[NodeRef]) -> list[EditNode]:
        return [self.node(r) for r in refs]

    def result(self) -> PathData:
        subpaths = [i.to_subpath() if isinstance(i, EditSubpath) else i for i in self.items]
        return PathData(tuple(subpaths))

    def refs_of(self, nodes: Iterable[EditNode]) -> set[NodeRef]:
        wanted = {id(n) for n in nodes}
        refs: set[NodeRef] = set()
        for s, item in enumerate(self.items):
            if isinstance(item, EditSubpath):
                refs |= {(s, i) for i, n in enumerate(item.nodes) if id(n) in wanted}
        return refs


def _by_subpath(refs: Iterable[NodeRef]) -> dict[int, set[int]]:
    result: dict[int, set[int]] = {}
    for s, i in refs:
        result.setdefault(s, set()).add(i)
    return result


# --- queries ---------------------------------------------------------------------


def node_handles(data: PathData, ref: NodeRef) -> tuple[Point | None, Point | None]:
    """(incoming, outgoing) handle of a node; ``None`` on straight sides."""
    sp = data.subpaths[ref[0]]
    seg_in, seg_out = sp.segment_in(ref[1]), sp.segment_out(ref[1])
    h_in = h_out = None
    if seg_in is not None and not isinstance(seg_in, Line):
        h_in = seg_in.to_cubic().p2
    if seg_out is not None and not isinstance(seg_out, Line):
        h_out = seg_out.to_cubic().p1
    return h_in, h_out


def all_refs(data: PathData) -> set[NodeRef]:
    return {(s, i) for s, sp in enumerate(data.subpaths) for i in range(sp.node_count)}


# --- moving ------------------------------------------------------------------------


def move_nodes(data: PathData, refs: Iterable[NodeRef], delta: Point) -> PathData:
    ed = _Editor(data)
    for node in ed.nodes(set(refs)):
        node.translate(delta)
    return ed.result()


def _apply_handle(sub: EditSubpath, i: int, side: HandleSide, pos: Point) -> None:
    """Set a handle and update the opposite one according to the node type."""
    node = sub.nodes[i]
    other: HandleSide = "out" if side == "in" else "in"
    if node.type == NodeType.AUTO:
        node.type = NodeType.SMOOTH
    if node.type in (NodeType.SMOOTH, NodeType.SYMMETRIC):
        opposite = node.handle(other)
        neighbour = sub.next(i) if other == "out" else sub.prev(i)
        v = pos - node.pos
        if opposite is None and neighbour is not None:
            # Smooth next to a straight segment: the handle slides along the line.
            direction = _unit(node.pos - sub.nodes[neighbour].pos)
            pos = node.pos + direction * max(0.0, _dot(v, direction))
        elif opposite is not None and v.length() > 1e-12:
            if node.type == NodeType.SYMMETRIC:
                node.set_handle(other, node.pos - v)
            else:
                length = opposite.distance_to(node.pos)
                node.set_handle(other, node.pos - _unit(v) * length)
    node.set_handle(side, pos)


def move_handle(data: PathData, ref: NodeRef, side: HandleSide, pos: Point) -> PathData:
    ed = _Editor(data)
    _apply_handle(ed.edit(ref[0]), ref[1], side, pos)
    return ed.result()


def drag_segment(data: PathData, s: int, seg_index: int, t: float, delta: Point) -> PathData:
    """Reshape a segment so its point at ``t`` moves by ``delta`` (lines become curves)."""
    ed = _Editor(data)
    sub = ed.edit(s)
    a = seg_index
    b = sub.next(a)
    if b is None:
        return data
    na, nb = sub.nodes[a], sub.nodes[b]
    if na.handle_out is None and nb.handle_in is None:
        na.handle_out = lerp(na.pos, nb.pos, 1 / 3)
        nb.handle_in = lerp(na.pos, nb.pos, 2 / 3)
    h1 = na.handle_out or na.pos
    h2 = nb.handle_in or nb.pos
    t = min(0.95, max(0.05, t))
    # Share the displacement between both handles: the handle nearer to the
    # grabbed point takes more of it. B(t) moves by 3(1-t)²t·o1 + 3(1-t)t²·o2 = delta.
    w = min(1.0, max(0.0, (t - 1 / 6) * 1.5))
    o1 = delta * ((1 - w) / (3 * t * (1 - t) ** 2))
    o2 = delta * (w / (3 * t * t * (1 - t)))
    _apply_handle(sub, a, "out", h1 + o1)
    _apply_handle(sub, b, "in", h2 + o2)
    return ed.result()


# --- node types -------------------------------------------------------------------


def _make_smooth(sub: EditSubpath, i: int, node_type: NodeType) -> None:
    node = sub.nodes[i]
    p, n = sub.prev(i), sub.next(i)
    if p is None or n is None:
        return
    prev, nxt = sub.nodes[p], sub.nodes[n]
    h_in, h_out = node.handle_in, node.handle_out
    if node_type == NodeType.AUTO or (h_in is None and h_out is None):
        # Tangent parallel to prev→next, handles a third of each neighbour distance.
        direction = _unit(nxt.pos - prev.pos)
        node.handle_in = node.pos - direction * (node.pos.distance_to(prev.pos) / 3)
        node.handle_out = node.pos + direction * (node.pos.distance_to(nxt.pos) / 3)
        if prev.handle_out is None:
            prev.handle_out = lerp(prev.pos, node.pos, 1 / 3)
        if nxt.handle_in is None:
            nxt.handle_in = lerp(nxt.pos, node.pos, 1 / 3)
    elif h_in is None or h_out is None:
        # One straight side: align the curve handle with the line.
        line_end = prev if h_in is None else nxt
        direction = _unit(node.pos - line_end.pos)
        handle = h_out if h_in is None else h_in
        assert handle is not None
        node.set_handle(
            "out" if h_in is None else "in",
            node.pos + direction * handle.distance_to(node.pos),
        )
    else:
        direction = _unit(h_out - h_in)
        if direction == Point(0.0, 0.0):
            direction = _unit(nxt.pos - prev.pos)
        len_in, len_out = h_in.distance_to(node.pos), h_out.distance_to(node.pos)
        if node_type == NodeType.SYMMETRIC:
            len_in = len_out = (len_in + len_out) / 2
        node.handle_in = node.pos - direction * len_in
        node.handle_out = node.pos + direction * len_out
    node.type = node_type


def set_node_types(data: PathData, refs: Iterable[NodeRef], node_type: NodeType) -> PathData:
    """Change node types, adjusting handles like Inkscape (end nodes stay corners)."""
    ed = _Editor(data)
    for s, i in sorted(set(refs)):
        sub = ed.edit(s)
        if sub.is_end(i):
            continue
        if node_type == NodeType.CORNER:
            sub.nodes[i].type = NodeType.CORNER
        else:
            _make_smooth(sub, i, node_type)
    return ed.result()


# --- segments -----------------------------------------------------------------------


def _selected_segments(sub: EditSubpath, selected: set[int]) -> list[int]:
    """Indices ``a`` of segments a→next(a) whose two end nodes are selected."""
    result = []
    for a in range(len(sub.nodes)):
        b = sub.next(a)
        if b is not None and a in selected and b in selected and a != b:
            result.append(a)
    return result


def set_segments_kind(data: PathData, refs: Iterable[NodeRef], curve: bool) -> PathData:
    """Turn segments between selected nodes into curves or straight lines."""
    ed = _Editor(data)
    for s, selected in _by_subpath(refs).items():
        sub = ed.edit(s)
        for a in _selected_segments(sub, selected):
            na, nb = sub.nodes[a], sub.nodes[sub.next(a) or 0]
            if curve and na.handle_out is None and nb.handle_in is None:
                na.handle_out = lerp(na.pos, nb.pos, 1 / 3)
                nb.handle_in = lerp(na.pos, nb.pos, 2 / 3)
            elif not curve:
                na.handle_out = None
                nb.handle_in = None
                for node in (na, nb):
                    if node.type in (NodeType.SMOOTH, NodeType.SYMMETRIC, NodeType.AUTO):
                        node.type = NodeType.CORNER
    return ed.result()


def _split_segment(sub: EditSubpath, a: int, t: float) -> EditNode:
    """Insert a node on segment a→next(a) at parameter ``t``; returns it."""
    b = sub.next(a)
    assert b is not None
    na, nb = sub.nodes[a], sub.nodes[b]
    seg = segment_between(na, nb)
    if isinstance(seg, Line):
        new = EditNode(seg.point_at(t))
    else:
        left, right = seg.to_cubic().split(t)
        na.handle_out = left.p1
        nb.handle_in = right.p2
        new = EditNode(left.p3, left.p2, right.p1, NodeType.SMOOTH)
    sub.nodes.insert(a + 1, new)
    return new


def insert_node(data: PathData, s: int, seg_index: int, t: float) -> tuple[PathData, NodeRef]:
    ed = _Editor(data)
    new = _split_segment(ed.edit(s), seg_index, t)
    (ref,) = ed.refs_of([new])
    return ed.result(), ref


def insert_midpoints(data: PathData, refs: Iterable[NodeRef]) -> tuple[PathData, set[NodeRef]]:
    """Add a node in the middle of every segment between two selected nodes."""
    refs = set(refs)
    ed = _Editor(data)
    keep = ed.nodes(refs)
    added: list[EditNode] = []
    for s, selected in _by_subpath(refs).items():
        sub = ed.edit(s)
        for a in sorted(_selected_segments(sub, selected), reverse=True):
            added.append(_split_segment(sub, a, 0.5))
    return ed.result(), ed.refs_of(keep + added)


# --- deleting -----------------------------------------------------------------------


def _bridge(sub: EditSubpath, a: int, removed: list[int], b: int) -> None:
    """Replace the nodes ``removed`` between ``a`` and ``b`` with one fitted segment."""
    chain = [a, *removed, b]
    segments = [segment_between(sub.nodes[x], sub.nodes[y]) for x, y in itertools.pairwise(chain)]
    na, nb = sub.nodes[a], sub.nodes[b]
    if all(isinstance(seg, Line) for seg in segments):
        na.handle_out = None
        nb.handle_in = None
        return
    points = [segments[0].start]
    for seg in segments:
        points += [
            seg.point_at(k / _SAMPLES_PER_SEGMENT) for k in range(1, _SAMPLES_PER_SEGMENT + 1)
        ]
    t_start = segments[0].tangent_at(0.0)
    t_end = -segments[-1].tangent_at(1.0)
    fitted = fit_cubic_refined(points, t_start, t_end)
    na.handle_out = fitted.p1
    nb.handle_in = fitted.p2


def delete_nodes(data: PathData, refs: Iterable[NodeRef]) -> PathData:
    """Delete nodes keeping the shape as well as possible (stretches are refitted).

    Subpaths left with fewer than two nodes are removed.
    """
    ed = _Editor(data)
    doomed: list[int] = []
    for s, selected in _by_subpath(refs).items():
        sub = ed.edit(s)
        n = len(sub.nodes)
        if n - len(selected) < 2:
            doomed.append(s)
            continue
        order = list(range(n))
        if sub.closed:
            # Start at a kept node so that every deleted stretch has kept nodes on both sides.
            first = next(i for i in order if i not in selected)
            order = order[first:] + order[:first]
        kept = [i for i in order if i not in selected]
        if sub.closed:
            pairs = [*itertools.pairwise(kept), (kept[-1], kept[0])]
        else:
            pairs = list(itertools.pairwise(kept))
        for a, b in pairs:
            pa, pb = order.index(a), order.index(b)
            between = order[pa + 1 : pb] if pb > pa else order[pa + 1 :]
            if between:
                _bridge(sub, a, between, b)
        new_nodes = [sub.nodes[i] for i in kept]
        if not sub.closed:
            new_nodes[0].handle_in = None
            new_nodes[-1].handle_out = None
            new_nodes[0].type = new_nodes[-1].type = NodeType.CORNER
        sub.nodes = new_nodes
    for s in sorted(doomed, reverse=True):
        del ed.items[s]
    return ed.result()


# --- break and join -------------------------------------------------------------------


def break_nodes(data: PathData, refs: Iterable[NodeRef]) -> tuple[PathData, set[NodeRef]]:
    """Split subpaths at the selected nodes (each one becomes two end nodes)."""
    ed = _Editor(data)
    by_sub = _by_subpath(refs)
    new_items: list[Subpath | EditSubpath] = []
    selected_after: list[EditNode] = []
    for s in range(len(ed.items)):
        if s not in by_sub:
            new_items.append(ed.items[s])
            continue
        sub = ed.edit(s)
        marked = {id(sub.nodes[i]) for i in by_sub[s]}
        nodes = sub.nodes
        if sub.closed:
            k = next(i for i, node in enumerate(nodes) if id(node) in marked)
            nodes = nodes[k:] + nodes[:k]
            end = nodes[0].copy()
            nodes = [*nodes, end]
            nodes[0].handle_in = None
            end.handle_out = None
            nodes[0].type = end.type = NodeType.CORNER
            selected_after += [nodes[0], end]
        pieces: list[list[EditNode]] = [[]]
        for i, node in enumerate(nodes):
            if id(node) in marked and 0 < i < len(nodes) - 1:
                tail = node.copy()
                tail.handle_out = None
                tail.type = NodeType.CORNER
                pieces[-1].append(tail)
                node.handle_in = None
                node.type = NodeType.CORNER
                pieces.append([node])
                selected_after += [tail, node]
            else:
                pieces[-1].append(node)
        new_items += [EditSubpath(p) for p in pieces]
    ed.items = new_items
    return ed.result(), ed.refs_of(selected_after)


def _selected_ends(ed: _Editor, refs: set[NodeRef]) -> list[tuple[int, bool]]:
    """(subpath, is_start) for each selected end node of an open subpath."""
    ends: list[tuple[int, bool]] = []
    for s, i in sorted(refs):
        sub = ed.edit(s)
        if sub.closed:
            continue
        if i == 0:
            ends.append((s, True))
        elif i == len(sub.nodes) - 1:
            ends.append((s, False))
    return ends


def join_nodes(
    data: PathData, refs: Iterable[NodeRef], with_segment: bool = False
) -> tuple[PathData, set[NodeRef]] | None:
    """Join two selected end nodes: weld them at their midpoint, or connect them
    with a straight segment. Returns None when the selection is not two end nodes.
    """
    refs = set(refs)
    ed = _Editor(data)
    ends = _selected_ends(ed, refs)
    if len(ends) != 2:
        return None
    (s1, start1), (s2, start2) = ends
    if s1 == s2:
        sub = ed.edit(s1)
        if with_segment:
            sub.nodes[-1].handle_out = None
            sub.nodes[0].handle_in = None
            sub.closed = True
            return ed.result(), ed.refs_of([sub.nodes[0], sub.nodes[-1]])
        if len(sub.nodes) < 3:
            return None
        first, last = sub.nodes[0], sub.nodes.pop()
        mid = lerp(first.pos, last.pos, 0.5)
        first.handle_in = last.handle_in
        first.pos = mid
        first.type = NodeType.CORNER
        sub.closed = True
        return ed.result(), ed.refs_of([first])
    a, b = ed.edit(s1), ed.edit(s2)
    if start1:
        a = a.reversed()  # a must end at the joined node
    if not start2:
        b = b.reversed()  # b must start at it
    if with_segment:
        a.nodes[-1].handle_out = None
        b.nodes[0].handle_in = None
        merged = a.nodes + b.nodes
        selected = [a.nodes[-1], b.nodes[0]]
    else:
        a_end, b_start = a.nodes[-1], b.nodes[0]
        joined = EditNode(lerp(a_end.pos, b_start.pos, 0.5), a_end.handle_in, b_start.handle_out)
        merged = [*a.nodes[:-1], joined, *b.nodes[1:]]
        selected = [joined]
    ed.items[s1] = EditSubpath(merged)
    del ed.items[s2]
    return ed.result(), ed.refs_of(selected)
