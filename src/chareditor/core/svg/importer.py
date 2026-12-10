"""SVG → Document.

Supported: Inkscape layers (``<g inkscape:groupmode="layer">``), groups,
``path`` (with ``sodipodi:nodetypes``), ``rect``, ``circle``, ``ellipse``,
``line``, ``polyline``, ``polygon``, ``text`` (one style; Inkscape's
``sodipodi:role="line"`` tspans become lines), ``use`` (expanded into copies),
transforms, ``viewBox``, inline styles and presentation attributes with CSS
inheritance, colors (hex, rgb(), hsl(), names), fill/stroke opacity, caps,
joins, fill rule, and linear/radial gradients (``xlink:href`` chains, both
gradient units, ``gradientTransform``, spread).

``clip-path`` and ``mask`` references (both unit systems) become the node's
clip / mask.

Anything else (flowed text, text on path, images, filters, patterns, markers,
dashes, ``<style>`` sheets) is skipped and reported in
``ImportResult.warnings``; loading never fails because of it.

Top-level content that is not inside an Inkscape layer goes into an implicit
layer; nested layers become groups (layers only exist at the top level here).
Group opacity is not supported by the model yet, so it is multiplied into the
children's opacity (exact unless the children overlap).
"""

from __future__ import annotations

import contextlib
import re
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path as FilePath

from lxml import etree

from chareditor.core.clipping import node_area
from chareditor.core.document import Document, Group, Layer, Node
from chareditor.core.elements import (
    Element,
    Ellipse,
    Path,
    Polygon,
    Rect,
    Spiral,
    Text,
    node_bbox,
)
from chareditor.core.geometry.path import PathData, polyline
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.i18n import tr
from chareditor.core.ids import new_id
from chareditor.core.style import (
    BLACK,
    Color,
    FillRule,
    Gradient,
    GradientStop,
    LinearGradient,
    LineCap,
    LineJoin,
    Paint,
    RadialGradient,
    Spread,
    Style,
)
from chareditor.core.svg.attributes import (
    clamp01,
    parse_color,
    parse_length,
    parse_numbers,
    parse_style,
    parse_transform,
)
from chareditor.core.svg.path_data import PathDataError, parse_path_data
from chareditor.core.text import BOLD_WEIGHT, NORMAL_WEIGHT, TextAnchor

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
INKSCAPE_NS = "http://www.inkscape.org/namespaces/inkscape"
SODIPODI_NS = "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"

INHERITED = {
    "fill",
    "fill-opacity",
    "fill-rule",
    "stroke",
    "stroke-width",
    "stroke-opacity",
    "stroke-linecap",
    "stroke-linejoin",
    "stroke-miterlimit",
    "stroke-dasharray",
    "visibility",
    "color",
    "marker-start",
    "marker-mid",
    "marker-end",
    # Text
    "font-family",
    "font-size",
    "font-weight",
    "font-style",
    "text-anchor",
    "line-height",
    "letter-spacing",
}
TEXT_STYLE_KEYS = INHERITED - {"visibility", "marker-start", "marker-mid", "marker-end"}
NOT_INHERITED = {"opacity", "display", "clip-path", "mask", "filter", "stop-color", "stop-opacity"}
PRESENTATION = INHERITED | NOT_INHERITED

SKIPPED_SILENTLY = {"defs", "metadata", "title", "desc", "namedview", "linearGradient",
                    "radialGradient", "stop", "symbol", "marker", "clipPath", "mask",
                    "pattern", "filter", "script"}  # fmt: skip


class SvgImportError(ValueError):
    pass


@dataclass
class ImportResult:
    document: Document
    warnings: list[str] = field(default_factory=list)


def _local(tag: object) -> str:
    return etree.QName(tag).localname if isinstance(tag, str) else ""


def _ns(tag: object) -> str:
    return etree.QName(tag).namespace or "" if isinstance(tag, str) else ""


class _Importer:
    def __init__(self, root: etree._Element) -> None:
        self.root = root
        self.by_id: dict[str, etree._Element] = {}
        for el in root.iter():
            el_id = el.get("id")
            if el_id and el_id not in self.by_id:
                self.by_id[el_id] = el
        self.used_ids: set[str] = set()
        self.warnings: Counter[str] = Counter()
        self.width = 0.0
        self.height = 0.0
        self._use_depth = 0
        # Inkscape rotation centers, resolved once the tree has its transforms.
        self._centers: list[tuple[Element | Group, float, float]] = []

    def warn(self, message: str) -> None:
        self.warnings[message] += 1

    # --- document ---------------------------------------------------------------

    def run(self) -> Document:
        root = self.root
        if _local(root.tag) != "svg":
            raise SvgImportError(tr("Not an SVG document"))
        viewbox = parse_numbers(root.get("viewBox"))
        has_viewbox = len(viewbox) == 4 and viewbox[2] > 0 and viewbox[3] > 0
        vb_w, vb_h = (viewbox[2], viewbox[3]) if has_viewbox else (0.0, 0.0)
        width = parse_length(root.get("width"), reference=vb_w, default=vb_w or 512.0)
        height = parse_length(root.get("height"), reference=vb_h, default=vb_h or 512.0)
        if root.get("width", "").strip().endswith("%"):
            width = vb_w or 512.0
        if root.get("height", "").strip().endswith("%"):
            height = vb_h or 512.0
        self.width, self.height = (vb_w, vb_h) if has_viewbox else (width, height)
        root_t = Transform()
        if has_viewbox:
            root_t = self._viewbox_transform(
                viewbox, width, height, root.get("preserveAspectRatio")
            )
        doc = Document(width=width, height=height)
        style = self._style(root, {})
        implicit: Layer | None = None
        for child in root:
            if not isinstance(child.tag, str):
                continue
            if self._is_layer(child):
                layer = self._layer(child, style, root_t)
                if layer is not None:
                    doc.append(layer)
                implicit = None
                continue
            node = self._convert(child, style, Transform(), 1.0)
            if node is None:
                continue
            if implicit is None:
                implicit = Layer(name=f"Layer {len(doc.children) + 1}", transform=root_t)
                doc.append(implicit)
            implicit.append(node)
        if not doc.layers():
            doc.append(Layer(name="Layer 1"))
        self._resolve_pivots(root_t)
        return doc

    def _read_center(self, el: etree._Element, node: Element | Group) -> None:
        cx = el.get(f"{{{INKSCAPE_NS}}}transform-center-x")
        cy = el.get(f"{{{INKSCAPE_NS}}}transform-center-y")
        if cx is None and cy is None:
            return
        with contextlib.suppress(ValueError):
            self._centers.append((node, float(cx or 0), float(cy or 0)))

    def _resolve_pivots(self, root_t: Transform) -> None:
        """Pivots from ``inkscape:transform-center-x/y``: an offset in user units
        from the geometric bbox center, with y pointing up."""
        for node, dx, dy in self._centers:
            box = node_bbox(node)
            if box is None:
                continue
            offset = root_t.map_vector((dx, -dy))
            center = box.center + offset
            node.pivot = node.world_transform().inverted().map(center)

    @staticmethod
    def _viewbox_transform(
        vb: list[float], width: float, height: float, par: str | None
    ) -> Transform:
        min_x, min_y, vb_w, vb_h = vb
        sx, sy = width / vb_w, height / vb_h
        parts = (par or "xMidYMid meet").split()
        align = parts[0] if parts else "xMidYMid"
        if align == "none":
            return Transform.scale(sx, sy) @ Transform.translate(-min_x, -min_y)
        s = max(sx, sy) if len(parts) > 1 and parts[1] == "slice" else min(sx, sy)
        dx = {"xMin": 0.0, "xMid": 0.5, "xMax": 1.0}.get(align[:4], 0.5) * (width - vb_w * s)
        dy = {"YMin": 0.0, "YMid": 0.5, "YMax": 1.0}.get(align[4:], 0.5) * (height - vb_h * s)
        return (
            Transform.translate(dx, dy) @ Transform.scale(s) @ Transform.translate(-min_x, -min_y)
        )

    @staticmethod
    def _is_layer(el: etree._Element) -> bool:
        return _local(el.tag) == "g" and el.get(f"{{{INKSCAPE_NS}}}groupmode") == "layer"

    def _layer(self, el: etree._Element, parent_style: dict[str, str], root_t: Transform) -> Layer:
        style = self._style(el, parent_style)
        layer = Layer(
            id=self._unique_id(el.get("id"), "layer"),
            name=el.get(f"{{{INKSCAPE_NS}}}label") or el.get("id") or "",
            transform=root_t @ parse_transform(el.get("transform")),
            visible=self._visible(style),
            locked=el.get(f"{{{SODIPODI_NS}}}insensitive") == "true",
        )
        factor = self._opacity(style, "opacity")
        for child in el:
            node = self._convert(child, style, Transform(), factor)
            if node is not None:
                layer.append(node)
        return layer

    # --- styles -----------------------------------------------------------------------

    @staticmethod
    def _style(el: etree._Element, parent: dict[str, str]) -> dict[str, str]:
        own: dict[str, str] = {}
        for name in PRESENTATION:
            value = el.get(name)
            if value is not None:
                own[name] = value.strip()
        own.update(parse_style(el.get("style")))
        result = {k: v for k, v in parent.items() if k in INHERITED}
        for k, v in own.items():
            if v == "inherit":
                if k in parent:
                    result[k] = parent[k]
            else:
                result[k] = v
        return result

    @staticmethod
    def _opacity(style: dict[str, str], key: str) -> float:
        value = style.get(key, "1").strip()
        try:
            number = float(value[:-1]) / 100 if value.endswith("%") else float(value)
        except ValueError:
            return 1.0
        return clamp01(number)

    @staticmethod
    def _visible(style: dict[str, str]) -> bool:
        return style.get("display") != "none" and style.get("visibility") not in (
            "hidden",
            "collapse",
        )

    def _paint(
        self,
        value: str | None,
        style: dict[str, str],
        opacity: float,
        bbox: BBox | None,
        default: Color | None,
    ) -> Paint | None:
        if value is None:
            paint: Paint | None = default
        else:
            value = value.strip()
            paint = None
            if value.startswith("url("):
                m = re.match(r"url\(\s*['\"]?#([^)'\"]+)['\"]?\s*\)\s*(.*)", value)
                gradient = self._gradient(m.group(1), bbox) if m else None
                if gradient is not None:
                    paint = gradient
                elif m and m.group(2):
                    paint = self._paint(m.group(2), style, 1.0, bbox, None)
            elif value == "currentColor":
                paint = parse_color(style.get("color")) or BLACK
            elif value != "none":
                paint = parse_color(value)
                if paint is None:
                    self.warn(f"Unsupported color {value!r} (ignored)")
        if paint is None or opacity >= 1.0:
            return paint
        if isinstance(paint, Color):
            return paint.with_alpha(round(paint.a * opacity))
        stops = tuple(
            replace(s, color=s.color.with_alpha(round(s.color.a * opacity))) for s in paint.stops
        )
        return paint.with_stops(stops)

    def _make_style(self, style: dict[str, str], factor: float, bbox: BBox | None) -> Style:
        for prop, label in (
            ("filter", "filters"),
            ("marker-start", "markers"),
            ("marker-mid", "markers"),
            ("marker-end", "markers"),
        ):
            if style.get(prop, "none") != "none":
                self.warn(f"Unsupported {label} (ignored)")
        if style.get("stroke-dasharray", "none") not in ("none", ""):
            self.warn("Unsupported dashed strokes (drawn solid)")
        fill = self._paint(
            style.get("fill"), style, self._opacity(style, "fill-opacity"), bbox, BLACK
        )
        stroke = self._paint(
            style.get("stroke"), style, self._opacity(style, "stroke-opacity"), bbox, None
        )
        ref = (self.width**2 + self.height**2) ** 0.5 / 2**0.5
        try:
            cap = LineCap(style.get("stroke-linecap", "butt"))
        except ValueError:
            cap = LineCap.BUTT
        try:
            join = LineJoin(style.get("stroke-linejoin", "miter"))
        except ValueError:
            join = LineJoin.MITER  # e.g. "miter-clip", "arcs"
        try:
            miter = float(style.get("stroke-miterlimit", "4"))
        except ValueError:
            miter = 4.0
        return Style(
            fill=fill,
            stroke=stroke,
            stroke_width=parse_length(style.get("stroke-width"), reference=ref, default=1.0),
            opacity=self._opacity(style, "opacity") * factor,
            stroke_linecap=cap,
            stroke_linejoin=join,
            stroke_miterlimit=max(1.0, miter),
            fill_rule=FillRule.EVENODD if style.get("fill-rule") == "evenodd" else FillRule.NONZERO,
        )

    # --- gradients ------------------------------------------------------------------------

    def _gradient_chain(self, gradient_id: str) -> list[etree._Element]:
        chain: list[etree._Element] = []
        current = self.by_id.get(gradient_id)
        while current is not None and current not in chain:
            if _local(current.tag) not in ("linearGradient", "radialGradient"):
                if _local(current.tag) == "pattern":
                    self.warn("Unsupported pattern fills (ignored)")
                break
            chain.append(current)
            href = current.get(f"{{{XLINK_NS}}}href") or current.get("href") or ""
            current = self.by_id.get(href[1:]) if href.startswith("#") else None
        return chain

    @staticmethod
    def _attr(chain: list[etree._Element], name: str) -> str | None:
        for el in chain:
            if el.get(name) is not None:
                return el.get(name)
        return None

    def _stops(self, chain: list[etree._Element]) -> tuple[GradientStop, ...]:
        for el in chain:
            stop_elements = [s for s in el if _local(s.tag) == "stop"]
            if not stop_elements:
                continue
            stops: list[GradientStop] = []
            last = 0.0
            for s in stop_elements:
                text = (s.get("offset") or "0").strip()
                try:
                    offset = float(text[:-1]) / 100 if text.endswith("%") else float(text)
                except ValueError:
                    offset = 0.0
                last = max(last, clamp01(offset))  # offsets never go backwards
                st = self._style(s, {})
                color = parse_color(st.get("stop-color", "black")) or BLACK
                alpha = self._opacity(st, "stop-opacity")
                stops.append(GradientStop(last, color.with_alpha(round(color.a * alpha))))
            return tuple(stops)
        return ()

    def _gradient(self, gradient_id: str, bbox: BBox | None) -> Gradient | None:
        chain = self._gradient_chain(gradient_id)
        if not chain:
            return None
        stops = self._stops(chain)
        if not stops:
            return None  # a gradient without stops paints nothing
        units = self._attr(chain, "gradientUnits") or "objectBoundingBox"
        bbox_units = units != "userSpaceOnUse"
        transform = parse_transform(self._attr(chain, "gradientTransform"))
        if bbox_units:
            if bbox is None or bbox.width <= 0 or bbox.height <= 0:
                return None
            transform = (
                Transform.translate(bbox.x, bbox.y)
                @ Transform.scale(bbox.width, bbox.height)
                @ transform
            )

        def length(name: str, default: str, ref: float) -> float:
            text = self._attr(chain, name) or default
            if bbox_units:
                text = text.strip()
                return float(text[:-1]) / 100 if text.endswith("%") else parse_length(text)
            return parse_length(text, reference=ref)

        try:
            spread = Spread(self._attr(chain, "spreadMethod") or "pad")
        except ValueError:
            spread = Spread.PAD
        w, h = self.width, self.height
        diag = (w**2 + h**2) ** 0.5 / 2**0.5
        if _local(chain[0].tag) == "linearGradient":
            return LinearGradient(
                stops=stops,
                spread=spread,
                transform=transform,
                x1=length("x1", "0%", w),
                y1=length("y1", "0%", h),
                x2=length("x2", "100%", w),
                y2=length("y2", "0%", h),
            )
        cx = length("cx", "50%", w)
        cy = length("cy", "50%", h)
        fx = length("fx", self._attr(chain, "cx") or "50%", w)
        fy = length("fy", self._attr(chain, "cy") or "50%", h)
        return RadialGradient(
            stops=stops, spread=spread, transform=transform,
            cx=cx, cy=cy, r=length("r", "50%", diag), fx=fx, fy=fy,
        )  # fmt: skip

    # --- elements -------------------------------------------------------------------------

    def _unique_id(self, svg_id: str | None, kind: str) -> str:
        if svg_id and re.fullmatch(r"[A-Za-z_][\w.-]*", svg_id) and svg_id not in self.used_ids:
            self.used_ids.add(svg_id)
            return svg_id
        new = new_id(kind)
        self.used_ids.add(new)
        return new

    def _convert(
        self, el: etree._Element, parent_style: dict[str, str], extra: Transform, factor: float
    ) -> Node | None:
        """Node for ``el``; ``extra`` is applied after its own transform (for ``use``)."""
        if not isinstance(el.tag, str):
            return None
        tag = _local(el.tag)
        if _ns(el.tag) not in (SVG_NS, ""):
            return None  # foreign elements (sodipodi:namedview, metadata...)
        if tag in SKIPPED_SILENTLY:
            return None
        style = self._style(el, parent_style)
        transform = extra @ parse_transform(el.get("transform"))
        kind = "group" if tag in ("g", "a", "switch", "use") else tag
        common = {
            "id": self._unique_id(el.get("id"), kind),
            "name": el.get(f"{{{INKSCAPE_NS}}}label") or "",
            "transform": transform,
            "visible": self._visible(style),
            "locked": el.get(f"{{{SODIPODI_NS}}}insensitive") == "true",
        }
        if tag in ("g", "a", "switch"):
            group = Group(**common)
            child_factor = factor * self._opacity(style, "opacity")
            if child_factor < 1.0 and len(el):
                self.warn("Group opacity applied to each child (approximation)")
            children = list(el)
            if tag == "switch":
                children = children[:1]
            for child in children:
                node = self._convert(child, style, Transform(), child_factor)
                if node is not None:
                    group.append(node)
            self._clips(group, style)
            self._read_center(el, group)
            return group
        if tag == "use":
            return self._use(el, style, common, factor)
        if tag == "text":
            element, style = self._text(el, style)
        else:
            element = self._element(el, tag)
        if element is None:
            if tag == "flowRoot":
                self.warn("Unsupported flowed text (ignored; convert it to paths in Inkscape)")
            elif tag == "image":
                self.warn("Unsupported images (ignored)")
            elif tag == "style":
                self.warn("Unsupported <style> stylesheets (ignored)")
            elif tag not in ("rect", "circle", "ellipse", "line", "polyline", "polygon", "path"):
                self.warn(f"Unsupported element <{tag}> (ignored)")
            return None
        for key, value in common.items():
            setattr(element, key, value)
        element.style = self._make_style(style, factor, element.outline().bbox())
        self._clips(element, style)
        self._read_center(el, element)
        return element

    def _clips(self, node: Element | Group, style: dict[str, str]) -> None:
        """Set ``node``'s clip and mask from ``clip-path`` / ``mask`` references."""
        for prop, kind, tag, units_attr in (
            ("clip-path", "clip", "clipPath", "clipPathUnits"),
            ("mask", "mask", "mask", "maskContentUnits"),
        ):
            ref = style.get(prop, "none").strip()
            if ref == "none":
                continue
            match = re.fullmatch(r"url\(\s*['\"]?#([^)'\"\s]+)['\"]?\s*\)", ref)
            target = self.by_id.get(match.group(1)) if match else None
            if target is None or _local(target.tag) != tag or self._use_depth > 16:
                self.warn(f"{tag} reference with a missing target (ignored)")
                continue
            self._use_depth += 1
            try:
                holder = self._clip_content(target, kind)
            finally:
                self._use_depth -= 1
            if holder is None:
                continue
            if target.get(units_attr) == "objectBoundingBox":
                local = node_area(node).transformed(node.transform.inverted()).bbox()
                if local is None:
                    continue
                holder.transform = (
                    Transform.translate(local.x, local.y)
                    @ Transform.scale(local.width, local.height)
                    @ holder.transform
                )
            setattr(node, kind, holder)

    def _clip_content(self, target: etree._Element, kind: str) -> Node | None:
        """The children of a ``clipPath`` / ``mask`` as one node (a group if several)."""
        style = self._style(target, {})
        nodes = [n for n in (self._convert(c, style, Transform(), 1.0) for c in target) if n]
        if not nodes:
            return None
        holder = nodes[0] if len(nodes) == 1 else Group(id=self._unique_id(None, kind))
        if len(nodes) > 1:
            for n in nodes:
                holder.append(n)
        holder.transform = parse_transform(target.get("transform")) @ holder.transform
        return holder

    def _use(
        self, el: etree._Element, style: dict[str, str], common: dict[str, object], factor: float
    ) -> Node | None:
        href = el.get(f"{{{XLINK_NS}}}href") or el.get("href") or ""
        source = self.by_id.get(href[1:]) if href.startswith("#") else None
        if source is None or self._use_depth > 16:
            self.warn("Clones (<use>) with a missing target (ignored)")
            return None
        offset = Transform.translate(parse_length(el.get("x")), parse_length(el.get("y")))
        self._use_depth += 1
        try:
            if _local(source.tag) == "symbol":
                inner = Group(id=self._unique_id(None, "group"))
                for child in source:
                    node = self._convert(child, style, Transform(), factor)
                    if node is not None:
                        inner.append(node)
                copy: Node | None = inner
            else:
                copy = self._convert(source, style, Transform(), factor)
        finally:
            self._use_depth -= 1
        if copy is None:
            return None
        group = Group(**common)  # type: ignore[arg-type]
        group.transform = group.transform @ offset
        group.append(copy)
        return group

    def _text(
        self, el: etree._Element, style: dict[str, str]
    ) -> tuple[Text | None, dict[str, str]]:
        """``Text`` for ``<text>`` and the style it takes (that of the first
        line, as Inkscape often styles the tspans)."""
        preserve = el.get("{http://www.w3.org/XML/1998/namespace}space") == "preserve"

        def clean(text: str | None) -> str:
            # SVG turns newlines into spaces and, without xml:space, collapses runs.
            text = re.sub(r"[\r\n\t]", " ", text or "")
            return text if preserve else re.sub(r" +", " ", text)

        lines: list[str] = []
        current: list[str] = [clean(el.text)]
        line_ys: list[float] = []
        origin: Point | None = None
        styles: list[dict[str, str]] = []
        for child in el:
            if not isinstance(child.tag, str):
                continue
            tag = _local(child.tag)
            if tag == "textPath":
                self.warn("Unsupported text on path (ignored)")
                return None, style
            if tag == "tspan":
                child_style = self._style(child, style)
                content = clean("".join(child.itertext()))
                if child.get(f"{{{SODIPODI_NS}}}role") == "line":
                    if "".join(current).strip():
                        lines.append("".join(current))
                    current = []
                    lines.append(content)
                    numbers = parse_numbers(child.get("y"))
                    if numbers:
                        line_ys.append(numbers[0])
                    if origin is None and child.get("x") and child.get("y"):
                        origin = Point(parse_numbers(child.get("x"))[0], numbers[0])
                else:
                    current.append(content)
                if content:
                    styles.append({k: v for k, v in child_style.items() if k in TEXT_STYLE_KEYS})
            current.append(clean(child.tail))
        if "".join(current).strip() or not lines:
            lines.append("".join(current))
        if not any(line.strip() for line in lines):
            return None, style
        if styles:
            if any(s != styles[0] for s in styles[1:]):
                self.warn("Text with several styles: the first one is used")
            style = style | styles[0]
        if origin is None:
            xs, ys = parse_numbers(el.get("x")), parse_numbers(el.get("y"))
            origin = Point(xs[0] if xs else 0.0, ys[0] if ys else 0.0)
        size = parse_length(style.get("font-size"), self.height, 16.0)
        if size <= 0:
            size = 16.0
        text = Text(
            x=origin.x,
            y=origin.y,
            text="\n".join(line if preserve else line.strip() for line in lines),
            font_family=style.get("font-family", "sans-serif").strip(),
            font_size=size,
            font_weight=_font_weight(style.get("font-weight")),
            italic=style.get("font-style", "normal") in ("italic", "oblique"),
            anchor=_text_anchor(style.get("text-anchor")),
            line_height=_line_height(style.get("line-height"), size, line_ys),
            letter_spacing=parse_length(style.get("letter-spacing"), size, 0.0),
        )
        return text, style

    @staticmethod
    def _spiral(el: etree._Element) -> Spiral | None:
        """Inkscape spiral parameters (``sodipodi:type="spiral"``); None if unusable."""
        radius = _sodipodi_float(el, "radius", 0.0)
        if radius <= 0:
            return None
        return Spiral(
            cx=_sodipodi_float(el, "cx", 0.0),
            cy=_sodipodi_float(el, "cy", 0.0),
            radius=radius,
            revolutions=min(max(_sodipodi_float(el, "revolution", 3.0), 0.05), 1024.0),
            expansion=min(max(_sodipodi_float(el, "expansion", 1.0), 0.0), 1000.0),
            argument=_sodipodi_float(el, "argument", 0.0),
            t0=min(max(_sodipodi_float(el, "t0", 0.0), 0.0), 0.999),
        )

    def _element(self, el: etree._Element, tag: str) -> Element | None:
        w, h = self.width, self.height
        diag = (w**2 + h**2) ** 0.5 / 2**0.5

        def length(name: str, ref: float) -> float:
            return parse_length(el.get(name), reference=ref)

        if tag == "path" and el.get(f"{{{SODIPODI_NS}}}type") == "spiral":
            spiral = self._spiral(el)
            if spiral is not None:
                return spiral
        if tag == "path":
            try:
                data = parse_path_data(el.get("d") or "")
            except PathDataError as exc:
                self.warn(f"Path data error, kept up to the error: {exc}")
                data = exc.partial
            if data.is_empty():
                return None
            return Path(data=data.with_node_types(el.get(f"{{{SODIPODI_NS}}}nodetypes")))
        if tag == "rect":
            width, height = length("width", w), length("height", h)
            if width <= 0 or height <= 0:
                return None
            rx_text, ry_text = el.get("rx"), el.get("ry")
            rx = parse_length(rx_text, w) if rx_text not in (None, "auto") else None
            ry = parse_length(ry_text, h) if ry_text not in (None, "auto") else None
            # Missing/auto radii stay 0: the model, like SVG, then uses the other one.
            rx, ry = rx or 0.0, ry or 0.0
            return Rect(
                x=length("x", w), y=length("y", h), width=width, height=height, rx=rx, ry=ry
            )
        if tag == "circle":
            r = length("r", diag)
            if r <= 0:
                return None
            return Ellipse(cx=length("cx", w), cy=length("cy", h), rx=r, ry=r)
        if tag == "ellipse":
            rx, ry = length("rx", w), length("ry", h)
            if rx <= 0 or ry <= 0:
                return None
            return Ellipse(cx=length("cx", w), cy=length("cy", h), rx=rx, ry=ry)
        if tag == "line":
            p1 = Point(length("x1", w), length("y1", h))
            p2 = Point(length("x2", w), length("y2", h))
            return Path(data=PathData((polyline([p1, p2]),)).with_node_types(None))
        if tag in ("polyline", "polygon"):
            numbers = parse_numbers(el.get("points"))
            points = [Point(numbers[i], numbers[i + 1]) for i in range(0, len(numbers) - 1, 2)]
            if len(points) < 2:
                return None
            if tag == "polygon":
                return Polygon(points=points)
            return Path(data=PathData((polyline(points),)).with_node_types(None))
        return None


def _sodipodi_float(el: etree._Element, name: str, default: float) -> float:
    try:
        return float(el.get(f"{{{SODIPODI_NS}}}{name}", default))
    except ValueError:
        return default


def _font_weight(value: str | None) -> int:
    value = (value or "normal").strip().lower()
    if value in ("bold", "bolder"):
        return BOLD_WEIGHT
    try:
        return min(max(int(float(value)), 100), 900)
    except ValueError:
        return NORMAL_WEIGHT


def _text_anchor(value: str | None) -> TextAnchor:
    try:
        return TextAnchor((value or "start").strip())
    except ValueError:
        return TextAnchor.START


def _line_height(value: str | None, size: float, line_ys: list[float]) -> float:
    """Line height as a multiple of the font size (Inkscape writes a number;
    lengths and percentages are converted; without it the tspan positions tell)."""
    value = (value or "").strip()
    if value and value != "normal":
        if value.endswith("%"):
            return parse_length(value, 1.0, 1.25)
        number = parse_length(value, 1.0, 1.25)
        return number / size if re.search(r"[a-z]", value) else number
    if len(line_ys) >= 2 and line_ys[1] > line_ys[0]:
        return (line_ys[1] - line_ys[0]) / size
    return 1.25


def layers_as_groups(doc: Document) -> list[Group]:
    """Turn the layers of an imported document into groups (for importing into
    another document). Nodes are detached from ``doc``."""
    groups: list[Group] = []
    for layer in list(doc.layers()):
        doc.remove(layer)
        group = Group(
            name=layer.name, transform=layer.transform, visible=layer.visible, locked=layer.locked
        )
        for child in list(layer.children):
            layer.remove(child)
            group.append(child)
        if group.children:
            groups.append(group)
    return groups


def import_svg_bytes(data: bytes) -> ImportResult:
    parser = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True, recover=True)
    try:
        root = etree.fromstring(data, parser)
    except etree.XMLSyntaxError as exc:
        raise SvgImportError(tr("Invalid XML: {0}").format(exc)) from exc
    if root is None:
        raise SvgImportError(tr("Empty document"))
    importer = _Importer(root)
    doc = importer.run()
    warnings = [f"{msg} ({n} times)" if n > 1 else msg for msg, n in importer.warnings.items()]
    return ImportResult(doc, warnings)


def import_svg(path: str | FilePath) -> ImportResult:
    return import_svg_bytes(FilePath(path).read_bytes())
