"""Parsing and formatting of SVG attribute values: lengths, transforms, colors, styles."""

from __future__ import annotations

import math
import re

from chareditor.core.geometry.transform import Transform
from chareditor.core.style import Color
from chareditor.core.svg.path_data import format_number

# --- lengths -------------------------------------------------------------------------

# User units (px) per unit, CSS reference: 96 px per inch.
UNITS = {
    "": 1.0,
    "px": 1.0,
    "in": 96.0,
    "cm": 96.0 / 2.54,
    "mm": 96.0 / 25.4,
    "q": 96.0 / 101.6,
    "pt": 96.0 / 72.0,
    "pc": 16.0,
    "em": 16.0,
    "ex": 8.0,
}

_NUMBER = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?"
_LENGTH_RE = re.compile(rf"^\s*({_NUMBER})\s*([a-zA-Z%]*)\s*$")


def parse_length(text: str | None, reference: float = 0.0, default: float = 0.0) -> float:
    """Length in user units; percentages are relative to ``reference``."""
    if text is None:
        return default
    m = _LENGTH_RE.match(text)
    if not m:
        return default
    value, unit = float(m.group(1)), m.group(2).lower()
    if unit == "%":
        return value / 100.0 * reference
    return value * UNITS.get(unit, 1.0)


def parse_numbers(text: str | None) -> list[float]:
    return [float(x) for x in re.findall(_NUMBER, text or "")]


# --- transforms ----------------------------------------------------------------------

_TRANSFORM_RE = re.compile(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)")


def parse_transform(text: str | None) -> Transform:
    """Transform list (``rotate(30 5 5) translate(10)``); invalid parts are skipped."""
    result = Transform()
    for name, args_text in _TRANSFORM_RE.findall(text or ""):
        a = parse_numbers(args_text)
        t: Transform | None = None
        if name == "matrix" and len(a) == 6:
            t = Transform(*a)
        elif name == "translate" and a:
            t = Transform.translate(a[0], a[1] if len(a) > 1 else 0.0)
        elif name == "scale" and a:
            t = Transform.scale(a[0], a[1] if len(a) > 1 else a[0])
        elif name == "rotate" and a:
            cx, cy = (a[1], a[2]) if len(a) >= 3 else (0.0, 0.0)
            t = Transform.rotate(a[0], cx, cy)
        elif name == "skewX" and a:
            t = Transform.skew_x(a[0])
        elif name == "skewY" and a:
            t = Transform.skew_y(a[0])
        if t is not None:
            result = result @ t
    return result


def format_transform(t: Transform) -> str | None:
    """Shortest SVG form, or None for the identity."""
    if t.is_identity():
        return None
    n = format_number
    if abs(t.a - 1) < 1e-12 and abs(t.d - 1) < 1e-12 and abs(t.b) < 1e-12 and abs(t.c) < 1e-12:
        return f"translate({n(t.e)},{n(t.f)})"
    return "matrix(" + ",".join(n(v) for v in t.to_list()) + ")"


# --- colors ----------------------------------------------------------------------------

NAMED_COLORS: dict[str, tuple[int, int, int]] = {
    "aliceblue": (240, 248, 255), "antiquewhite": (250, 235, 215), "aqua": (0, 255, 255),
    "aquamarine": (127, 255, 212), "azure": (240, 255, 255), "beige": (245, 245, 220),
    "bisque": (255, 228, 196), "black": (0, 0, 0), "blanchedalmond": (255, 235, 205),
    "blue": (0, 0, 255), "blueviolet": (138, 43, 226), "brown": (165, 42, 42),
    "burlywood": (222, 184, 135), "cadetblue": (95, 158, 160), "chartreuse": (127, 255, 0),
    "chocolate": (210, 105, 30), "coral": (255, 127, 80), "cornflowerblue": (100, 149, 237),
    "cornsilk": (255, 248, 220), "crimson": (220, 20, 60), "cyan": (0, 255, 255),
    "darkblue": (0, 0, 139), "darkcyan": (0, 139, 139), "darkgoldenrod": (184, 134, 11),
    "darkgray": (169, 169, 169), "darkgreen": (0, 100, 0), "darkgrey": (169, 169, 169),
    "darkkhaki": (189, 183, 107), "darkmagenta": (139, 0, 139),
    "darkolivegreen": (85, 107, 47), "darkorange": (255, 140, 0), "darkorchid": (153, 50, 204),
    "darkred": (139, 0, 0), "darksalmon": (233, 150, 122), "darkseagreen": (143, 188, 143),
    "darkslateblue": (72, 61, 139), "darkslategray": (47, 79, 79),
    "darkslategrey": (47, 79, 79), "darkturquoise": (0, 206, 209), "darkviolet": (148, 0, 211),
    "deeppink": (255, 20, 147), "deepskyblue": (0, 191, 255), "dimgray": (105, 105, 105),
    "dimgrey": (105, 105, 105), "dodgerblue": (30, 144, 255), "firebrick": (178, 34, 34),
    "floralwhite": (255, 250, 240), "forestgreen": (34, 139, 34), "fuchsia": (255, 0, 255),
    "gainsboro": (220, 220, 220), "ghostwhite": (248, 248, 255), "gold": (255, 215, 0),
    "goldenrod": (218, 165, 32), "gray": (128, 128, 128), "grey": (128, 128, 128),
    "green": (0, 128, 0), "greenyellow": (173, 255, 47), "honeydew": (240, 255, 240),
    "hotpink": (255, 105, 180), "indianred": (205, 92, 92), "indigo": (75, 0, 130),
    "ivory": (255, 255, 240), "khaki": (240, 230, 140), "lavender": (230, 230, 250),
    "lavenderblush": (255, 240, 245), "lawngreen": (124, 252, 0),
    "lemonchiffon": (255, 250, 205), "lightblue": (173, 216, 230), "lightcoral": (240, 128, 128),
    "lightcyan": (224, 255, 255), "lightgoldenrodyellow": (250, 250, 210),
    "lightgray": (211, 211, 211), "lightgreen": (144, 238, 144), "lightgrey": (211, 211, 211),
    "lightpink": (255, 182, 193), "lightsalmon": (255, 160, 122),
    "lightseagreen": (32, 178, 170), "lightskyblue": (135, 206, 250),
    "lightslategray": (119, 136, 153), "lightslategrey": (119, 136, 153),
    "lightsteelblue": (176, 196, 222), "lightyellow": (255, 255, 224), "lime": (0, 255, 0),
    "limegreen": (50, 205, 50), "linen": (250, 240, 230), "magenta": (255, 0, 255),
    "maroon": (128, 0, 0), "mediumaquamarine": (102, 205, 170), "mediumblue": (0, 0, 205),
    "mediumorchid": (186, 85, 211), "mediumpurple": (147, 112, 219),
    "mediumseagreen": (60, 179, 113), "mediumslateblue": (123, 104, 238),
    "mediumspringgreen": (0, 250, 154), "mediumturquoise": (72, 209, 204),
    "mediumvioletred": (199, 21, 133), "midnightblue": (25, 25, 112),
    "mintcream": (245, 255, 250), "mistyrose": (255, 228, 225), "moccasin": (255, 228, 181),
    "navajowhite": (255, 222, 173), "navy": (0, 0, 128), "oldlace": (253, 245, 230),
    "olive": (128, 128, 0), "olivedrab": (107, 142, 35), "orange": (255, 165, 0),
    "orangered": (255, 69, 0), "orchid": (218, 112, 214), "palegoldenrod": (238, 232, 170),
    "palegreen": (152, 251, 152), "paleturquoise": (175, 238, 238),
    "palevioletred": (219, 112, 147), "papayawhip": (255, 239, 213),
    "peachpuff": (255, 218, 185), "peru": (205, 133, 63), "pink": (255, 192, 203),
    "plum": (221, 160, 221), "powderblue": (176, 224, 230), "purple": (128, 0, 128),
    "rebeccapurple": (102, 51, 153), "red": (255, 0, 0), "rosybrown": (188, 143, 143),
    "royalblue": (65, 105, 225), "saddlebrown": (139, 69, 19), "salmon": (250, 128, 114),
    "sandybrown": (244, 164, 96), "seagreen": (46, 139, 87), "seashell": (255, 245, 238),
    "sienna": (160, 82, 45), "silver": (192, 192, 192), "skyblue": (135, 206, 235),
    "slateblue": (106, 90, 205), "slategray": (112, 128, 144), "slategrey": (112, 128, 144),
    "snow": (255, 250, 250), "springgreen": (0, 255, 127), "steelblue": (70, 130, 180),
    "tan": (210, 180, 140), "teal": (0, 128, 128), "thistle": (216, 191, 216),
    "tomato": (255, 99, 71), "turquoise": (64, 224, 208), "violet": (238, 130, 238),
    "wheat": (245, 222, 179), "white": (255, 255, 255), "whitesmoke": (245, 245, 245),
    "yellow": (255, 255, 0), "yellowgreen": (154, 205, 50),
}  # fmt: skip

_FUNC_COLOR_RE = re.compile(r"^(rgba?|hsla?)\(([^)]*)\)$")


def _channel(text: str, scale: float = 255.0) -> int:
    text = text.strip()
    value = float(text[:-1]) / 100.0 * scale if text.endswith("%") else float(text)
    return max(0, min(255, int(value + 0.5)))


def _alpha(text: str) -> int:
    text = text.strip()
    value = float(text[:-1]) / 100.0 if text.endswith("%") else float(text)
    return max(0, min(255, int(value * 255 + 0.5)))


def _hsl_to_rgb(h: float, s: float, l: float) -> tuple[int, int, int]:  # noqa: E741
    def f(n: int) -> int:
        k = (n + h / 30) % 12
        a = s * min(l, 1 - l)
        return round(255 * (l - a * max(-1, min(k - 3, 9 - k, 1))))

    return f(0), f(8), f(4)


def parse_color(text: str | None) -> Color | None:
    """CSS color (hex, rgb()/rgba(), hsl()/hsla(), names, ``transparent``); None if invalid."""
    if not text:
        return None
    s = text.strip().lower()
    if s.startswith("#"):
        h = s[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) in (6, 8) and all(c in "0123456789abcdef" for c in h):
            try:
                return Color.from_hex(h)
            except ValueError:
                return None
        return None
    if s == "transparent":
        return Color(0, 0, 0, 0)
    if s in NAMED_COLORS:
        return Color(*NAMED_COLORS[s])
    m = _FUNC_COLOR_RE.match(s)
    if not m:
        return None
    parts = [p for p in re.split(r"[\s,/]+", m.group(2).strip()) if p]
    try:
        if m.group(1).startswith("rgb") and len(parts) >= 3:
            alpha = _alpha(parts[3]) if len(parts) > 3 else 255
            return Color(_channel(parts[0]), _channel(parts[1]), _channel(parts[2]), alpha)
        if m.group(1).startswith("hsl") and len(parts) >= 3:
            hue = float(parts[0].removesuffix("deg")) % 360
            sat = float(parts[1].rstrip("%")) / 100
            light = float(parts[2].rstrip("%")) / 100
            alpha = _alpha(parts[3]) if len(parts) > 3 else 255
            return Color(*_hsl_to_rgb(hue, sat, light), alpha)
    except ValueError:
        return None
    return None


# --- styles ------------------------------------------------------------------------------


def parse_style(text: str | None) -> dict[str, str]:
    """``a:b; c:d`` declarations (comments and ``!important`` dropped)."""
    result: dict[str, str] = {}
    text = re.sub(r"/\*.*?\*/", "", text or "", flags=re.S)
    for declaration in text.split(";"):
        if ":" not in declaration:
            continue
        name, value = declaration.split(":", 1)
        value = value.replace("!important", "").strip()
        if name.strip() and value:
            result[name.strip().lower()] = value
    return result


def format_style(values: dict[str, str]) -> str:
    return ";".join(f"{k}:{v}" for k, v in values.items())


def clamp01(value: float) -> float:
    return 0.0 if math.isnan(value) else max(0.0, min(1.0, value))
