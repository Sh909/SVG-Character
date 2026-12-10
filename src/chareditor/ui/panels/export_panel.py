"""Export panel, in the style of Inkscape's Export dialog.

Image tab: one image of the page, the drawing, the selection or a custom area, with "only
selected objects" (Inkscape's "hide all except selected"). Animation tab: the same areas, one
or several animations, a frame range, how many images to take from it, and the formats for
sharing (GIF, APNG, WebP), for pipelines (PNG or SVG frames) and for game engines (sprite
sheets). Everything exports what the document shows: the pose, the animation frame, meshes.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.animation import Animation
from chareditor.core.geometry.transform import BBox
from chareditor.core.i18n import N_, tr
from chareditor.core.session import Session
from chareditor.core.style import Color
from chareditor.export.sprites import (
    ExportError,
    ExportOptions,
    export_animations,
    export_image,
    frames_of,
    played_at,
    visible_area,
)
from chareditor.render.offscreen import ImageTooBigError

AREAS = (
    ("page", N_("Page")),
    ("drawing", N_("Drawing")),
    ("selection", N_("Selection")),
    ("custom", N_("Custom")),
)
AREA_TIPS = {
    "page": N_("Export the page"),
    "drawing": N_("Export all that shows"),
    "selection": N_("Export the selected objects"),
    "custom": N_("Export the area of these numbers"),
}
IMAGE_FORMATS = (("png", N_("PNG")), ("webp", N_("WebP (lossless)")), ("svg", N_("SVG (vector)")))
ANIMATION_FORMATS = (
    ("gif", N_("GIF (256 colours)")),
    ("apng", N_("APNG (full alpha)")),
    ("webp", N_("WebP (small file)")),
    ("png", N_("PNG frames")),
    ("svg", N_("SVG frames")),
    ("godot", N_("Sheet + Godot")),
    ("unity", N_("Sheet + Unity")),
    ("json", N_("Sheet + JSON")),
)
FORMAT_TIPS = {
    "gif": N_("One animated file. No soft transparency: choose a background for clean edges"),
    "apng": N_("One animated file with full colour and transparency"),
    "webp": N_("One animated file, lossless, with full colour and transparency"),
    "png": N_("One PNG per image"),
    "svg": N_("One vector file per image"),
    "godot": N_("A sprite sheet per animation and a Godot 4 SpriteFrames resource (.tres)"),
    "unity": N_("A sprite sheet per animation with its .meta, sliced into sprites"),
    "json": N_("A sprite sheet per animation with TexturePacker JSON (hash)"),
}
SHEET_FORMATS = frozenset({"godot", "unity", "json"})
BACKGROUNDS = (
    (N_("Transparent"), None),
    (N_("White"), Color(255, 255, 255)),
    (N_("Black"), Color(0, 0, 0)),
)
MAX_COORDINATE = 1_000_000.0
FIELD_MIN_WIDTH = 56
EDIT_REFRESH_DELAY_MS = 150
MAX_LISTED_FRAMES = 12


def _narrow(widget: QWidget) -> None:
    """Let the widget shrink with the dock: its size hint fits its widest possible content,
    which would push the panel past the dock's width."""
    widget.setMinimumWidth(FIELD_MIN_WIDTH)
    widget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)


class _AreaChooser(QWidget):
    """The four area buttons, the numbers of the custom area and "only selected objects"."""

    changed = Signal()

    def __init__(
        self, session: Session, parent: QWidget | None = None, always_numbers: bool = True
    ) -> None:
        super().__init__(parent)
        self.session = session
        self._setting = False
        # An animation's fitted area depends on all its frames, so it has no numbers to show.
        self.always_numbers = always_numbers
        self.buttons: dict[str, QPushButton] = {}
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        row = QGridLayout()
        row.setSpacing(2)
        for index, (key, label) in enumerate(AREAS):
            button = QPushButton(tr(label))
            button.setCheckable(True)
            button.setToolTip(tr(AREA_TIPS[key]))
            _narrow(button)
            button.clicked.connect(self._on_button)
            self.group.addButton(button)
            self.buttons[key] = button
            row.addWidget(button, index // 2, index % 2)
        self.fields: dict[str, QDoubleSpinBox] = {}
        grid = QGridLayout()
        for i, name in enumerate(("X", "Y", "W", "H")):
            field = QDoubleSpinBox()
            field.setRange(-MAX_COORDINATE, MAX_COORDINATE)
            field.setDecimals(2)
            field.setKeyboardTracking(False)
            field.valueChanged.connect(self._on_field)
            _narrow(field)
            self.fields[name] = field
            grid.addWidget(QLabel(name), i // 2, (i % 2) * 2)
            grid.addWidget(field, i // 2, (i % 2) * 2 + 1)
        self.only_selected = QCheckBox(tr("Only selected objects"))
        self.only_selected.setToolTip(tr("Hide everything else in the export"))
        self.only_selected.toggled.connect(lambda _on: self.changed.emit())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row)
        self.numbers = QWidget()
        grid.setContentsMargins(0, 0, 0, 0)
        self.numbers.setLayout(grid)
        layout.addWidget(self.numbers)
        layout.addWidget(self.only_selected)
        self.buttons["drawing"].setChecked(True)

    def key(self) -> str:
        return next(k for k, b in self.buttons.items() if b.isChecked())

    def set_key(self, key: str) -> None:
        self.buttons[key].setChecked(True)
        self.changed.emit()

    def custom_rect(self) -> BBox:
        f = self.fields
        return BBox(f["X"].value(), f["Y"].value(), f["W"].value(), f["H"].value())

    def show_rect(self, rect: BBox | None) -> None:
        """The numbers of an area that is not custom."""
        self._setting = True
        for name, value in zip(
            "XYWH",
            (rect.x, rect.y, rect.width, rect.height) if rect is not None else (0, 0, 0, 0),
            strict=True,
        ):
            self.fields[name].setValue(value)
        self._setting = False

    def selection(self) -> tuple[str, ...]:
        return tuple(self.session.selection.ids)

    def sync_selection(self) -> None:
        """As in Inkscape, with nothing selected Selection cannot be chosen, and it falls back."""
        has_selection = bool(self.selection())
        self.buttons["selection"].setEnabled(has_selection)
        self.only_selected.setEnabled(has_selection)
        if not has_selection and self.buttons["selection"].isChecked():
            self.buttons["drawing"].setChecked(True)

    def sync_numbers(self) -> None:
        self.numbers.setVisible(self.always_numbers or self.key() == "custom")

    def _on_button(self) -> None:
        if self.key() == "custom" and not self.custom_rect().width:
            doc = self.session.document
            self.show_rect(BBox(0.0, 0.0, doc.width, doc.height))  # something to start from
        self.changed.emit()

    def _on_field(self) -> None:
        if self._setting:
            return
        self.buttons["custom"].setChecked(True)
        self.changed.emit()


def _wide_combo() -> QComboBox:
    combo = QComboBox()
    _narrow(combo)
    return combo


def _background_combo() -> QComboBox:
    combo = _wide_combo()
    for label, color in BACKGROUNDS:
        combo.addItem(tr(label), color)
    combo.addItem(tr("Custom…"), "custom")
    return combo


def _scale_box() -> QDoubleSpinBox:
    scale = QDoubleSpinBox()
    scale.setRange(0.01, 64.0)
    scale.setDecimals(2)
    scale.setSingleStep(0.5)
    scale.setValue(1.0)
    scale.setSuffix(" x")
    scale.setToolTip(tr("Pixels per document unit"))
    _narrow(scale)
    return scale


class ExportPanel(QWidget):
    """Both tabs. ``show_image`` and ``show_animation`` choose the tab."""

    exported = Signal(str)  # message for the status bar

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        self.written: list[Path] = []
        self._edited: set[str] = set()  # the file fields the user typed in or browsed to
        self._custom_background: Color = Color(255, 255, 255)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._scrolled(self._build_image_tab()), tr("Image"))
        self.tabs.addTab(self._scrolled(self._build_animation_tab()), tr("Animation"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tabs)
        session.selection.changed.connect(lambda _ids: self.refresh())
        # Edits come fast during a drag, and finding the area renders the document.
        self._edit_refresh = QTimer(self)
        self._edit_refresh.setSingleShot(True)
        self._edit_refresh.setInterval(EDIT_REFRESH_DELAY_MS)
        self._edit_refresh.timeout.connect(self.refresh)
        session.history.changed.connect(lambda _none: self._edit_refresh.start())

    @staticmethod
    def _scrolled(widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidget(widget)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        return scroll

    # --- image tab ------------------------------------------------------------------------

    def _build_image_tab(self) -> QWidget:
        tab = QWidget()
        self.image_area = _AreaChooser(self.session)
        self.image_area.changed.connect(self._refresh_image)
        self.image_scale = _scale_box()
        self.image_scale.valueChanged.connect(lambda _v: self._refresh_image())
        self.image_size = QLabel()
        self.image_format = _wide_combo()
        for key, label in IMAGE_FORMATS:
            self.image_format.addItem(tr(label), key)
        self.image_format.currentIndexChanged.connect(self._on_image_format)
        self.image_background = _background_combo()
        self.image_background.activated.connect(
            lambda _i: self._choose_custom(self.image_background)
        )
        self.image_file = QLineEdit(str(self._default_folder() / f"{self._default_stem()}.png"))
        _narrow(self.image_file)
        self.image_file.textEdited.connect(lambda _text: self._mark_edited("image"))
        browse = QPushButton(tr("Browse…"))
        browse.clicked.connect(self._browse_image)
        file_row = QHBoxLayout()
        file_row.addWidget(self.image_file, 1)
        file_row.addWidget(browse)
        self.image_export = QPushButton(tr("Export"))
        self.image_export.clicked.connect(self.export_current_image)
        self.image_result = QLabel()
        self.image_result.setWordWrap(True)
        form = QFormLayout(tab)
        form.addRow(self.image_area)
        form.addRow(tr("Scale"), self.image_scale)
        form.addRow(tr("Size"), self.image_size)
        form.addRow(tr("Format"), self.image_format)
        form.addRow(tr("Background"), self.image_background)
        form.addRow(tr("File"), file_row)
        form.addRow(self.image_export)
        form.addRow(self.image_result)
        return tab

    def _mark_edited(self, field: str) -> None:
        self._edited.add(field)

    def _follow_project(self) -> None:
        """File fields the user has not touched go with the project: opening or saving one moves
        its exports next to it."""
        folder, stem = self._default_folder(), self._default_stem()
        if "image" not in self._edited:
            suffix = f".{self.image_format.currentData()}"
            self.image_file.setText(str(folder / f"{stem}{suffix}"))
        if "folder" not in self._edited:
            self.folder.setText(str(folder))
        if "name" not in self._edited:
            self.base_name.setText(stem)

    def _default_folder(self) -> Path:
        return self.session.path.parent if self.session.path else Path.home()

    def _default_stem(self) -> str:
        return self.session.path.stem if self.session.path else "character"

    def _display(self):  # noqa: ANN202 - the rig's display
        return self.session.rig.display(self.session.document)

    def image_rect(self) -> BBox | None:
        """The area the Image tab exports now; None if it is empty."""
        doc = self.session.document
        area = self.image_area
        key = area.key()
        if key == "page":
            return BBox(0.0, 0.0, doc.width, doc.height)
        if key == "custom":
            return area.custom_rect()
        scale = self.image_scale.value()
        if key == "selection":
            return visible_area(doc, self._display(), area.selection(), scale)
        only = area.selection() if area.only_selected.isChecked() else ()
        return visible_area(doc, self._display(), only, scale)

    def _refresh_image(self) -> None:
        area = self.image_area
        area.sync_selection()
        area.sync_numbers()
        rect = self.image_rect()
        if area.key() != "custom":
            area.show_rect(rect)
        if rect is None:
            self.image_size.setText(tr("Nothing to export"))
            return
        scale = self.image_scale.value()
        self.image_size.setText(
            tr("{0} x {1} px").format(round(rect.width * scale), round(rect.height * scale))
        )

    def _on_image_format(self) -> None:
        suffix = f".{self.image_format.currentData()}"
        text = self.image_file.text().strip()
        if text:
            self.image_file.setText(str(Path(text).with_suffix(suffix)))
        self.image_background.setEnabled(suffix != ".svg")

    def _browse_image(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, tr("Export image"), self.image_file.text(), tr("Images") + " (*.png *.webp *.svg)"
        )
        if path:
            self.image_file.setText(path)
            self._mark_edited("image")

    def _background(self, combo: QComboBox) -> Color | None:
        data = combo.currentData()
        return self._custom_background if data == "custom" else data

    def _choose_custom(self, combo: QComboBox) -> None:
        if combo.currentData() != "custom":
            return
        now = self._custom_background
        chosen = QColorDialog.getColor(QColor(now.r, now.g, now.b), self, tr("Background"))
        if chosen.isValid():
            self._custom_background = Color(chosen.red(), chosen.green(), chosen.blue())

    def export_current_image(self) -> None:
        text = self.image_file.text().strip()
        if not text:
            self._report(self.image_result, tr("Choose a file"))
            return
        self.save_image(Path(text))

    def save_image(self, path: Path) -> None:
        """Write the Image tab's image to ``path`` (the extension defaults to the format)."""
        target = path if path.suffix else path.with_suffix(f".{self.image_format.currentData()}")
        rect = self.image_rect()
        if rect is None:
            self._report(self.image_result, tr("Nothing to export"))
            return
        area = self.image_area
        only = area.selection() if area.only_selected.isChecked() else ()
        try:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            written = export_image(
                self.session.document,
                target,
                self._display(),
                rect,
                self.image_scale.value(),
                only,
                self._background(self.image_background),
                self.session.settings.svg_text_to_path,
            )
        except (ExportError, ImageTooBigError, OSError) as exc:
            self._report(self.image_result, str(exc))
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.written = [written]
        self._report(self.image_result, tr("Wrote {0}").format(written))
        self.exported.emit(tr("Exported {0}").format(written))

    # --- animation tab --------------------------------------------------------------------

    def _build_animation_tab(self) -> QWidget:
        tab = QWidget()
        self.animations = QListWidget()
        self.animations.setMaximumHeight(110)
        self.animations.itemChanged.connect(lambda _item: self._refresh_animation())
        self.first_frame = QSpinBox()
        self.last_frame = QSpinBox()
        self.last_frame.setRange(0, 0)  # at its end, so it follows the end of the animations
        self.frame_count = QSpinBox()
        self.frame_count.setRange(0, 100_000)
        self.frame_count.setSpecialValueText(tr("All"))
        self.frame_count.setToolTip(tr("How many images to take from the range, evenly spread"))
        for box in (self.first_frame, self.last_frame, self.frame_count):
            _narrow(box)
            box.valueChanged.connect(lambda _v: self._refresh_animation())
        self.frames_info = QLabel()
        self.frames_info.setWordWrap(True)
        self.animation_area = _AreaChooser(self.session, always_numbers=False)
        self.animation_area.changed.connect(self._refresh_animation)
        self.animation_format = _wide_combo()
        for index, (key, label) in enumerate(ANIMATION_FORMATS):
            self.animation_format.addItem(tr(label), key)
            self.animation_format.setItemData(
                index, tr(FORMAT_TIPS[key]), Qt.ItemDataRole.ToolTipRole
            )
        self.animation_format.currentIndexChanged.connect(lambda _i: self._refresh_animation())
        self.animation_scale = _scale_box()
        self.padding = QSpinBox()
        _narrow(self.padding)
        self.padding.setRange(0, 512)
        self.padding.setValue(2)
        self.padding.setSuffix(" px")
        self.spacing = QSpinBox()
        _narrow(self.spacing)
        self.spacing.setRange(0, 512)
        self.spacing.setValue(2)
        self.spacing.setSuffix(" px")
        self.columns = QSpinBox()
        _narrow(self.columns)
        self.columns.setRange(0, 1000)
        self.columns.setSpecialValueText(tr("Auto"))
        self.animation_background = _background_combo()
        self.animation_background.activated.connect(
            lambda _i: self._choose_custom(self.animation_background)
        )
        self.folder = QLineEdit(str(self._default_folder()))
        _narrow(self.folder)
        self.folder.textEdited.connect(lambda _text: self._mark_edited("folder"))
        browse = QPushButton(tr("Browse…"))
        browse.clicked.connect(self._browse_folder)
        folder_row = QHBoxLayout()
        folder_row.addWidget(self.folder, 1)
        folder_row.addWidget(browse)
        self.base_name = QLineEdit(self._default_stem())
        self.base_name.textEdited.connect(lambda _text: self._mark_edited("name"))
        self.animation_export = QPushButton(tr("Export"))
        self.animation_export.clicked.connect(self.export_current_animation)
        self.animation_result = QLabel()
        self.animation_result.setWordWrap(True)
        form = QFormLayout(tab)
        self.animation_form = form
        form.addRow(self.animations)
        form.addRow(tr("First frame"), self.first_frame)
        form.addRow(tr("Last frame"), self.last_frame)
        form.addRow(tr("Images"), self.frame_count)
        form.addRow(self.frames_info)
        form.addRow(self.animation_area)
        form.addRow(tr("Format"), self.animation_format)
        form.addRow(tr("Scale"), self.animation_scale)
        form.addRow(tr("Padding"), self.padding)
        form.addRow(tr("Spacing"), self.spacing)
        form.addRow(tr("Columns"), self.columns)
        form.addRow(tr("Background"), self.animation_background)
        form.addRow(tr("Folder"), folder_row)
        form.addRow(tr("File name"), self.base_name)
        form.addRow(self.animation_export)
        form.addRow(self.animation_result)
        return tab

    def _browse_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, tr("Export folder"), self.folder.text())
        if folder:
            self.folder.setText(folder)
            self._mark_edited("folder")

    def chosen_animations(self) -> list[Animation]:
        wanted = {
            self.animations.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.animations.count())
            if self.animations.item(i).checkState() == Qt.CheckState.Checked
        }
        return [a for a in self.session.document.animations if a.id in wanted]

    def _fill_animations(self) -> None:
        """List the document's animations; those listed before keep their tick, and a new one
        starts ticked only if it is the active one."""
        before = {
            self.animations.item(i).data(Qt.ItemDataRole.UserRole): self.animations.item(
                i
            ).checkState()
            for i in range(self.animations.count())
        }
        active = self.session.rig.active_animation_id
        animations = self.session.document.animations
        self.animations.blockSignals(True)
        self.animations.clear()
        for animation in animations:
            item = QListWidgetItem(
                tr("{0}  ({1} frames, {2:g} fps)").format(
                    animation.name, animation.length, animation.fps
                )
            )
            item.setData(Qt.ItemDataRole.UserRole, animation.id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            ticked = animation.id == active or (active is None and len(animations) == 1)
            default = Qt.CheckState.Checked if ticked else Qt.CheckState.Unchecked
            item.setCheckState(before.get(animation.id, default))
            self.animations.addItem(item)
        self.animations.blockSignals(False)

    def animation_options(self) -> ExportOptions:
        area = self.animation_area
        key = area.key()
        return ExportOptions(
            format=str(self.animation_format.currentData()),
            scale=self.animation_scale.value(),
            fit_content=key == "drawing",
            padding=self.padding.value(),
            spacing=self.spacing.value(),
            columns=self.columns.value(),
            area=area.custom_rect() if key == "custom" else None,
            selection=area.selection(),
            fit_selection=key == "selection",
            only_selection=area.only_selected.isChecked() and bool(area.selection()),
            first_frame=self.first_frame.value(),
            last_frame=self.last_frame.value(),
            frame_count=self.frame_count.value(),
            background=self._background(self.animation_background),
            text_to_path=self.session.settings.svg_text_to_path,
        )

    def _refresh_animation(self) -> None:
        self.animation_area.sync_selection()
        self.animation_area.sync_numbers()
        chosen = self.chosen_animations()
        longest = max((a.length for a in chosen), default=1)
        # Follow the end of the range when it was at the end.
        at_end = self.last_frame.value() >= self.last_frame.maximum()
        for box in (self.first_frame, self.last_frame):
            box.blockSignals(True)
            box.setRange(0, longest - 1)
            box.blockSignals(False)
        if at_end:
            self.last_frame.blockSignals(True)
            self.last_frame.setValue(longest - 1)
            self.last_frame.blockSignals(False)
        if self.first_frame.value() > self.last_frame.value():
            self.first_frame.blockSignals(True)
            self.first_frame.setValue(self.last_frame.value())
            self.first_frame.blockSignals(False)
        options = self.animation_options()
        if chosen:
            parts = []
            for animation in chosen[:3]:
                frames = frames_of(animation, options)
                fps = played_at(animation, frames, options).fps
                text = tr("{0}: {1} images at {2:.3g} fps").format(animation.name, len(frames), fps)
                if options.frame_count > 0 and len(frames) <= MAX_LISTED_FRAMES:
                    text += tr(" (frames {0})").format(", ".join(str(f) for f in frames))
                parts.append(text)
            more = tr(" and {0} more").format(len(chosen) - 3) if len(chosen) > 3 else ""
            self.frames_info.setText("; ".join(parts) + more)
        else:
            self.frames_info.setText(tr("Tick the animations to export"))
        self.animation_export.setEnabled(bool(chosen))
        format_key = options.format
        self.animation_format.setToolTip(tr(FORMAT_TIPS[format_key]))
        sheet = format_key in SHEET_FORMATS
        fits = self.animation_area.key() in ("drawing", "selection")
        self._set_row_visible(self.spacing, sheet)
        self._set_row_visible(self.columns, sheet)
        self._set_row_visible(self.padding, fits)
        self._set_row_visible(self.animation_background, format_key != "svg")

    def _set_row_visible(self, field: QWidget, visible: bool) -> None:
        self.animation_form.labelForField(field).setVisible(visible)
        field.setVisible(visible)

    def export_current_animation(self) -> None:
        chosen = self.chosen_animations()
        try:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            written = export_animations(
                self.session.document,
                chosen,
                self.folder.text(),
                self.base_name.text(),
                self.animation_options(),
            )
        except (ExportError, ImageTooBigError, OSError) as exc:
            self._report(self.animation_result, str(exc))
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.written = written
        where = written[0].parent if written else self.folder.text()
        self._report(
            self.animation_result, tr("Wrote {0} files to {1}").format(len(written), where)
        )
        self.exported.emit(tr("Exported {0} files to {1}").format(len(written), where))

    # --- shared ---------------------------------------------------------------------------

    @staticmethod
    def _report(label: QLabel, text: str) -> None:
        label.setText(text)

    def refresh(self) -> None:
        """Bring the numbers up to date; rendering the area only matters while it shows."""
        if not self.isVisible():
            return
        self._follow_project()
        if self.tabs.currentIndex() == 0:
            self._refresh_image()
        else:
            self._fill_animations()
            self._refresh_animation()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.refresh()

    def show_image(self) -> None:
        self.tabs.setCurrentIndex(0)
        self._start_on_selection(self.image_area)
        self.refresh()

    def show_animation(self) -> None:
        self.tabs.setCurrentIndex(1)
        self._start_on_selection(self.animation_area)
        self.refresh()

    def _start_on_selection(self, area: _AreaChooser) -> None:
        """Opening the panel with objects selected is exporting those, as the user asked."""
        area.sync_selection()
        if area.selection() and area.key() != "custom":
            area.buttons["selection"].setChecked(True)
