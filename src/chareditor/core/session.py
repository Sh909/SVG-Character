"""Editing session: one open document with its history, selection and settings.

The UI, the CLI and the future MCP server all drive the editor through a
``Session``, never by touching widgets.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

from chareditor.core.commands.base import Command
from chareditor.core.commands.history import History
from chareditor.core.document import Document
from chareditor.core.events import Signal
from chareditor.core.i18n import tr
from chareditor.core.project import serializer
from chareditor.core.rig import RigState
from chareditor.core.selection import Selection
from chareditor.core.style import Style
from chareditor.core.svg.importer import import_svg
from chareditor.core.text import (
    DEFAULT_FONT_FAMILY,
    DEFAULT_FONT_SIZE,
    DEFAULT_LINE_HEIGHT,
    TextAnchor,
)


@dataclass
class ShapeSettings:
    """Parameters used by the shape tools for newly created objects."""

    rect_rx: float = 0.0
    rect_ry: float = 0.0
    star_corners: int = 5
    star_inner_ratio: float = 0.5
    star_is_star: bool = True
    spiral_revolutions: float = 3.0
    spiral_expansion: float = 1.0
    spiral_t0: float = 0.0
    # Pencil: maximum distance (screen pixels) between the stroke and the fitted curve.
    pencil_smoothing: float = 4.0
    # Paint bucket: grow (> 0) or shrink the filled area, in document units.
    bucket_grow: float = 0.0
    # Eraser: width in screen pixels; cut out of objects or delete touched ones.
    eraser_width: float = 10.0
    eraser_cut: bool = True
    # Text tool: font of new texts.
    text_font_family: str = DEFAULT_FONT_FAMILY
    text_font_size: float = DEFAULT_FONT_SIZE
    text_bold: bool = False
    text_italic: bool = False
    text_anchor: TextAnchor = TextAnchor.START
    text_line_height: float = DEFAULT_LINE_HEIGHT
    text_letter_spacing: float = 0.0
    # Mesh tool: the grid of new meshes, in cells.
    mesh_rows: int = 3
    mesh_cols: int = 3
    # Contour Mesh tool: how many points Auto places.
    contour_points: int = 12


@dataclass
class SnapSettings:
    """What the tools snap to (see ``tools/snapping.py``)."""

    enabled: bool = True
    grid: bool = True
    nodes: bool = True
    edges: bool = True
    bbox: bool = True
    page: bool = True
    tolerance_px: float = 8.0
    # The grid only attracts while it is shown (set by the UI).
    grid_visible: bool = False


@dataclass
class EditorSettings:
    default_style: Style = field(default_factory=Style)
    shapes: ShapeSettings = field(default_factory=ShapeSettings)
    snap: SnapSettings = field(default_factory=SnapSettings)
    # Path ▸ Simplify tolerance as a fraction of the selection size (Inkscape's default).
    simplify_threshold: float = 0.002
    # Paste (Ctrl+V) moves each successive paste by this many document units.
    paste_offset: float = 10.0
    # Arrow keys move the selection this many document units (Shift: ten times).
    arrow_step: float = 2.0
    # SVG export writes texts as glyph paths (looks the same without the font).
    svg_text_to_path: bool = False

    def drawn_path_style(self, closed: bool) -> Style:
        """Style for pen/pencil paths: open ones get no fill (as in Inkscape)."""
        return self.default_style if closed else replace(self.default_style, fill=None)


class Session:
    def __init__(self, document: Document | None = None) -> None:
        doc = document or Document.new()
        self.document = doc
        self.history = History(doc)
        self.selection = Selection(doc)
        self.settings = EditorSettings()
        self.rig = RigState()
        self.path: Path | None = None
        # Emitted after a new document replaced the old one (new/open).
        self.document_replaced: Signal[Document] = Signal()
        # The gradient stop being edited: (element id, index in its stops).
        self.selected_stop: tuple[str, int] | None = None
        self.selected_stop_changed: Signal[None] = Signal()
        self.selection.changed.connect(lambda _ids: self.select_stop(None))

    def select_stop(self, stop: tuple[str, int] | None) -> None:
        if stop != self.selected_stop:
            self.selected_stop = stop
            self.selected_stop_changed.emit(None)

    def execute(self, cmd: Command) -> None:
        self.history.execute(cmd)

    def is_modified(self) -> bool:
        return not self.history.is_clean()

    def replace_document(self, doc: Document, path: Path | None = None) -> None:
        self.document = doc
        self.history.document = doc
        self.history.clear()
        self.selection.document = doc
        self.rig.reset()
        self.path = path
        self.document_replaced.emit(doc)

    def new_document(self, width: float = 512.0, height: float = 512.0) -> None:
        self.replace_document(Document.new(width, height))

    def open(self, path: str | Path) -> list[str]:
        """Open a project, or an SVG as a new unsaved document.

        Returns the import warnings (always empty for projects).
        """
        if Path(path).suffix.lower() == ".svg":
            result = import_svg(path)
            self.replace_document(result.document, None)
            return result.warnings
        self.replace_document(serializer.load(path), Path(path))
        return []

    def save(self, path: str | Path | None = None) -> None:
        target = Path(path) if path is not None else self.path
        if target is None:
            raise ValueError(tr("No file path to save to"))
        serializer.save(self.document, target)
        self.path = target
        self.history.mark_clean()
