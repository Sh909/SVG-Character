"""Parse and write the SVG path ``d`` attribute.

The parser is a character tokenizer, so it accepts the compact forms produced
by minifiers: numbers without separators (``1.5.5`` = ``1.5 .5``, ``10-5`` =
``10 -5``) and arc flags without separators (``a10 10 0 0110 10``). Implicit
repeated commands, relative coordinates, H/V, S/T reflections and ``Z`` are
supported; elliptical arcs are converted to cubics.

On a syntax error the SVG rule applies: everything up to the error is kept.
``parse_path_data`` raises ``PathDataError`` carrying that partial result.
"""

from __future__ import annotations

import math

from chareditor.core.geometry.bezier import Cubic, Line, Quadratic, Segment
from chareditor.core.geometry.path import PathData, Subpath
from chareditor.core.geometry.transform import Point

_COMMANDS = set("MmLlHhVvCcSsQqTtAaZz")
_ARG_COUNT = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4, "t": 2, "a": 7, "z": 0}


class PathDataError(ValueError):
    def __init__(self, message: str, partial: PathData) -> None:
        super().__init__(message)
        self.partial = partial


class _Scanner:
    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def skip_separators(self, allow_comma: bool = True) -> None:
        separators = " \t\r\n\f," if allow_comma else " \t\r\n\f"
        while self.pos < len(self.text) and self.text[self.pos] in separators:
            self.pos += 1

    def at_end(self) -> bool:
        self.skip_separators(allow_comma=False)
        return self.pos >= len(self.text)

    def peek(self) -> str:
        return self.text[self.pos] if self.pos < len(self.text) else ""

    def next_is_number(self) -> bool:
        self.skip_separators()
        c = self.peek()
        return c.isdigit() or c in "+-."

    def number(self) -> float:
        self.skip_separators()
        text, n, start = self.text, len(self.text), self.pos
        i = start
        if i < n and text[i] in "+-":
            i += 1
        digits = 0
        while i < n and text[i].isdigit():
            i += 1
            digits += 1
        if i < n and text[i] == ".":
            i += 1
            while i < n and text[i].isdigit():
                i += 1
                digits += 1
        if digits == 0:
            raise ValueError(f"Expected a number at position {start}")
        if i < n and text[i] in "eE":
            j = i + 1
            if j < n and text[j] in "+-":
                j += 1
            if j < n and text[j].isdigit():
                while j < n and text[j].isdigit():
                    j += 1
                i = j
        self.pos = i
        return float(text[start:i])

    def flag(self) -> bool:
        self.skip_separators()
        c = self.peek()
        if c not in ("0", "1"):
            raise ValueError(f"Expected an arc flag at position {self.pos}")
        self.pos += 1
        return c == "1"


class _Builder:
    """Accumulates subpaths while parsing."""

    def __init__(self) -> None:
        self.subpaths: list[Subpath] = []
        self.start: Point | None = None
        self.segments: list[Segment] = []
        self.current = Point(0.0, 0.0)

    def move_to(self, p: Point) -> None:
        self.flush()
        self.start = p
        self.current = p

    def add(self, seg: Segment) -> None:
        if self.start is None:
            # Drawing command without a preceding moveto (invalid, but be lenient).
            self.start = self.current
        self.segments.append(seg)
        self.current = seg.end

    def close(self) -> None:
        if self.start is None:
            return
        if self.current != self.start:
            self.segments.append(Line(self.current, self.start))
        self.subpaths.append(Subpath(self.start, tuple(self.segments), closed=True))
        self.current = self.start
        # A command after Z without M starts a new subpath at the same point.
        self.start = None
        self.segments = []

    def flush(self) -> None:
        if self.start is not None:
            self.subpaths.append(Subpath(self.start, tuple(self.segments)))
        self.start = None
        self.segments = []

    def result(self) -> PathData:
        self.flush()
        return PathData(tuple(self.subpaths))


def parse_path_data(d: str) -> PathData:
    """Parse ``d``; node types are left empty (see ``PathData.with_node_types``)."""
    scanner = _Scanner(d)
    builder = _Builder()
    try:
        _parse_into(scanner, builder)
    except ValueError as exc:
        raise PathDataError(str(exc), builder.result()) from exc
    return builder.result()


def _parse_into(scanner: _Scanner, b: _Builder) -> None:
    command = ""
    # Last control point for S/T reflection, and the command that produced it.
    last_control: Point | None = None
    last_kind = ""
    while not scanner.at_end():
        c = scanner.peek()
        if c in _COMMANDS:
            command = c
            scanner.pos += 1
        elif not command or command in "Zz":
            raise ValueError(f"Unexpected {c!r} at position {scanner.pos}")
        elif not scanner.next_is_number():
            raise ValueError(f"Unexpected {scanner.peek()!r} at position {scanner.pos}")
        lower = command.lower()
        rel = command.islower()
        origin = b.current if rel else Point(0.0, 0.0)

        def pt(o: Point = origin) -> Point:
            x = scanner.number()
            y = scanner.number()
            return Point(o.x + x, o.y + y)

        if lower == "z":
            b.close()
            last_control, last_kind = None, ""
            continue
        if _ARG_COUNT[lower] and not scanner.next_is_number():
            raise ValueError(f"Missing arguments for {command!r}")

        if lower == "m":
            b.move_to(pt())
            # Further coordinate pairs are implicit linetos.
            command = "l" if rel else "L"
            last_kind = ""
        elif lower == "l":
            p = pt()
            b.add(Line(b.current, p))
            last_kind = ""
        elif lower == "h":
            x = scanner.number() + (b.current.x if rel else 0.0)
            b.add(Line(b.current, Point(x, b.current.y)))
            last_kind = ""
        elif lower == "v":
            y = scanner.number() + (b.current.y if rel else 0.0)
            b.add(Line(b.current, Point(b.current.x, y)))
            last_kind = ""
        elif lower == "c":
            c1, c2, p = pt(), pt(), pt()
            b.add(Cubic(b.current, c1, c2, p))
            last_control, last_kind = c2, "c"
        elif lower == "s":
            c1 = _reflect(b.current, last_control) if last_kind == "c" else b.current
            c2, p = pt(), pt()
            b.add(Cubic(b.current, c1, c2, p))
            last_control, last_kind = c2, "c"
        elif lower == "q":
            c1, p = pt(), pt()
            b.add(Quadratic(b.current, c1, p))
            last_control, last_kind = c1, "q"
        elif lower == "t":
            c1 = _reflect(b.current, last_control) if last_kind == "q" else b.current
            p = pt()
            b.add(Quadratic(b.current, c1, p))
            last_control, last_kind = c1, "q"
        elif lower == "a":
            rx = scanner.number()
            ry = scanner.number()
            rotation = scanner.number()
            large = scanner.flag()
            sweep = scanner.flag()
            p = pt()
            for seg in arc_to_segments(b.current, rx, ry, rotation, large, sweep, p):
                b.add(seg)
            last_kind = ""


def _reflect(center: Point, p: Point | None) -> Point:
    if p is None:
        return center
    return Point(2 * center.x - p.x, 2 * center.y - p.y)


# --- arcs ----------------------------------------------------------------------


def arc_to_segments(
    p0: Point, rx: float, ry: float, rotation: float, large: bool, sweep: bool, p1: Point
) -> list[Segment]:
    """Convert an SVG elliptical arc to cubics (SVG 1.1 implementation notes F.6)."""
    if p0 == p1:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-12 or ry < 1e-12:
        return [Line(p0, p1)]
    phi = math.radians(rotation % 360)
    cos_phi, sin_phi = math.cos(phi), math.sin(phi)
    # Step 1: endpoint-relative coordinates in the ellipse's frame.
    dx, dy = (p0.x - p1.x) / 2, (p0.y - p1.y) / 2
    x1p = cos_phi * dx + sin_phi * dy
    y1p = -sin_phi * dx + cos_phi * dy
    # Scale up radii that are too small.
    lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    # Step 2: center in the ellipse's frame.
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    coef = math.sqrt(max(0.0, num / den)) if den > 0 else 0.0
    if large == sweep:
        coef = -coef
    cxp = coef * rx * y1p / ry
    cyp = -coef * ry * x1p / rx
    # Step 3: center in user space.
    cx = cos_phi * cxp - sin_phi * cyp + (p0.x + p1.x) / 2
    cy = sin_phi * cxp + cos_phi * cyp + (p0.y + p1.y) / 2
    # Step 4: start angle and sweep.
    theta1 = math.atan2((y1p - cyp) / ry, (x1p - cxp) / rx)
    theta2 = math.atan2((-y1p - cyp) / ry, (-x1p - cxp) / rx)
    delta = theta2 - theta1
    if sweep and delta < 0:
        delta += 2 * math.pi
    elif not sweep and delta > 0:
        delta -= 2 * math.pi

    def ellipse_point(t: float) -> Point:
        x, y = rx * math.cos(t), ry * math.sin(t)
        return Point(cx + cos_phi * x - sin_phi * y, cy + sin_phi * x + cos_phi * y)

    def ellipse_derivative(t: float) -> Point:
        x, y = -rx * math.sin(t), ry * math.cos(t)
        return Point(cos_phi * x - sin_phi * y, sin_phi * x + cos_phi * y)

    count = max(1, math.ceil(abs(delta) / (math.pi / 2) - 1e-9))
    step = delta / count
    k = 4 / 3 * math.tan(step / 4)
    segments: list[Segment] = []
    start = p0
    for i in range(count):
        t0 = theta1 + i * step
        t1 = t0 + step
        end = p1 if i == count - 1 else ellipse_point(t1)
        d0, d1 = ellipse_derivative(t0), ellipse_derivative(t1)
        segments.append(Cubic(start, start + d0 * k, end - d1 * k, end))
        start = end
    return segments


# --- writing -------------------------------------------------------------------


def format_number(value: float, precision: int | None = None) -> str:
    """Shortest text for ``value``; ``precision`` limits the decimals."""
    text = repr(float(value)) if precision is None else f"{value:.{precision}f}"
    if "e" not in text and "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("-0", ""):
        text = "0"
    return text


def format_path_data(data: PathData, precision: int | None = None) -> str:
    """Absolute-command ``d`` string. ``precision=None`` is lossless."""

    def p(point: Point) -> str:
        return f"{format_number(point.x, precision)},{format_number(point.y, precision)}"

    parts: list[str] = []
    for sp in data.subpaths:
        parts.append(f"M {p(sp.start)}")
        segments = list(sp.segments)
        if sp.closed and segments and isinstance(segments[-1], Line):
            segments.pop()  # Z draws the closing line
        for seg in segments:
            if isinstance(seg, Line):
                parts.append(f"L {p(seg.p1)}")
            elif isinstance(seg, Quadratic):
                parts.append(f"Q {p(seg.p1)} {p(seg.p2)}")
            elif isinstance(seg, Cubic):
                parts.append(f"C {p(seg.p1)} {p(seg.p2)} {p(seg.p3)}")
        if sp.closed:
            parts.append("Z")
    return " ".join(parts)
