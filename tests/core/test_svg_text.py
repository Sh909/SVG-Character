import pytest
from lxml import etree

from chareditor.core.document import Document
from chareditor.core.elements import Path, Text
from chareditor.core.style import Color, Style
from chareditor.core.svg.exporter import export_svg_bytes
from chareditor.core.svg.importer import SODIPODI_NS, import_svg_bytes
from chareditor.core.text import TextAnchor

SVG = "http://www.w3.org/2000/svg"
INKSCAPE_TEXT = (
    '<text xml:space="preserve" x="10" y="40" id="title" '
    'style="font-size:20px;line-height:1.5;font-family:Arial;font-weight:bold;'
    'font-style:italic;text-anchor:middle;text-align:center;letter-spacing:2px;fill:#ff0000">'
    '<tspan sodipodi:role="line" x="12" y="42">Game</tspan>'
    '<tspan sodipodi:role="line" x="12" y="72">Over</tspan></text>'
)


def svg(body: str) -> bytes:
    return (
        f'<svg xmlns="{SVG}" xmlns:sodipodi="{SODIPODI_NS}" width="200" height="200">{body}</svg>'
    ).encode()


def imported(body: str) -> tuple[list, list[str]]:
    result = import_svg_bytes(svg(body))
    return list(result.document.layers()[0].children), result.warnings


def test_import_inkscape_text():
    (text,), warnings = imported(INKSCAPE_TEXT)
    assert warnings == []
    assert isinstance(text, Text) and text.id == "title"
    assert (text.x, text.y) == (12, 42)  # the first line's position
    assert text.text == "Game\nOver"
    assert text.font_family == "Arial" and text.font_size == 20
    assert text.font_weight == 700 and text.italic
    assert text.anchor == TextAnchor.MIDDLE
    assert text.line_height == 1.5 and text.letter_spacing == 2
    assert text.style.fill == Color(255, 0, 0)


def test_import_plain_text_whitespace_and_line_height_from_positions():
    (text,), _ = imported('<text x="5" y="9">  Hello\n   world  </text>')
    assert text.text == "Hello world" and (text.x, text.y) == (5, 9)
    assert text.font_size == 16  # CSS default
    body = (
        '<text style="font-size:10px"><tspan sodipodi:role="line" x="0" y="10">a</tspan>'
        '<tspan sodipodi:role="line" x="0" y="30">b</tspan></text>'
    )
    (text,), _ = imported(body)
    assert text.line_height == 2


def test_import_tspan_styles_and_unsupported_text():
    body = (
        '<text x="0" y="10"><tspan sodipodi:role="line" style="font-size:30px;fill:blue">A'
        '</tspan><tspan sodipodi:role="line" style="font-size:12px">B</tspan></text>'
    )
    (text,), warnings = imported(body)
    assert text.font_size == 30 and text.style.fill == Color(0, 0, 255)
    assert any("several styles" in w for w in warnings)
    nodes, warnings = imported('<text><textPath href="#p">x</textPath></text><text> </text>')
    assert nodes == [] and any("text on path" in w for w in warnings)


@pytest.fixture
def doc():
    doc = Document.new(200, 200)
    text = Text(
        id="t1", x=10, y=40, text="Game\nOver", font_family="Arial", font_size=20,
        font_weight=700, italic=True, anchor=TextAnchor.END, line_height=1.5,
        letter_spacing=2, style=Style(fill=Color(255, 0, 0), stroke=None),
    )  # fmt: skip
    doc.layers()[0].append(text)
    return doc


def test_export_like_inkscape_and_round_trip(doc):
    data = export_svg_bytes(doc)
    root = etree.fromstring(data)
    el = root.find(f".//{{{SVG}}}text")
    assert el.get("{http://www.w3.org/XML/1998/namespace}space") == "preserve"
    style = el.get("style")
    expected = (
        "font-size:20px", "line-height:1.5", "font-family:Arial", "font-weight:bold",
        "font-style:italic", "text-anchor:end", "text-align:end", "letter-spacing:2px",
    )  # fmt: skip
    assert all(part in style for part in expected)
    tspans = el.findall(f"{{{SVG}}}tspan")
    assert [t.text for t in tspans] == ["Game", "Over"]
    assert [t.get("y") for t in tspans] == ["40", "70"]
    assert all(t.get(f"{{{SODIPODI_NS}}}role") == "line" for t in tspans)
    (back,) = import_svg_bytes(data).document.layers()[0].children
    original = doc.layers()[0].children[0]
    assert isinstance(back, Text) and back.layout() == original.layout()
    assert (back.x, back.y) == (10, 40) and back.style.fill == original.style.fill


def test_export_text_as_paths(doc, fonts):
    root = etree.fromstring(export_svg_bytes(doc, text_to_path=True))
    assert root.find(f".//{{{SVG}}}text") is None
    path = root.find(f".//{{{SVG}}}path")
    assert path.get("aria-label") == "Game Over"
    (imported_path,) = import_svg_bytes(etree.tostring(root)).document.layers()[0].children
    assert isinstance(imported_path, Path)
    original = doc.layers()[0].children[0]
    assert imported_path.outline().bbox() == pytest.approx(original.outline().bbox())
