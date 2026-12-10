"""Document → standard SVG 1.1 that browsers and Inkscape open correctly.

- Layers become Inkscape layers (``<g inkscape:groupmode="layer">``) with
  ``inkscape:label``; locked nodes get ``sodipodi:insensitive``; hidden ones
  ``display:none``.
- Shapes keep their SVG element (``rect``, ``ellipse``/``circle``,
  ``polygon``); stars are written as ``polygon``; paths as ``path`` with
  ``sodipodi:nodetypes`` so node types survive a round trip through Inkscape.
- Styles are written in the ``style`` attribute; colors as ``#rrggbb`` plus a
  separate opacity, which every renderer understands.
- Text is written as Inkscape does: ``<text xml:space="preserve">`` with one
  ``<tspan sodipodi:role="line">`` per line and the font in the style. With
  ``text_to_path`` it becomes a ``path`` of the glyph outlines instead (with
  ``aria-label`` holding the text), so it looks the same without the font.
- Clips and masks go to ``<defs>`` as ``clipPath`` / ``mask`` in the owner's
  user space, referenced with ``clip-path`` / ``mask``.
- Gradients go to ``<defs>`` with ``gradientUnits="userSpaceOnUse"`` (one per
  painted element, referenced with ``url(#id)``).

Numbers are written losslessly (shortest repr) unless ``precision`` is given.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path as FilePath

from lxml import etree

from chareditor.core.document import Container, Document, Group, Layer, Node
from chareditor.core.elements import (
    Element,
    Ellipse,
    Path,
    Polygon,
    Rect,
    Spiral,
    Star,
    Text,
    node_bbox,
)
from chareditor.core.geometry.boolean import stroke_outline
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.gradient_bands import GradientBands, bent_bands
from chareditor.core.rig import REST, Display
from chareditor.core.style import Color, LinearGradient, Paint, RadialGradient, Spread, Style
from chareditor.core.svg.attributes import format_style, format_transform
from chareditor.core.svg.importer import INKSCAPE_NS, SODIPODI_NS, SVG_NS, XLINK_NS
from chareditor.core.svg.path_data import format_number, format_path_data
from chareditor.core.text import BOLD_WEIGHT, NORMAL_WEIGHT, TextAnchor

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
_TEXT_ALIGN = {TextAnchor.START: "start", TextAnchor.MIDDLE: "center", TextAnchor.END: "end"}

NSMAP = {None: SVG_NS, "xlink": XLINK_NS, "inkscape": INKSCAPE_NS, "sodipodi": SODIPODI_NS}


def _q(ns: str, name: str) -> str:
    return f"{{{ns}}}{name}"


# A bent gradient is many flat bands: coarser than on screen, as a file of them gets big fast.
SVG_COLOR_STEP = 5
BAND_DECIMALS = 2
BAND_OVERLAP = "0.5"


class _Exporter:
    def __init__(
        self,
        doc: Document,
        precision: int | None,
        text_to_path: bool,
        display: Display | None = None,
        area: BBox | None = None,
        scale: float = 1.0,
        omit: frozenset[str] = frozenset(),
    ) -> None:
        self.doc = doc
        self.display = display or REST
        self.area = area
        self.scale = scale
        self.omit = omit
        self.precision = precision
        self.text_to_path = text_to_path
        self.defs: etree._Element | None = None
        self.root: etree._Element | None = None
        self._gradient_count = 0

    def n(self, value: float) -> str:
        return format_number(value, self.precision)

    def run(self) -> etree._Element:
        doc = self.doc
        root = etree.Element(_q(SVG_NS, "svg"), nsmap=NSMAP)
        root.set("version", "1.1")
        area = self.area or BBox(0.0, 0.0, doc.width, doc.height)
        root.set("width", self.n(area.width * self.scale))
        root.set("height", self.n(area.height * self.scale))
        root.set(
            "viewBox",
            f"{self.n(area.x)} {self.n(area.y)} {self.n(area.width)} {self.n(area.height)}",
        )
        self.root = root
        self.defs = etree.SubElement(root, _q(SVG_NS, "defs"))
        if doc.background is not None:
            view = etree.SubElement(root, _q(SODIPODI_NS, "namedview"))
            view.set("pagecolor", doc.background.to_hex(False))
            view.set(_q(INKSCAPE_NS, "pageopacity"), self.n(doc.background.alpha_f))
        for child in doc.children:
            self._node(root, child)
        if not len(self.defs):
            root.remove(self.defs)
        return root

    # --- nodes -----------------------------------------------------------------

    def _node(self, parent: etree._Element, node: Node) -> None:
        if node.id in self.omit:
            return
        el = self._element_for(node)
        if el is None:
            return
        parent.append(el)
        el.set("id", node.id)
        if node.name:
            el.set(_q(INKSCAPE_NS, "label"), node.name)
        local = node.transform
        if node.id in self.display.deltas:
            # Posed: the node's world transform with its bone's delta.
            world = self.display.deltas[node.id] @ node.world_transform()
            local = node.parent_world_transform().inverted() @ world
        transform = format_transform(local)
        if transform:
            el.set("transform", transform)
        if node.locked:
            el.set(_q(SODIPODI_NS, "insensitive"), "true")
        style: dict[str, str] = {}
        bands = self._bent_paints(node)
        if bands is not None:
            shown = self.display.style(node)
            if shown.opacity < 1:
                style["opacity"] = self.n(shown.opacity)
        elif isinstance(node, Element):
            style = self._style(self.display.style(node), node.id)
        if isinstance(node, Text) and not self.text_to_path and self._bent(node) is None:
            style |= self._text_style(node)
        if not self.display.shown(node):
            style["display"] = "none"
        if style:
            el.set("style", format_style(style))
        if isinstance(node, Element | Group):
            self._clips(el, node)
            self._center(el, node)
        if bands is not None:
            assert isinstance(node, Element)
            self._bent_shape(el, node, *bands)
        if isinstance(node, Container):
            for child in node.children:
                self._node(el, child)

    def _bent_paints(self, node: Node) -> tuple[GradientBands | None, GradientBands | None] | None:
        """Its fill and stroke as bands, if a mesh bends a gradient of it."""
        if not isinstance(node, Element):
            return None
        style = self.display.style(node)
        meshes = self.display.meshes
        fill = bent_bands(node, style.fill, meshes, step=SVG_COLOR_STEP)
        stroke = None
        if style.stroke is not None and style.stroke_width > 0:
            reach = style.stroke_width * max(1.0, style.stroke_miterlimit)
            stroke = bent_bands(node, style.stroke, meshes, reach, SVG_COLOR_STEP)
        return None if fill is None and stroke is None else (fill, stroke)

    def _bent_shape(
        self,
        el: etree._Element,
        node: Element,
        fill: GradientBands | None,
        stroke: GradientBands | None,
    ) -> None:
        """The shape as a group: each gradient as flat bands inside its area, and the flat paint,
        if any, as a plain path. Bands are not smoothed, which would show their shared edges."""
        style = self.display.style(node)
        outline = self.display.deformed.get(node.id) or node.shown_outline(self.display.meshes)
        d = format_path_data(outline, self.precision)
        if fill is not None:
            self._bands(el, f"{node.id}-fill", d, style.fill_rule.value, fill)
        else:
            plain = etree.SubElement(el, _q(SVG_NS, "path"))
            plain.set("d", d)
            plain.set(
                "style",
                format_style(self._style(replace(style, stroke=None, opacity=1.0), node.id)),
            )
        if stroke is not None:
            area = stroke_outline(
                outline,
                style.stroke_width,
                style.stroke_linecap,
                style.stroke_linejoin,
                style.stroke_miterlimit,
            )
            self._bands(
                el, f"{node.id}-stroke", format_path_data(area, self.precision), "nonzero", stroke
            )
        elif style.stroke is not None:
            plain = etree.SubElement(el, _q(SVG_NS, "path"))
            plain.set("d", d)
            plain.set(
                "style", format_style(self._style(replace(style, fill=None, opacity=1.0), node.id))
            )

    def _bands(
        self, parent: etree._Element, ref_id: str, area: str, rule: str, bands: GradientBands
    ) -> None:
        assert self.defs is not None
        clip = etree.SubElement(self.defs, _q(SVG_NS, "clipPath"))
        clip.set("id", ref_id)
        clip.set("clipPathUnits", "userSpaceOnUse")
        shape = etree.SubElement(clip, _q(SVG_NS, "path"))
        shape.set("d", area)
        shape.set("clip-rule", rule)
        holder = etree.SubElement(parent, _q(SVG_NS, "g"))
        holder.set("clip-path", f"url(#{ref_id})")
        holder.set("shape-rendering", "crispEdges")
        for band, color in enumerate(bands.colors):
            if color.a == 0:
                continue
            path = etree.SubElement(holder, _q(SVG_NS, "path"))
            path.set("d", " ".join(self._polygon(p) for p in bands.polygons(band)))
            path.set("fill", color.to_hex(False))
            path.set("fill-rule", "evenodd")
            if color.a < 255:
                path.set("fill-opacity", self.n(round(color.alpha_f, 4)))
            else:
                # An outline of its colour closes the gap between bands in a viewer that does
                # not honour crispEdges. See-through bands cannot overlap: it would show.
                path.set("stroke", color.to_hex(False))
                path.set("stroke-width", BAND_OVERLAP)

    def _polygon(self, points: tuple[Point, ...]) -> str:
        """A band's outline, short: each point from the one before, at a fixed precision. The
        steps are between rounded places, so neighbouring bands still share exact points."""
        places = [(round(p.x, BAND_DECIMALS), round(p.y, BAND_DECIMALS)) for p in points]
        x, y = places[0]
        parts = [f"M{format_number(x)},{format_number(y)}l"]
        for nx, ny in places[1:]:
            parts.append(
                f"{format_number(round(nx - x, BAND_DECIMALS))},"
                f"{format_number(round(ny - y, BAND_DECIMALS))}"
            )
            x, y = nx, ny
        return " ".join(parts) + "z"

    def _bent(self, node: Node) -> PathData | None:
        """The outline bones or a mesh give the element, if they change it."""
        bent = self.display.deformed.get(node.id)
        if bent is None and isinstance(node, Element) and node.has_active_mesh():
            return node.shown_outline()
        return bent

    def _element_for(self, node: Node) -> etree._Element | None:
        n = self.n
        if self._bent_paints(node) is not None:
            return etree.Element(_q(SVG_NS, "g"))
        bent = self._bent(node)
        if bent is not None:  # as bones or a mesh show it, whatever kind of shape it is
            el = etree.Element(_q(SVG_NS, "path"))
            el.set("d", format_path_data(bent, self.precision))
            return el
        if isinstance(node, Layer):
            el = etree.Element(_q(SVG_NS, "g"))
            el.set(_q(INKSCAPE_NS, "groupmode"), "layer")
            if not node.name:
                el.set(_q(INKSCAPE_NS, "label"), node.id)
            return el
        if isinstance(node, Group):
            return etree.Element(_q(SVG_NS, "g"))
        if isinstance(node, Rect):
            el = etree.Element(_q(SVG_NS, "rect"))
            for key in ("x", "y", "width", "height"):
                el.set(key, n(getattr(node, key)))
            # A missing radius takes the other one, in SVG and in the model.
            if node.rx > 0:
                el.set("rx", n(node.rx))
            if node.ry > 0:
                el.set("ry", n(node.ry))
            return el
        if isinstance(node, Ellipse):
            if abs(node.rx - node.ry) < 1e-12:
                el = etree.Element(_q(SVG_NS, "circle"))
                el.set("r", n(node.rx))
            else:
                el = etree.Element(_q(SVG_NS, "ellipse"))
                el.set("rx", n(node.rx))
                el.set("ry", n(node.ry))
            el.set("cx", n(node.cx))
            el.set("cy", n(node.cy))
            return el
        if isinstance(node, Polygon | Star):
            points = node.points if isinstance(node, Polygon) else node.vertices()
            el = etree.Element(_q(SVG_NS, "polygon"))
            el.set("points", " ".join(f"{n(p.x)},{n(p.y)}" for p in points))
            return el
        if isinstance(node, Spiral):
            # Inkscape's spiral: a path plus its parameters, so Inkscape keeps editing it.
            el = etree.Element(_q(SVG_NS, "path"))
            el.set("d", format_path_data(node.outline(), self.precision))
            el.set(_q(SODIPODI_NS, "type"), "spiral")
            for attr, value in (
                ("cx", node.cx), ("cy", node.cy), ("expansion", node.expansion),
                ("revolution", node.revolutions), ("radius", node.radius),
                ("argument", node.argument), ("t0", node.t0),
            ):  # fmt: skip
                el.set(_q(SODIPODI_NS, attr), n(value))
            return el
        if isinstance(node, Text):
            return self._text(node)
        if isinstance(node, Path):
            el = etree.Element(_q(SVG_NS, "path"))
            el.set("d", format_path_data(node.data, self.precision))
            el.set(_q(SODIPODI_NS, "nodetypes"), node.data.node_types_string())
            return el
        return None

    def _center(self, el: etree._Element, node: Element | Group) -> None:
        """Pivot as Inkscape's rotation center: offset from the geometric bbox
        center, with y pointing up (at rest, like the stored art)."""
        box = node_bbox(node)
        if node.pivot is None or box is None:
            return
        center = node.world_transform().map(node.pivot)
        dx, dy = center.x - box.center.x, -(center.y - box.center.y)
        if abs(dx) > 1e-9:
            el.set(_q(INKSCAPE_NS, "transform-center-x"), self.n(dx))
        if abs(dy) > 1e-9:
            el.set(_q(INKSCAPE_NS, "transform-center-y"), self.n(dy))

    def _clips(self, el: etree._Element, node: Element | Group) -> None:
        """``clipPath`` / ``mask`` in ``<defs>`` for the node's clip and mask (in
        the node's user space, as stored)."""
        assert self.defs is not None
        for kind, tag, attr in (("clip", "clipPath", "clip-path"), ("mask", "mask", "mask")):
            holder = getattr(node, kind)
            if holder is None:
                continue
            ref_id = f"{kind}-{node.id}"
            ref = etree.SubElement(self.defs, _q(SVG_NS, tag))
            ref.set("id", ref_id)
            if tag == "clipPath":
                ref.set("clipPathUnits", "userSpaceOnUse")
            self._node(ref, holder)
            el.set(attr, f"url(#{ref_id})")

    def _text(self, node: Text) -> etree._Element:
        n = self.n
        if self.text_to_path:
            el = etree.Element(_q(SVG_NS, "path"))
            el.set("d", format_path_data(node.outline(), self.precision))
            el.set("aria-label", node.text.replace("\n", " "))
            return el
        el = etree.Element(_q(SVG_NS, "text"))
        el.set(XML_SPACE, "preserve")
        el.set("x", n(node.x))
        el.set("y", n(node.y))
        layout = node.layout()
        for i, line in enumerate(layout.lines):
            tspan = etree.SubElement(el, _q(SVG_NS, "tspan"))
            tspan.set(_q(SODIPODI_NS, "role"), "line")
            tspan.set("x", n(node.x))
            tspan.set("y", n(node.y + layout.baseline(i)))
            tspan.text = line
        return el

    def _text_style(self, node: Text) -> dict[str, str]:
        n = self.n
        result = {
            "font-size": f"{n(node.font_size)}px",
            "line-height": n(node.line_height),
            "font-family": node.font_family,
        }
        if node.font_weight != NORMAL_WEIGHT:
            result["font-weight"] = (
                "bold" if node.font_weight == BOLD_WEIGHT else str(node.font_weight)
            )
        if node.italic:
            result["font-style"] = "italic"
        if node.anchor != TextAnchor.START:
            result["text-anchor"] = node.anchor.value
            result["text-align"] = _TEXT_ALIGN[node.anchor]
        if node.letter_spacing:
            result["letter-spacing"] = f"{n(node.letter_spacing)}px"
        return result

    # --- styles -------------------------------------------------------------------

    def _paint(self, paint: Paint | None, owner: str, role: str) -> tuple[str, float]:
        """(SVG paint, opacity) for a fill or stroke."""
        if paint is None:
            return "none", 1.0
        if isinstance(paint, Color):
            return paint.to_hex(False), paint.alpha_f
        return f"url(#{self._gradient(paint, owner, role)})", 1.0

    def _style(self, style: Style, owner: str) -> dict[str, str]:
        n = self.n
        result: dict[str, str] = {}
        fill, fill_opacity = self._paint(style.fill, owner, "fill")
        result["fill"] = fill
        if fill_opacity < 1:
            result["fill-opacity"] = n(round(fill_opacity, 4))
        if style.fill_rule.value != "nonzero":
            result["fill-rule"] = style.fill_rule.value
        stroke, stroke_opacity = self._paint(style.stroke, owner, "stroke")
        result["stroke"] = stroke
        if style.stroke is not None:
            result["stroke-width"] = n(style.stroke_width)
            if stroke_opacity < 1:
                result["stroke-opacity"] = n(round(stroke_opacity, 4))
            result["stroke-linecap"] = style.stroke_linecap.value
            result["stroke-linejoin"] = style.stroke_linejoin.value
            result["stroke-miterlimit"] = n(style.stroke_miterlimit)
        if style.opacity < 1:
            result["opacity"] = n(style.opacity)
        return result

    def _gradient(self, g: LinearGradient | RadialGradient, owner: str, role: str) -> str:
        assert self.defs is not None
        n = self.n
        self._gradient_count += 1
        gradient_id = f"{owner}-{role}-gradient"
        tag = "linearGradient" if isinstance(g, LinearGradient) else "radialGradient"
        el = etree.SubElement(self.defs, _q(SVG_NS, tag))
        el.set("id", gradient_id)
        el.set("gradientUnits", "userSpaceOnUse")
        if isinstance(g, LinearGradient):
            for key in ("x1", "y1", "x2", "y2"):
                el.set(key, n(getattr(g, key)))
        else:
            for key in ("cx", "cy", "r", "fx", "fy"):
                el.set(key, n(getattr(g, key)))
        transform = format_transform(g.transform)
        if transform:
            el.set("gradientTransform", transform)
        if g.spread != Spread.PAD:
            el.set("spreadMethod", g.spread.value)
        for stop in g.sorted_stops():
            s = etree.SubElement(el, _q(SVG_NS, "stop"))
            s.set("offset", n(stop.offset))
            s.set(
                "style",
                format_style(
                    {
                        "stop-color": stop.color.to_hex(False),
                        "stop-opacity": n(round(stop.color.alpha_f, 4)),
                    }
                ),
            )
        return gradient_id


def export_svg_bytes(
    doc: Document,
    precision: int | None = None,
    text_to_path: bool = False,
    display: Display | None = None,
    area: BBox | None = None,
    scale: float = 1.0,
    omit: frozenset[str] = frozenset(),
) -> bytes:
    """SVG of ``doc`` as ``display`` (``RigState.display``) shows it, of ``area`` instead of the
    page, ``scale`` times its size, leaving out the nodes in ``omit``."""
    root = _Exporter(doc, precision, text_to_path, display, area, scale, omit).run()
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def export_svg(
    doc: Document,
    path: str | FilePath,
    precision: int | None = None,
    text_to_path: bool = False,
    display: Display | None = None,
    area: BBox | None = None,
    scale: float = 1.0,
    omit: frozenset[str] = frozenset(),
) -> None:
    data = export_svg_bytes(doc, precision, text_to_path, display, area, scale, omit)
    FilePath(path).write_bytes(data)
