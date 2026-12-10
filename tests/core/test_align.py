from chareditor.core.align import AlignTo, Edge, Spacing, align_moves, distribute_moves
from chareditor.core.geometry.transform import BBox, Point

BOXES = [BBox(0, 0, 10, 10), BBox(30, 5, 20, 20), BBox(100, 0, 40, 5)]


def xs(moves):
    return [m.x for m in moves]


def test_align_to_objects_and_page():
    assert xs(align_moves(BOXES, Edge.START, True, AlignTo.FIRST)) == [0, -30, -100]
    # areas 100, 400, 200: the biggest is the second box (right edge 50)
    assert xs(align_moves(BOXES, Edge.END, True, AlignTo.BIGGEST)) == [40, 0, -90]
    page = BBox(0, 0, 200, 100)
    moves = align_moves(BOXES, Edge.CENTER, False, AlignTo.PAGE, page=page)
    assert [m.y for m in moves] == [45, 35, 47.5]
    assert all(m.x == 0 for m in moves)


def test_align_beside_anchor_and_as_group():
    moves = align_moves(BOXES, Edge.AFTER, True, AlignTo.SMALLEST)
    assert moves[0] == Point(0, 0)  # the anchor (smallest area) does not move
    assert xs(moves)[1:] == [-20, -90]  # left edges on the anchor's right edge (10)
    group = align_moves(
        BOXES, Edge.START, True, AlignTo.PAGE, page=BBox(10, 0, 5, 5), as_group=True
    )
    assert xs(group) == [10, 10, 10]


def test_distribute_edges_centers_and_gaps():
    assert xs(distribute_moves(BOXES, Spacing.START, True)) == [0, 20, 0]
    assert xs(distribute_moves(BOXES, Spacing.CENTER, True)) == [0, 22.5, 0]
    gaps = distribute_moves(BOXES, Spacing.GAPS, True)
    # span 0..140, sizes 70 -> gaps of 35: second box starts at 45
    assert xs(gaps) == [0, 15, 0]
    assert xs(distribute_moves(BOXES[:2], Spacing.GAPS, True)) == [0, 0]
