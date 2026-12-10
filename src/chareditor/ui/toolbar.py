"""Tool box (left), tool controls bar (top) and the Inkscape tool list."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from PySide6.QtCore import QSize
from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QResizeEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFontComboBox,
    QFrame,
    QLabel,
    QMenu,
    QSizePolicy,
    QSpinBox,
    QToolBar,
    QToolButton,
    QWidget,
)

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.elements import Element, Rect, Spiral, Star, Text
from chareditor.core.geometry.path import NodeType
from chareditor.core.i18n import N_, tr
from chareditor.core.mesh import MAX_CELLS, MAX_POINTS
from chareditor.core.session import Session
from chareditor.core.text import BOLD_WEIGHT, NORMAL_WEIGHT, TextAnchor
from chareditor.render.qt_text import family_font
from chareditor.tools.base import Tool
from chareditor.tools.contour_tool import ContourMeshTool
from chareditor.tools.mesh_tool import MeshTool
from chareditor.tools.node_tool import NodeTool
from chareditor.tools.shape_builder_tool import ShapeBuilderTool
from chareditor.ui.icons import icon
from chareditor.ui.selection_ops import selection_bbox, set_selection_bbox

TOOL_ICON_SIZE = 22
TOOL_BUTTON_SIZE = 32
GROUP_GAP = 9
TOOL_BOX_MARGIN = 4
MAX_TOOL_COLUMNS = 4
CONTROL_ICON_SIZE = 18


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """A tool slot of the tool box, in Inkscape's order and with its shortcuts.

    Only tools within the app's scope are listed (see ``docs/decisions.md``)."""

    name: str  # matches ``Tool.name`` for implemented tools
    label: str
    shortcuts: tuple[str, ...]
    group: int


TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec("select", N_("Selector"), ("S", "F1"), 0),
    ToolSpec("node", N_("Node"), ("N", "F2"), 0),
    ToolSpec("booleans", N_("Shape Builder"), ("X",), 0),
    ToolSpec("rect", N_("Rectangle"), ("R", "F4"), 1),
    ToolSpec("ellipse", N_("Ellipse / Arc"), ("E", "F5"), 1),
    ToolSpec("polygon", N_("Star / Polygon"), ("*", "Shift+F9"), 1),
    ToolSpec("spiral", N_("Spiral"), ("I", "F9"), 1),
    ToolSpec("pen", N_("Pen"), ("B", "Shift+F6"), 2),
    ToolSpec("pencil", N_("Pencil"), ("P", "F6"), 2),
    ToolSpec("text", N_("Text"), ("T", "F8"), 2),
    ToolSpec("gradient", N_("Gradient"), ("G", "Ctrl+F1"), 3),
    ToolSpec("dropper", N_("Dropper"), ("D", "F7"), 3),
    ToolSpec("paintbucket", N_("Paint Bucket"), ("U", "Shift+F7"), 3),
    ToolSpec("eraser", N_("Eraser"), ("Shift+E",), 4),
    ToolSpec("measure", N_("Measure"), ("M",), 5),
    ToolSpec("zoom", N_("Zoom"), ("Z", "F3"), 5),
    # Skeleton tools (not in Inkscape).
    ToolSpec("bone", N_("Bone"), ("J",), 6),
    ToolSpec("pose", N_("Pose"), ("O",), 6),
    ToolSpec("mesh", N_("Mesh Deform"), ("Shift+M",), 6),
    ToolSpec("contour", N_("Contour Mesh"), ("Shift+K",), 6),
)

# Tool names whose icon file differs from the tool name.
_ICON_NAMES = {"ellipse": "tool-arc", "polygon": "tool-star"}


def tool_icon_name(name: str) -> str:
    return _ICON_NAMES.get(name, f"tool-{name}")


class ToolBox(QFrame):
    """Inkscape-style tool box: grouped tool buttons that wrap into more columns
    when the window is too short for one."""

    def __init__(self, tools: Sequence[Tool], on_select: Callable[[str], None]) -> None:
        super().__init__()
        self.setObjectName("toolbox")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        available = {t.name for t in tools}
        self.group = QActionGroup(self)
        self.actions_by_name: dict[str, QAction] = {}
        self._buttons: list[tuple[int, QToolButton]] = []
        for spec in TOOLS:
            action = QAction(icon(tool_icon_name(spec.name)), tr(spec.label), self)
            action.setCheckable(True)
            action.setShortcuts([QKeySequence(s) for s in spec.shortcuts])
            keys = ", ".join(spec.shortcuts)
            enabled = spec.name in available
            tip = f"{tr(spec.label)} ({keys})" if keys else tr(spec.label)
            action.setToolTip(tip if enabled else tr("{0} — not available yet").format(tip))
            action.setEnabled(enabled)
            action.triggered.connect(lambda _=False, n=spec.name: on_select(n))
            self.group.addAction(action)
            self.addAction(action)
            self.actions_by_name[spec.name] = action
            button = QToolButton(self)
            button.setDefaultAction(action)
            button.setIconSize(QSize(TOOL_ICON_SIZE, TOOL_ICON_SIZE))
            button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
            button.setAutoRaise(True)
            self._buttons.append((spec.group, button))
        self._columns = 0
        self._relayout()

    def set_checked(self, name: str) -> None:
        self.actions_by_name[name].setChecked(True)

    def _positions(self, columns: int) -> tuple[list[tuple[int, int]], int]:
        """Button positions in ``columns`` columns, and the height they need. Groups stay
        together, each starting on a new row."""
        gap = GROUP_GAP if columns == 1 else GROUP_GAP // 2
        y, col, last_group = TOOL_BOX_MARGIN, 0, self._buttons[0][0]
        positions: list[tuple[int, int]] = []
        for group, _button in self._buttons:
            if group != last_group:
                y += (TOOL_BUTTON_SIZE if col else 0) + gap
                col, last_group = 0, group
            positions.append((TOOL_BOX_MARGIN + col * TOOL_BUTTON_SIZE, y))
            col = (col + 1) % columns
            if col == 0:
                y += TOOL_BUTTON_SIZE
        return positions, y + (TOOL_BUTTON_SIZE if col else 0) + TOOL_BOX_MARGIN

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._relayout()

    def _relayout(self) -> None:
        # The fewest columns that fit; the height is never less than the widest layout needs.
        self.setMinimumHeight(self._positions(MAX_TOOL_COLUMNS)[1])
        columns = next(
            (n for n in range(1, MAX_TOOL_COLUMNS) if self._positions(n)[1] <= self.height()),
            MAX_TOOL_COLUMNS,
        )
        positions, _height = self._positions(columns)
        for (x, y), (_group, button) in zip(positions, self._buttons, strict=True):
            button.move(x, y)
        if columns != self._columns:
            self._columns = columns
            self.setFixedWidth(columns * TOOL_BUTTON_SIZE + 2 * TOOL_BOX_MARGIN + 1)


def _spacer() -> QWidget:
    w = QWidget()
    w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    return w


class ToolControls(QToolBar):
    """Context controls for the active tool, like Inkscape's tool controls bar."""

    def __init__(self, session: Session) -> None:
        super().__init__(tr("Tool controls"))
        self.setObjectName("tool_controls")
        self.setMovable(False)
        self.setIconSize(QSize(CONTROL_ICON_SIZE, CONTROL_ICON_SIZE))
        self.session = session
        self._syncing = False
        self._current = "select"
        self._groups: dict[str, list[QAction]] = {}
        shapes = session.settings.shapes

        # Selector: X / Y / W / H with proportion lock (actions added later).
        self.x_box = self._double(0.0, -1e6, 1e6)
        self.y_box = self._double(0.0, -1e6, 1e6)
        self.w_box = self._double(0.0, 0.0)
        self.h_box = self._double(0.0, 0.0)
        self.lock = QAction(icon("unlock"), tr("Lock proportions"), self)
        self.lock.setCheckable(True)
        self.lock.toggled.connect(lambda on: self.lock.setIcon(icon("lock" if on else "unlock")))
        self._select_fields = [
            self.addWidget(QLabel(tr(" X "))), self.addWidget(self.x_box),
            self.addWidget(QLabel(tr(" Y "))), self.addWidget(self.y_box),
            self.addWidget(QLabel(tr(" W "))), self.addWidget(self.w_box),
        ]  # fmt: skip
        self.addAction(self.lock)
        self._select_fields += [
            self.lock, self.addWidget(QLabel(tr(" H "))), self.addWidget(self.h_box),
        ]  # fmt: skip
        self._groups["select"] = list(self._select_fields)
        for box, field in (
            (self.x_box, "x"),
            (self.y_box, "y"),
            (self.w_box, "w"),
            (self.h_box, "h"),
        ):
            box.valueChanged.connect(lambda v, f=field: self._set_bbox_field(f, v))
            box.editingFinished.connect(self.session.history.end_merge)

        # Rectangle
        self.rx = self._double(shapes.rect_rx)
        self.ry = self._double(shapes.rect_ry)
        self._groups["rect"] = [
            self.addWidget(QLabel(tr(" Rx "))), self.addWidget(self.rx),
            self.addWidget(QLabel(tr(" Ry "))), self.addWidget(self.ry),
        ]  # fmt: skip
        self.rx.valueChanged.connect(lambda v: self._set("rect_rx", v, Rect, "rx"))
        self.ry.valueChanged.connect(lambda v: self._set("rect_ry", v, Rect, "ry"))

        # Star / polygon
        self.is_star = QCheckBox(tr("Star"))
        self.is_star.setChecked(shapes.star_is_star)
        self.corners = QSpinBox()
        self.corners.setRange(3, 1024)
        self.corners.setValue(shapes.star_corners)
        self.ratio = self._double(shapes.star_inner_ratio, 0.01, 1.0)
        self.ratio.setSingleStep(0.05)
        self._groups["polygon"] = [
            self.addWidget(self.is_star),
            self.addWidget(QLabel(tr(" Corners "))), self.addWidget(self.corners),
            self.addWidget(QLabel(tr(" Spoke ratio "))), self.addWidget(self.ratio),
        ]  # fmt: skip
        self.is_star.toggled.connect(lambda v: self._set("star_is_star", v, Star, "is_star"))
        self.corners.valueChanged.connect(lambda v: self._set("star_corners", v, Star, "corners"))
        self.ratio.valueChanged.connect(
            lambda v: self._set("star_inner_ratio", v, Star, "inner_ratio")
        )

        # Pencil
        self.smoothing = self._double(shapes.pencil_smoothing, 0.5, 100.0)
        self.smoothing.setSingleStep(0.5)
        self.smoothing.setToolTip(tr("Maximum deviation from the stroke, in screen pixels"))
        self._groups["pencil"] = [
            self.addWidget(QLabel(tr(" Smoothing "))), self.addWidget(self.smoothing),
        ]  # fmt: skip
        self.smoothing.valueChanged.connect(
            lambda v: setattr(self.session.settings.shapes, "pencil_smoothing", v)
        )

        # Spiral
        self.turns = self._double(shapes.spiral_revolutions, 0.05, 1024.0)
        self.turns.setToolTip(tr("Number of revolutions"))
        self.expansion = self._double(shapes.spiral_expansion, 0.0, 1000.0)
        self.expansion.setToolTip(tr("How much denser/sparser are outer revolutions; 1 = uniform"))
        self.inner = self._double(shapes.spiral_t0, 0.0, 0.999)
        self.inner.setSingleStep(0.05)
        self.inner.setToolTip(
            tr("Radius of the innermost revolution (relative to the spiral size)")
        )
        self._groups["spiral"] = [
            self.addWidget(QLabel(tr(" Turns "))), self.addWidget(self.turns),
            self.addWidget(QLabel(tr(" Divergence "))), self.addWidget(self.expansion),
            self.addWidget(QLabel(tr(" Inner radius "))), self.addWidget(self.inner),
        ]  # fmt: skip
        self.turns.valueChanged.connect(
            lambda v: self._set("spiral_revolutions", v, Spiral, "revolutions")
        )
        self.expansion.valueChanged.connect(
            lambda v: self._set("spiral_expansion", v, Spiral, "expansion")
        )
        self.inner.valueChanged.connect(lambda v: self._set("spiral_t0", v, Spiral, "t0"))

        # Paint bucket
        self.grow = self._double(shapes.bucket_grow, -1000.0, 1000.0)
        self.grow.setToolTip(tr("Grow (positive) or shrink (negative) the filled area"))
        self._groups["paintbucket"] = [
            self.addWidget(QLabel(tr(" Grow/shrink by "))), self.addWidget(self.grow),
        ]  # fmt: skip
        self.grow.valueChanged.connect(
            lambda v: setattr(self.session.settings.shapes, "bucket_grow", v)
        )

        # Eraser
        self.eraser_mode = QComboBox()
        self.eraser_mode.addItems([tr("Cut"), tr("Delete")])
        self.eraser_mode.setCurrentIndex(0 if shapes.eraser_cut else 1)
        self.eraser_mode.setToolTip(
            tr("Cut: remove the brushed area from objects; Delete: delete touched objects")
        )
        self.eraser_width = self._double(shapes.eraser_width, 1.0, 500.0)
        self.eraser_width.setToolTip(tr("Eraser width in screen pixels"))
        self._groups["eraser"] = [
            self.addWidget(QLabel(tr(" Mode "))), self.addWidget(self.eraser_mode),
            self.addWidget(QLabel(tr(" Width "))), self.addWidget(self.eraser_width),
        ]  # fmt: skip
        self.eraser_mode.currentIndexChanged.connect(
            lambda i: setattr(self.session.settings.shapes, "eraser_cut", i == 0)
        )
        self.eraser_width.valueChanged.connect(
            lambda v: setattr(self.session.settings.shapes, "eraser_width", v)
        )

        # Text
        self.font_family = QFontComboBox()
        self.font_family.setCurrentFont(family_font(shapes.text_font_family))
        self.font_family.setMaximumWidth(200)
        self.font_size = self._double(shapes.text_font_size, 0.5, 10_000.0)
        self.font_size.setDecimals(1)
        self.bold = QAction(tr("B"), self)
        self.bold.setCheckable(True)
        self.bold.setChecked(shapes.text_bold)
        self.bold.setToolTip(tr("Bold"))
        self.italic = QAction(tr("I"), self)
        self.italic.setCheckable(True)
        self.italic.setChecked(shapes.text_italic)
        self.italic.setToolTip(tr("Italic"))
        self.anchor = QComboBox()
        self.anchor.addItems([tr("Left"), tr("Center"), tr("Right")])
        self.anchor.setCurrentIndex(list(TextAnchor).index(shapes.text_anchor))
        self.anchor.setToolTip(tr("Alignment (text anchor)"))
        self.line_height = self._double(shapes.text_line_height, 0.0, 100.0)
        self.line_height.setSingleStep(0.05)
        self.line_height.setToolTip(tr("Spacing between baselines (times the font size)"))
        self.letter_spacing = self._double(shapes.text_letter_spacing, -1000.0, 1000.0)
        self.letter_spacing.setToolTip(tr("Spacing between letters"))
        self._groups["text"] = [
            self.addWidget(QLabel(tr(" Font "))), self.addWidget(self.font_family),
            self.addWidget(QLabel(tr(" Size "))), self.addWidget(self.font_size),
        ]  # fmt: skip
        for action in (self.bold, self.italic):
            self.addAction(action)
            self._groups["text"].append(action)
        self._groups["text"] += [
            self.addWidget(self.anchor),
            self.addWidget(QLabel(tr(" Line spacing "))), self.addWidget(self.line_height),
            self.addWidget(QLabel(tr(" Letter spacing "))), self.addWidget(self.letter_spacing),
        ]  # fmt: skip
        self.font_family.currentFontChanged.connect(
            lambda f: self._set_text("text_font_family", f.family(), "font_family")
        )
        self.font_size.valueChanged.connect(
            lambda v: self._set_text("text_font_size", v, "font_size")
        )
        self.bold.toggled.connect(
            lambda on: self._set_text(
                "text_bold", on, "font_weight", BOLD_WEIGHT if on else NORMAL_WEIGHT
            )
        )
        self.italic.toggled.connect(lambda on: self._set_text("text_italic", on, "italic"))
        self.anchor.currentIndexChanged.connect(
            lambda i: self._set_text("text_anchor", list(TextAnchor)[i], "anchor")
        )
        self.line_height.valueChanged.connect(
            lambda v: self._set_text("text_line_height", v, "line_height")
        )
        self.letter_spacing.valueChanged.connect(
            lambda v: self._set_text("text_letter_spacing", v, "letter_spacing")
        )

        self._groups["node"] = []
        self._groups["booleans"] = []
        self._end = self.addWidget(_spacer())
        self.show_for("select")
        session.document.changed.connect(lambda _c: self.sync_from_selection())
        session.document_replaced.connect(self._on_document_replaced)

    # --- building --------------------------------------------------------

    def add_select_actions(self, actions: Sequence[QAction | None]) -> None:
        """Window actions shown before X/Y/W/H for the selector (``None`` = separator)."""
        first = self._select_fields[0]
        group = self._groups["select"]
        for action in actions:
            group.append(self.insertSeparator(first) if action is None else action)
            if action is not None:
                self.insertAction(first, action)
        group.append(self.insertSeparator(first))
        self.show_for(self._current)

    def add_node_controls(self, tool: NodeTool) -> None:
        """Buttons for the node tool operations (the tool also has key shortcuts)."""
        buttons: list[tuple[str, str, str, Callable[[], object]] | None] = [
            ("node-insert", tr("Insert"), tr("Insert new nodes into selected segments (Insert)"),
             tool.insert_midpoints),
            ("node-delete", tr("Delete"), tr("Delete selected nodes (Delete)"),
             tool.delete_selected),
            None,
            ("node-join", tr("Join"), tr("Join selected end nodes (Shift+J)"), tool.join_selected),
            ("node-break", tr("Break"), tr("Break path at selected nodes (Shift+B)"),
             tool.break_selected),
            None,
            ("node-join-segment", tr("Join segment"),
             tr("Join end nodes with a new segment (Alt+J)"),
             lambda: tool.join_selected(with_segment=True)),
            None,
            ("node-corner", tr("Corner"), tr("Make selected nodes corner (Shift+C)"),
             lambda: tool.set_type(NodeType.CORNER)),
            ("node-smooth", tr("Smooth"), tr("Make selected nodes smooth (Shift+S)"),
             lambda: tool.set_type(NodeType.SMOOTH)),
            ("node-symmetric", tr("Symmetric"), tr("Make selected nodes symmetric (Shift+Y)"),
             lambda: tool.set_type(NodeType.SYMMETRIC)),
            ("node-auto", tr("Auto"), tr("Make selected nodes auto-smooth (Shift+A)"),
             lambda: tool.set_type(NodeType.AUTO)),
            None,
            ("segment-line", tr("Line"), tr("Make selected segments lines (Shift+L)"),
             lambda: tool.set_segments(False)),
            ("segment-curve", tr("Curve"), tr("Make selected segments curves (Shift+U)"),
             lambda: tool.set_segments(True)),
        ]  # fmt: skip
        group = self._groups["node"]
        for entry in buttons:
            if entry is None:
                group.append(self.insertSeparator(self._end))
                continue
            icon_name, text, tip, slot = entry
            action = QAction(icon(icon_name), text, self)
            action.setToolTip(tip)
            action.triggered.connect(lambda _=False, f=slot: (f(), tool.ctx.request_redraw()))
            self.insertAction(self._end, action)
            group.append(action)
        self.show_for(self._current)

    def add_shape_builder_controls(self, tool: ShapeBuilderTool) -> None:
        """Apply / Reset buttons (Enter / Esc) for the Shape Builder."""
        group = self._groups["booleans"]
        for text, tip, slot in (
            (tr("Apply"), tr("Replace the selection with the built shapes (Enter)"), tool.apply),
            (tr("Reset"), tr("Discard the pending steps (Esc)"), tool.reset),
        ):
            action = QAction(text, self)
            action.setToolTip(tip)
            action.triggered.connect(lambda _=False, f=slot: f())
            self.insertAction(self._end, action)
            group.append(action)
        self.show_for(self._current)

    def add_mesh_controls(self, tool: MeshTool) -> None:
        """Grid size, and the commands of the Mesh tool."""
        shapes = self.session.settings.shapes
        rows, cols = QSpinBox(), QSpinBox()
        for box, value in ((rows, shapes.mesh_rows), (cols, shapes.mesh_cols)):
            box.setRange(1, MAX_CELLS)
            box.setValue(value)
            box.setKeyboardTracking(False)
            box.valueChanged.connect(lambda _v: tool.set_grid(rows.value(), cols.value()))
        group = self._groups["mesh"] = [
            self.insertWidget(self._end, QLabel(tr(" Rows "))),
            self.insertWidget(self._end, rows),
            self.insertWidget(self._end, QLabel(tr(" Columns "))),
            self.insertWidget(self._end, cols),
        ]
        for text, tip, slot in (
            (tr("Reset"), tr("Put every point back at rest"), tool.reset),
            (tr("Apply"), tr("Fold the deformation into the art: shapes become paths"), tool.apply),
            (
                tr("Remove"),
                tr("Take the mesh off; the art goes back to how it was drawn"),
                tool.remove,
            ),
        ):
            action = QAction(text, self)
            action.setToolTip(tip)
            action.triggered.connect(lambda _=False, f=slot: f())
            self.insertAction(self._end, action)
            group.append(action)
        self.show_for(self._current)

    def add_contour_controls(self, tool: ContourMeshTool) -> None:
        """How many points Auto places, and the commands of the Contour Mesh tool."""
        count = QSpinBox()
        count.setRange(1, MAX_POINTS)
        count.setValue(self.session.settings.shapes.contour_points)
        count.setKeyboardTracking(False)
        group = self._groups["contour"] = [
            self.insertWidget(self._end, QLabel(tr(" Points "))),
            self.insertWidget(self._end, count),
        ]
        for text, tip, slot in (
            (
                tr("Auto"),
                tr("Distribute this many points along the contour, corners first"),
                lambda: tool.auto(count.value()),
            ),
            (tr("Reset"), tr("Put every point back at rest"), tool.reset),
            (tr("Apply"), tr("Fold the deformation into the art: shapes become paths"), tool.apply),
            (
                tr("Remove"),
                tr("Take the mesh off; the art goes back to how it was drawn"),
                tool.remove,
            ),
        ):
            action = QAction(text, self)
            action.setToolTip(tip)
            action.triggered.connect(lambda _=False, f=slot: f())
            self.insertAction(self._end, action)
            group.append(action)
        self.show_for(self._current)

    def add_snap_button(self, enable: QAction, options: Sequence[QAction | None]) -> QToolButton:
        """Inkscape-like snap toggle at the right end, with a menu of snap targets."""
        menu = QMenu(self)
        for action in options:
            menu.addAction(action) if action is not None else menu.addSeparator()
        button = QToolButton(self)
        button.setDefaultAction(enable)
        enable.setIcon(icon("snap"))
        button.setMenu(menu)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        button.setIconSize(QSize(CONTROL_ICON_SIZE, CONTROL_ICON_SIZE))
        self.addWidget(button)
        return button

    @staticmethod
    def _double(value: float, minimum: float = 0.0, maximum: float = 10_000.0) -> QDoubleSpinBox:
        box = QDoubleSpinBox()
        box.setRange(minimum, maximum)
        box.setDecimals(3)
        box.setValue(value)
        box.setKeyboardTracking(False)
        box.setFixedWidth(84)
        return box

    # --- state -----------------------------------------------------------

    def show_for(self, tool_name: str) -> None:
        self._current = tool_name
        for name, actions in self._groups.items():
            for action in actions:
                action.setVisible(name == tool_name)
        self.sync_from_selection()

    def _on_document_replaced(self, _doc: object) -> None:
        self.session.document.changed.connect(lambda _c: self.sync_from_selection())
        self.sync_from_selection()

    def _set(self, setting: str, value: object, cls: type[Element], prop: str) -> None:
        """Update the tool setting and apply it to selected shapes of that type."""
        if self._syncing:
            return
        setattr(self.session.settings.shapes, setting, value)
        targets = [n for n in self.session.selection.nodes() if isinstance(n, cls)]
        cmds: list[Command] = [
            SetProperties(n.id, {prop: value}, "Change shape", f"toolctl-{prop}") for n in targets
        ]
        if cmds:
            self.session.execute(CompoundCommand(cmds, "Change shape", f"toolctl-{prop}"))

    def _set_text(self, setting: str, value: object, prop: str, prop_value: object = None) -> None:
        """Like ``_set`` for texts; ``prop_value`` when the property differs from
        the setting (bold → font weight)."""
        if self._syncing:
            return
        setattr(self.session.settings.shapes, setting, value)
        new = value if prop_value is None else prop_value
        targets = [n for n in self.session.selection.nodes() if isinstance(n, Text)]
        cmds: list[Command] = [
            SetProperties(n.id, {prop: new}, "Change text", f"toolctl-{prop}") for n in targets
        ]
        if cmds:
            self.session.execute(CompoundCommand(cmds, "Change text", f"toolctl-{prop}"))

    def _set_bbox_field(self, field: str, value: float) -> None:
        if self._syncing:
            return
        values = {field: value}
        box = selection_bbox(self.session)
        if self.lock.isChecked() and box is not None and field in ("w", "h"):
            ratio = box.height / box.width if box.width > 1e-9 else 1.0
            if field == "w":
                values["h"] = value * ratio
            elif ratio > 1e-9:
                values["w"] = value / ratio
        set_selection_bbox(self.session, merge_key=f"toolctl-{field}", **values)

    def sync_settings(self) -> None:
        """Show tool settings changed elsewhere (Preferences)."""
        shapes = self.session.settings.shapes
        self.smoothing.setValue(shapes.pencil_smoothing)
        self.eraser_width.setValue(shapes.eraser_width)
        self.eraser_mode.setCurrentIndex(0 if shapes.eraser_cut else 1)
        self.grow.setValue(shapes.bucket_grow)
        self._syncing = True  # show the defaults without applying them to the selection
        try:
            self.font_family.setCurrentFont(family_font(shapes.text_font_family))
            self.font_size.setValue(shapes.text_font_size)
            self.bold.setChecked(shapes.text_bold)
            self.italic.setChecked(shapes.text_italic)
            self.anchor.setCurrentIndex(list(TextAnchor).index(shapes.text_anchor))
            self.line_height.setValue(shapes.text_line_height)
            self.letter_spacing.setValue(shapes.text_letter_spacing)
        finally:
            self._syncing = False

    def sync_from_selection(self) -> None:
        self._syncing = True
        try:
            box = selection_bbox(self.session)
            for w in (self.x_box, self.y_box, self.w_box, self.h_box):
                w.setEnabled(box is not None)
            if box is not None:
                values = ((self.x_box, box.x), (self.y_box, box.y),
                          (self.w_box, box.width), (self.h_box, box.height))  # fmt: skip
                for spin, value in values:
                    if not spin.hasFocus():
                        spin.setValue(value)
            for node in self.session.selection.nodes():
                if isinstance(node, Rect):
                    self.rx.setValue(node.rx)
                    self.ry.setValue(node.ry)
                elif isinstance(node, Star):
                    self.is_star.setChecked(node.is_star)
                    self.corners.setValue(node.corners)
                    self.ratio.setValue(node.inner_ratio)
                elif isinstance(node, Text):
                    self.font_family.setCurrentFont(family_font(node.font_family))
                    self.font_size.setValue(node.font_size)
                    self.bold.setChecked(node.font_weight >= BOLD_WEIGHT)
                    self.italic.setChecked(node.italic)
                    self.anchor.setCurrentIndex(list(TextAnchor).index(node.anchor))
                    self.line_height.setValue(node.line_height)
                    self.letter_spacing.setValue(node.letter_spacing)
                elif isinstance(node, Spiral):
                    self.turns.setValue(node.revolutions)
                    self.expansion.setValue(node.expansion)
                    self.inner.setValue(node.t0)
        finally:
            self._syncing = False
