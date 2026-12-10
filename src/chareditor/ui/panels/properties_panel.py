"""Properties of the selection (or of the document when nothing is selected).

Every edit becomes a command; consecutive edits of the same field merge into
one undo step until the field loses focus.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from dataclasses import replace
from enum import Enum

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import SetProperties, transform_nodes
from chareditor.core.document import DocumentChange
from chareditor.core.elements import Element, Rect
from chareditor.core.geometry.transform import Transform
from chareditor.core.i18n import N_, tr
from chareditor.core.selection_style import (
    selected_elements,
    set_selection_style,
    shown_style,
)
from chareditor.core.session import Session
from chareditor.core.style import (
    Color,
    FillRule,
    GradientStop,
    LinearGradient,
    LineCap,
    LineJoin,
    Paint,
    RadialGradient,
    Spread,
    Style,
    default_gradient,
    paint_color,
)
from chareditor.render import geometry
from chareditor.render.qt_path import from_qcolor, to_qcolor
from chareditor.ui.selection_ops import set_selection_bbox

LARGE = 1_000_000.0


def _spin(minimum: float = -LARGE, maximum: float = LARGE, decimals: int = 2) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(minimum, maximum)
    box.setDecimals(decimals)
    box.setKeyboardTracking(False)
    box.setAccelerated(True)
    return box


class ColorButton(QPushButton):
    """Swatch button that opens a color dialog with alpha."""

    color_changed = Signal(object)  # Color

    def __init__(self) -> None:
        super().__init__()
        self._color = Color(0, 0, 0)
        self.setFixedWidth(64)
        self.clicked.connect(self._pick)
        self._refresh()

    @property
    def color(self) -> Color:
        return self._color

    def set_color(self, color: Color) -> None:
        self._color = color
        self._refresh()

    def _refresh(self) -> None:
        pixmap = QPixmap(40, 14)
        pixmap.fill(to_qcolor(self._color))
        self.setIcon(QIcon(pixmap))
        self.setIconSize(pixmap.size())
        self.setToolTip(self._color.to_hex(True))

    def _pick(self) -> None:
        q = QColorDialog.getColor(
            to_qcolor(self._color),
            self,
            tr("Choose color"),
            QColorDialog.ColorDialogOption.ShowAlphaChannel,
        )
        if q.isValid():
            self.set_color(from_qcolor(QColor(q)))
            self.color_changed.emit(self._color)


class StopsEditor(QWidget):
    """Rows of (color, offset %, remove) for the stops of a gradient."""

    stops_changed = Signal(object)  # tuple[GradientStop, ...]
    editing_finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._stops: tuple[GradientStop, ...] = ()
        self._offset_fields: list[QWidget] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._rows = QWidget()
        self._rows_layout = QVBoxLayout(self._rows)
        self._rows_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._rows)
        add = QPushButton(tr("Add stop"))
        add.clicked.connect(self._add)
        layout.addWidget(add)

    @property
    def stops(self) -> tuple[GradientStop, ...]:
        return self._stops

    def set_selected(self, stop: GradientStop | None) -> None:
        """Mark the row of ``stop``, the one selected on the canvas."""
        for row_stop, field in zip(self._stops, self._offset_fields, strict=True):
            field.setStyleSheet(SELECTED_STOP_STYLE if row_stop == stop else "")

    def set_stops(self, stops: tuple[GradientStop, ...]) -> None:
        self._stops = tuple(sorted(stops, key=lambda st: st.offset))
        self._offset_fields = []
        while self._rows_layout.count():
            item = self._rows_layout.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()
        for index, stop in enumerate(self._stops):
            self._rows_layout.addWidget(self._row(index, stop))

    def _row(self, index: int, stop: GradientStop) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        color = ColorButton()
        color.set_color(stop.color)
        color.color_changed.connect(lambda c, i=index: self._edit(i, color=c))
        offset = _spin(0, 100, 1)
        offset.setSuffix(" %")
        offset.setValue(stop.offset * 100)
        self._offset_fields.append(offset)
        offset.valueChanged.connect(lambda v, i=index: self._edit(i, offset=v / 100))
        offset.editingFinished.connect(self.editing_finished.emit)
        remove = QToolButton()
        remove.setText("\u2212")
        remove.setToolTip(tr("Remove stop"))
        remove.setEnabled(len(self._stops) > 2)
        remove.clicked.connect(lambda _=False, i=index: self._remove(i))
        for w in (color, offset, remove):
            layout.addWidget(w)
        layout.addStretch()
        return row

    def _edit(self, index: int, **changes: object) -> None:
        stops = list(self._stops)
        stops[index] = replace(stops[index], **changes)  # type: ignore[arg-type]
        self._stops = tuple(stops)  # keep the row order while editing
        self.stops_changed.emit(self._stops)

    def _remove(self, index: int) -> None:
        if len(self._stops) > 2:
            self.stops_changed.emit(self._stops[:index] + self._stops[index + 1 :])
            self.editing_finished.emit()

    def _add(self) -> None:
        """Insert a stop in the middle of the widest gap, with the interpolated color."""
        stops = sorted(self._stops, key=lambda st: st.offset)
        if len(stops) < 2:
            return
        _gap, a, b = max(
            ((b.offset - a.offset, a, b) for a, b in itertools.pairwise(stops)),
            key=lambda g: g[0],
        )
        new = GradientStop((a.offset + b.offset) / 2, a.color.mix(b.color, 0.5))
        self.stops_changed.emit((*stops, new))
        self.editing_finished.emit()


FILL_KINDS = [N_("None"), N_("Flat"), N_("Linear"), N_("Radial")]
SELECTED_STOP_STYLE = "border: 1px solid #0a84ff;"


# The values of the style's enums, as the combo boxes show them.
ENUM_LABELS = (
    N_("nonzero"), N_("evenodd"), N_("pad"), N_("reflect"), N_("repeat"), N_("butt"),
    N_("round"), N_("square"), N_("miter"), N_("bevel"),
)  # fmt: skip


def _fill_enum(combo: QComboBox, enum: type[Enum]) -> None:
    for member in enum:
        combo.addItem(tr(member.value), member.value)


def _fill_kind(style: Style) -> str:
    if style.fill is None:
        return "None"
    if isinstance(style.fill, LinearGradient):
        return "Linear"
    if isinstance(style.fill, RadialGradient):
        return "Radial"
    return "Flat"


class PropertiesPanel(QWidget):
    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self._updating = False
        # The window shows the gradient's line on the canvas, and messages.
        self.gradient_chosen: Callable[[], None] = lambda: None
        self.show_message: Callable[[str], None] = lambda _text: None
        session.selected_stop_changed.connect(lambda _: self._show_selected_stop())

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Geometry ---------------------------------------------------------
        self.geometry_box = QGroupBox(tr("Transform"))
        form = QFormLayout(self.geometry_box)
        self.x_box = _spin()
        self.y_box = _spin()
        self.w_box = _spin(0.01)
        self.h_box = _spin(0.01)
        self.rotation = _spin(-360, 360)
        self.rotation.setWrapping(True)
        self.rotation.setSuffix("°")
        for label, box in (
            (tr("X"), self.x_box),
            (tr("Y"), self.y_box),
            (tr("W"), self.w_box),
            (tr("H"), self.h_box),
        ):
            form.addRow(label, box)
        form.addRow(tr("Rotation"), self.rotation)
        layout.addWidget(self.geometry_box)

        # Shape-specific ---------------------------------------------------
        self.rect_box = QGroupBox(tr("Rectangle"))
        rect_form = QFormLayout(self.rect_box)
        self.rx = _spin(0)
        self.ry = _spin(0)
        rect_form.addRow(tr("Corner rx"), self.rx)
        rect_form.addRow(tr("Corner ry"), self.ry)
        layout.addWidget(self.rect_box)

        # Style ------------------------------------------------------------
        self.style_box = QGroupBox(tr("Fill and stroke"))
        style_form = QFormLayout(self.style_box)
        self.fill_kind = QComboBox()
        for kind in FILL_KINDS:
            self.fill_kind.addItem(tr(kind), kind)
        self.fill_color = ColorButton()
        self.stroke_color = ColorButton()
        self.stroke_none = QCheckBox(tr("None"))
        self.stroke_width = _spin(0, 1000)
        self.opacity = _spin(0, 100, 0)
        self.opacity.setSuffix(" %")
        self.fill_rule = QComboBox()
        _fill_enum(self.fill_rule, FillRule)
        style_form.addRow(tr("Fill"), self._row(self.fill_kind, self.fill_color))
        style_form.addRow(tr("Fill rule"), self.fill_rule)
        style_form.addRow(tr("Stroke"), self._row(self.stroke_color, self.stroke_none))
        style_form.addRow(tr("Stroke width"), self.stroke_width)
        style_form.addRow(tr("Opacity"), self.opacity)
        layout.addWidget(self.style_box)

        # Gradient -----------------------------------------------------------
        self.gradient_box = QGroupBox(tr("Gradient"))
        gradient_form = QFormLayout(self.gradient_box)
        self.spread = QComboBox()
        _fill_enum(self.spread, Spread)
        self.stops = StopsEditor()
        gradient_form.addRow(tr("Spread"), self.spread)
        gradient_form.addRow(QLabel(tr("Stops")))
        gradient_form.addRow(self.stops)
        hint = QLabel(
            tr(
                "On the canvas, with the Gradient tool (G): drag the ends of the line, "
                "double-click it to add a stop, click a stop and then the palette to colour it, "
                "double-click a "
                "stop to choose its colour, Delete removes it."
            )
        )
        hint.setWordWrap(True)
        gradient_form.addRow(hint)
        layout.addWidget(self.gradient_box)

        # Stroke details -----------------------------------------------------
        self.stroke_box = QGroupBox(tr("Stroke style"))
        stroke_form = QFormLayout(self.stroke_box)
        self.linecap = QComboBox()
        _fill_enum(self.linecap, LineCap)
        self.linejoin = QComboBox()
        _fill_enum(self.linejoin, LineJoin)
        self.miterlimit = _spin(1, 100)
        stroke_form.addRow(tr("Cap"), self.linecap)
        stroke_form.addRow(tr("Join"), self.linejoin)
        stroke_form.addRow(tr("Miter limit"), self.miterlimit)
        layout.addWidget(self.stroke_box)

        # Document ---------------------------------------------------------
        self.document_box = QGroupBox(tr("Document"))
        doc_form = QFormLayout(self.document_box)
        self.doc_width = _spin(1)
        self.doc_height = _spin(1)
        self.grid_spacing = _spin(0.5, 10_000)
        doc_form.addRow(tr("Width"), self.doc_width)
        doc_form.addRow(tr("Height"), self.doc_height)
        doc_form.addRow(tr("Grid spacing"), self.grid_spacing)
        layout.addWidget(self.document_box)

        self._connect()
        session.selection.changed.connect(lambda _ids: self.refresh())
        # Animated opacity and colours change with the frame and pose mode.
        session.rig.changed.connect(lambda _: None if self._updating else self.refresh())
        session.document_replaced.connect(self._on_document_replaced)
        session.document.changed.connect(self._on_document_changed)
        self.refresh()

    @staticmethod
    def _row(*widgets: QWidget) -> QWidget:
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 0, 0, 0)
        for widget in widgets:
            row.addWidget(widget)
        row.addStretch()
        return w

    # --- wiring ----------------------------------------------------------

    def _connect(self) -> None:
        def bind(box: QDoubleSpinBox, handler: Callable[[float], None]) -> None:
            box.valueChanged.connect(lambda v: None if self._updating else handler(v))
            box.editingFinished.connect(self.session.history.end_merge)

        bind(self.x_box, lambda v: self._set_bbox(x=v))
        bind(self.y_box, lambda v: self._set_bbox(y=v))
        bind(self.w_box, lambda v: self._set_bbox(w=v))
        bind(self.h_box, lambda v: self._set_bbox(h=v))
        bind(self.rotation, self._set_rotation)
        bind(self.rx, lambda v: self._set_shape_prop("rx", v))
        bind(self.ry, lambda v: self._set_shape_prop("ry", v))
        bind(self.stroke_width, lambda v: self._set_style(stroke_width=v))
        bind(self.opacity, lambda v: self._set_style(opacity=v / 100))
        bind(self.doc_width, lambda v: self._set_document(width=v))
        bind(self.doc_height, lambda v: self._set_document(height=v))
        bind(self.grid_spacing, lambda v: self._set_document(grid_spacing=v))
        bind(self.miterlimit, lambda v: self._set_style(stroke_miterlimit=v))
        self.fill_color.color_changed.connect(lambda c: self._set_style(fill=c))
        self.stroke_color.color_changed.connect(lambda c: self._set_style(stroke=c))

        def bind_combo(combo: QComboBox, handler: Callable[[str], None]) -> None:
            combo.currentIndexChanged.connect(
                lambda _i: None if self._updating else handler(str(combo.currentData()))
            )

        self.fill_kind.currentIndexChanged.connect(
            lambda _i: (
                None if self._updating else self._set_fill_kind(str(self.fill_kind.currentData()))
            )
        )
        bind_combo(self.fill_rule, lambda v: self._set_style(fill_rule=FillRule(v)))
        bind_combo(self.linecap, lambda v: self._set_style(stroke_linecap=LineCap(v)))
        bind_combo(self.linejoin, lambda v: self._set_style(stroke_linejoin=LineJoin(v)))
        bind_combo(self.spread, lambda v: self._set_gradient(spread=Spread(v)))
        self.stops.stops_changed.connect(
            lambda stops: None if self._updating else self._set_gradient(stops=stops)
        )
        self.stops.editing_finished.connect(self.session.history.end_merge)
        self.stroke_none.toggled.connect(
            lambda on: (
                None
                if self._updating
                else self._set_style(stroke=None if on else self.stroke_color.color)
            )
        )

    def _on_document_replaced(self, doc: object) -> None:
        self.session.document.changed.connect(self._on_document_changed)
        self.refresh()

    def _on_document_changed(self, change: DocumentChange) -> None:
        if not self._updating:
            self.refresh()

    # --- refresh ---------------------------------------------------------

    def _elements(self) -> list[Element]:
        return selected_elements(self.session)

    def refresh(self) -> None:
        self._updating = True
        try:
            nodes = self.session.selection.nodes()
            has_selection = bool(nodes)
            self.geometry_box.setVisible(has_selection)
            self.document_box.setVisible(not has_selection)
            rects = [e for e in self._elements() if isinstance(e, Rect)]
            self.rect_box.setVisible(bool(rects))

            if has_selection:
                box = geometry.nodes_bbox(nodes)
                if box is not None:
                    self.x_box.setValue(box.x)
                    self.y_box.setValue(box.y)
                    self.w_box.setValue(box.width)
                    self.h_box.setValue(box.height)
                self.rotation.setValue(nodes[0].world_transform().decompose().rotation)
            if rects:
                self.rx.setValue(rects[0].rx)
                self.ry.setValue(rects[0].ry)

            self._show_style(shown_style(self.session))

            doc = self.session.document
            self.doc_width.setValue(doc.width)
            self.doc_height.setValue(doc.height)
            self.grid_spacing.setValue(doc.grid_spacing)
        finally:
            self._updating = False

    def _show_style(self, style: Style) -> None:
        kind = _fill_kind(style)
        self.fill_kind.setCurrentIndex(self.fill_kind.findData(kind))
        self.fill_color.setVisible(kind == "Flat")
        flat = paint_color(style.fill)
        if flat is not None:
            self.fill_color.set_color(flat)
        gradient = style.fill if isinstance(style.fill, LinearGradient | RadialGradient) else None
        self.gradient_box.setVisible(gradient is not None)
        if gradient is not None:
            self.spread.setCurrentIndex(self.spread.findData(gradient.spread.value))
            if tuple(sorted(gradient.stops, key=lambda st: st.offset)) != self.stops.stops:
                self.stops.set_stops(gradient.stops)
            self._show_selected_stop()
        self.fill_rule.setCurrentIndex(self.fill_rule.findData(style.fill_rule.value))
        self.stroke_none.setChecked(style.stroke is None)
        stroke = paint_color(style.stroke)
        if stroke is not None:
            self.stroke_color.set_color(stroke)
        self.linecap.setCurrentIndex(self.linecap.findData(style.stroke_linecap.value))
        self.linejoin.setCurrentIndex(self.linejoin.findData(style.stroke_linejoin.value))
        self.miterlimit.setValue(style.stroke_miterlimit)
        self.stroke_width.setValue(style.stroke_width)
        self.opacity.setValue(style.opacity * 100)

    # --- edits -----------------------------------------------------------

    def _execute(self, cmd: Command) -> None:
        self._updating = True
        try:
            self.session.execute(cmd)
        finally:
            self._updating = False
        self.refresh()

    def _set_bbox(self, **values: float) -> None:
        self._updating = True
        try:
            set_selection_bbox(self.session, merge_key=f"panel-{next(iter(values))}", **values)
        finally:
            self._updating = False
        self.refresh()

    def _set_rotation(self, value: float) -> None:
        nodes = self.session.selection.nodes()
        box = geometry.nodes_bbox(nodes)
        if box is None:
            return
        current = nodes[0].world_transform().decompose().rotation
        c = box.center
        self._execute(
            transform_nodes(
                self.session.document,
                self.session.selection.ids,
                Transform.rotate(value - current, c.x, c.y),
                "Rotate",
                merge_key="panel-rotation",
            )
        )

    def _set_shape_prop(self, name: str, value: float) -> None:
        cmds: list[Command] = [
            SetProperties(e.id, {name: value}, "Change shape", f"panel-{name}")
            for e in self._elements()
            if isinstance(e, Rect)
        ]
        if cmds:
            self._execute(CompoundCommand(cmds, "Change shape", f"panel-{name}"))

    def _set_style(self, **changes: object) -> None:
        self._updating = True
        try:
            key = "panel-style-" + "-".join(sorted(changes))
            set_selection_style(self.session, merge_key=key, **changes)
        finally:
            self._updating = False
        self.refresh()

    def _set_fill_kind(self, kind: str) -> None:
        """Switch the fill between none, a flat color and a default gradient."""
        settings = self.session.settings
        if kind in ("None", "Flat"):
            fill_default = None if kind == "None" else self.fill_color.color
            settings.default_style = replace(settings.default_style, fill=fill_default)
        cmds: list[Command] = []
        for e in self._elements():
            color = paint_color(e.style.fill) or self.fill_color.color
            fill: Paint | None
            if kind == "None":
                fill = None
            elif kind == "Flat":
                fill = color
            else:
                box = e.outline().bbox()
                if box is None:
                    continue
                fill = default_gradient(kind.lower(), box, color)
                old = e.style.fill
                if isinstance(old, LinearGradient | RadialGradient):
                    fill = replace(fill, stops=old.stops, spread=old.spread)  # keep the user's
            style = replace(e.style, fill=fill)
            cmds.append(SetProperties(e.id, {"style": style}, "Change fill"))
        if cmds:
            self._execute(CompoundCommand(cmds, "Change fill"))
            if kind in ("Linear", "Radial"):
                self.gradient_chosen()
        else:
            if kind in ("Linear", "Radial"):
                self.show_message(tr("Select an object first to give it a gradient"))
            self.refresh()

    def _show_selected_stop(self) -> None:
        stop = None
        selected = self.session.selected_stop
        node = self.session.document.find(selected[0]) if selected is not None else None
        fill = node.style.fill if isinstance(node, Element) else None
        if selected is not None and isinstance(fill, LinearGradient | RadialGradient):
            stop = fill.stops[selected[1]] if selected[1] < len(fill.stops) else None
        self.stops.set_selected(stop)

    def _set_gradient(self, **changes: object) -> None:
        """Apply stops/spread to every selected element filled with a gradient."""
        cmds: list[Command] = []
        for e in self._elements():
            fill = e.style.fill
            if isinstance(fill, LinearGradient | RadialGradient):
                style = replace(e.style, fill=replace(fill, **changes))  # type: ignore[arg-type]
                cmds.append(
                    SetProperties(e.id, {"style": style}, "Change gradient", "panel-gradient")
                )
        if cmds:
            self._execute(CompoundCommand(cmds, "Change gradient", "panel-gradient"))

    def _set_document(self, **changes: float) -> None:
        doc = self.session.document
        self._execute(SetProperties(doc.id, dict(changes), "Document properties", "panel-document"))
