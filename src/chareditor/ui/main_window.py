"""Main window: canvas, tool bars, properties panel and status bar."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import (
    QByteArray,
    QMimeData,
    QRectF,
    QSettings,
    QSignalBlocker,
    QSize,
    Qt,
    QTimer,
)
from PySide6.QtGui import QCloseEvent, QCursor, QGuiApplication, QShowEvent
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QDockWidget,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QScrollArea,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from chareditor.api import EditorApi
from chareditor.api.live import LiveError
from chareditor.core import clipboard
from chareditor.core.commands.animation_cmds import AnimationError
from chareditor.core.commands.base import CompoundCommand
from chareditor.core.commands.clip_cmds import ClipError, ClipKind
from chareditor.core.commands.document_cmds import (
    delete_nodes,
    insert_nodes,
    lower_nodes,
    nodes_to_back,
    nodes_to_front,
    objects_to_paths,
    raise_nodes,
)
from chareditor.core.commands.mesh_cmds import MeshError, contour_mesh
from chareditor.core.commands.motion_cmds import generate_bone_motion, generate_mesh_motion
from chareditor.core.commands.path_cmds import BooleanError, PathOpError, boolean_nodes
from chareditor.core.commands.skeleton_cmds import (
    bind_nodes,
    bind_nodes_smooth,
    reset_pose,
    unbind_nodes,
)
from chareditor.core.commands.structure_cmds import (
    StructureError,
    duplicate_layer,
    group_nodes,
    rename_node,
    ungroup_nodes,
)
from chareditor.core.commands.switch_cmds import (
    SwitchError,
    import_lipsync,
    set_switch,
    step_switch,
    switch_of,
)
from chareditor.core.document import Document, Group, Node
from chareditor.core.elements import Element
from chareditor.core.geometry.boolean import BooleanOp
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.i18n import DEFAULT_LANGUAGE, current_language, tr
from chareditor.core.lipsync import FILE_FILTER as LIPSYNC_FILTER
from chareditor.core.lipsync import LipSyncError, read_lipsync
from chareditor.core.motion import MotionError
from chareditor.core.project import serializer
from chareditor.core.rig import find_bone
from chareditor.core.session import Session
from chareditor.core.skeleton import SkeletonError
from chareditor.core.style import Color
from chareditor.core.svg.importer import SvgImportError, import_svg, layers_as_groups
from chareditor.render import geometry
from chareditor.render.qt_path import from_qcolor, to_qcolor
from chareditor.tools.base import MenuItem, Tool, ToolContext
from chareditor.tools.bone_tool import BoneTool
from chareditor.tools.contour_tool import ContourMeshTool
from chareditor.tools.dropper_tool import DropperTool
from chareditor.tools.ellipse_tool import EllipseTool
from chareditor.tools.eraser_tool import EraserTool
from chareditor.tools.gradient_tool import GradientTool
from chareditor.tools.measure_tool import MeasureTool
from chareditor.tools.mesh_tool import MeshTool
from chareditor.tools.node_tool import NodeTool
from chareditor.tools.paint_bucket_tool import PaintBucketTool
from chareditor.tools.pen_tool import PenTool
from chareditor.tools.pencil_tool import PencilTool
from chareditor.tools.polygon_tool import PolygonTool
from chareditor.tools.pose_tool import PoseTool
from chareditor.tools.rect_tool import RectTool
from chareditor.tools.select_tool import SelectTool
from chareditor.tools.shape_builder_tool import ShapeBuilderTool
from chareditor.tools.spiral_tool import SpiralTool
from chareditor.tools.text_tool import TextTool
from chareditor.tools.zoom_tool import ZoomTool
from chareditor.ui import selection_ops
from chareditor.ui.actions import Actions, build_menus, create_actions
from chareditor.ui.appearance import relaunch
from chareditor.ui.bottom_bars import LayerSelector, PaletteBar, StyleIndicator, ZoomField, labeled
from chareditor.ui.canvas.rulers import RULER_SIZE, Ruler
from chareditor.ui.canvas.view import CanvasView
from chareditor.ui.dock_chrome import DockTitleBar, update_dock_chrome
from chareditor.ui.documentation_window import DocumentationWindow
from chareditor.ui.lipsync_dialog import LipSyncDialog
from chareditor.ui.live_server import LiveServer
from chareditor.ui.motion_dialog import MotionDialog
from chareditor.ui.panels.align_panel import AlignPanel
from chareditor.ui.panels.bones_panel import BonesPanel
from chareditor.ui.panels.document_panel import DocumentPanel
from chareditor.ui.panels.export_panel import ExportPanel
from chareditor.ui.panels.layers_panel import LayersPanel
from chareditor.ui.panels.preferences_panel import PreferencesPanel
from chareditor.ui.panels.properties_panel import PropertiesPanel
from chareditor.ui.panels.text_panel import TextPanel
from chareditor.ui.panels.timeline_panel import TimelinePanel
from chareditor.ui.panels.transform_panel import TransformPanel
from chareditor.ui.preferences import load_preferences, save_preferences
from chareditor.ui.toolbar import ToolBox, ToolControls

APP_NAME = "Character Editor"
ALLOW_AI_KEY = "ai/allow_connection"
WINDOW_STATE_KEY = "window/state"
TIMELINE_HEIGHT = 250  # at first; the user can drag it from the separator above it
# Tools usable in pose mode (they do not edit the art).
MOTION_MESH_POINTS = 16  # of the mesh an object gets if a motion finds it with none
POSE_MODE_TOOLS = {"pose", "zoom", "measure", "mesh", "contour"}
FILE_FILTER = f"Character Editor project (*{serializer.FILE_EXTENSION})"
OPEN_FILTER = f"Projects and SVG (*{serializer.FILE_EXTENSION} *.svg);;{FILE_FILTER};;SVG (*.svg)"
SVG_FILTER = "SVG (*.svg)"
# Path menu commands return the command, optionally with the ids to select.
PathCommandResult = (
    CompoundCommand | tuple[CompoundCommand, list[str]] | tuple[CompoundCommand, str]
)


class MainWindow(QMainWindow):
    def __init__(self, session: Session | None = None) -> None:
        super().__init__()
        self.session = session or Session()
        load_preferences(self.session.settings)
        self._changing_tool = False
        self._dock_chrome_pending = False
        self._paste_count = 0
        self._internal_clipboard = ""
        self._fitted = False
        self.setDockOptions(
            QMainWindow.DockOption.AnimatedDocks | QMainWindow.DockOption.AllowTabbedDocks
        )
        self.setTabPosition(Qt.DockWidgetArea.RightDockWidgetArea, QTabWidget.TabPosition.North)

        # Canvas with rulers ------------------------------------------------
        self.view = CanvasView(self.session)
        self.h_ruler = Ruler(self.view, Qt.Orientation.Horizontal)
        self.v_ruler = Ruler(self.view, Qt.Orientation.Vertical)
        corner = QWidget()
        corner.setFixedSize(RULER_SIZE, RULER_SIZE)
        self._ruler_widgets: list[QWidget] = [self.h_ruler, self.v_ruler, corner]
        canvas_area = QWidget()
        grid = QGridLayout(canvas_area)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(0)
        grid.addWidget(corner, 0, 0)
        grid.addWidget(self.h_ruler, 0, 1)
        grid.addWidget(self.v_ruler, 1, 0)
        grid.addWidget(self.view, 1, 1)

        # Tools -------------------------------------------------------------
        self.tool_context = ToolContext(
            self.session,
            request_redraw=self.view.viewport().update,
            pixel_size=self.view.pixel_size,
            ask_color=self._ask_color,
            set_status=lambda text: self.statusBar().showMessage(tr(text), 3000),
            activate_tool=self.set_tool,
            zoom_at=self._zoom_at,
            zoom_to=lambda box: self.view.fit_rect(QRectF(box.x, box.y, box.width, box.height)),
            show_menu=self._show_tool_menu,
            show_object_menu=self._show_object_menu,
            ask_text=self._ask_text,
        )
        tools: list[Tool] = [
            SelectTool(self.tool_context),
            NodeTool(self.tool_context),
            ShapeBuilderTool(self.tool_context),
            RectTool(self.tool_context),
            EllipseTool(self.tool_context),
            PolygonTool(self.tool_context),
            SpiralTool(self.tool_context),
            PenTool(self.tool_context),
            PencilTool(self.tool_context),
            TextTool(self.tool_context),
            GradientTool(self.tool_context),
            DropperTool(self.tool_context),
            PaintBucketTool(self.tool_context),
            EraserTool(self.tool_context),
            MeasureTool(self.tool_context),
            ZoomTool(self.tool_context),
            BoneTool(self.tool_context),
            PoseTool(self.tool_context),
            MeshTool(self.tool_context),
            ContourMeshTool(self.tool_context),
        ]
        self.tools = {t.name: t for t in tools}
        self.toolbox = ToolBox(tools, self.set_tool)

        # Central area: tool box | canvas, palette below (Inkscape layout) ---
        self.palette_bar = PaletteBar(self.session)
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        middle = QHBoxLayout()
        middle.setSpacing(0)
        middle.addWidget(self.toolbox)
        middle.addWidget(canvas_area, 1)
        outer.addLayout(middle, 1)
        outer.addWidget(self.palette_bar)
        self.setCentralWidget(central)

        # Actions, menus and top bars -----------------------------------------
        self.acts: Actions = create_actions(self)
        build_menus(self.menuBar(), self.acts, self)
        a = self.acts
        self.commands_bar = self._build_commands_bar()
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.commands_bar)
        self.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        self.tool_controls = ToolControls(self.session)
        self.tool_controls.add_select_actions([
            a.select_all, a.deselect, None, a.rotate_ccw, a.rotate_cw, a.flip_h, a.flip_v, None,
            a.to_back, a.lower, a.raise_, a.to_front,
        ])  # fmt: skip
        node_tool = self.tools["node"]
        assert isinstance(node_tool, NodeTool)
        self.tool_controls.add_node_controls(node_tool)
        mesh_tool = self.tools["mesh"]
        assert isinstance(mesh_tool, MeshTool)
        self.tool_controls.add_mesh_controls(mesh_tool)
        contour_tool = self.tools["contour"]
        assert isinstance(contour_tool, ContourMeshTool)
        self.tool_controls.add_contour_controls(contour_tool)
        builder = self.tools["booleans"]
        assert isinstance(builder, ShapeBuilderTool)
        self.tool_controls.add_shape_builder_controls(builder)
        self.tool_controls.add_snap_button(
            a.snap_enabled, [a.snap_grid, a.snap_nodes, a.snap_edges, a.snap_bbox, a.snap_page]
        )
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.tool_controls)

        # Docked dialogs (tabbed, like Inkscape's dock) -----------------------
        self.properties = PropertiesPanel(self.session)
        scroll = QScrollArea()
        scroll.setWidget(self.properties)
        scroll.setWidgetResizable(True)
        self.fill_stroke_dock = self._dock(tr("Fill and Stroke"), "properties_dock", scroll)
        self.properties.gradient_chosen = self._on_gradient_chosen
        self.properties.show_message = lambda text: self.statusBar().showMessage(text, 5000)
        self.layers = LayersPanel(self.session)
        self.objects_dock = self._dock(tr("Layers and Objects"), "layers_dock", self.layers)
        self.tabifyDockWidget(self.fill_stroke_dock, self.objects_dock)
        # Dialogs opened on demand join the same tab group.
        self.align_panel = AlignPanel(self.session)
        self.align_dock = self._dock(tr("Align and Distribute"), "align_dock", self.align_panel)
        self.transform_panel = TransformPanel(self.session)
        self.transform_dock = self._dock(tr("Transform"), "transform_dock", self.transform_panel)
        self.document_panel = DocumentPanel(self.session)
        self.document_dock = self._dock(
            tr("Document Properties"), "document_dock", self.document_panel
        )
        self.bones_panel = BonesPanel(self.session)
        self.bones_dock = self._dock(tr("Bones"), "bones_dock", self.bones_panel)
        self.tabifyDockWidget(self.objects_dock, self.bones_dock)
        self.timeline_panel = TimelinePanel(self.session)
        self.timeline_panel.request_pose_mode = lambda: self.acts.pose_mode.setChecked(True)
        self.timeline_dock = QDockWidget(tr("Timeline"), self)
        self.timeline_dock.setObjectName("timeline_dock")
        self.timeline_dock.setWidget(self.timeline_panel)
        self.timeline_dock.setTitleBarWidget(DockTitleBar(self.timeline_dock))
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.timeline_dock)
        self.text_panel = TextPanel(self.session)
        self.text_panel.defaults_changed.connect(self.tool_controls.sync_settings)
        self.text_dock = self._dock(tr("Text and Font"), "text_dock", self.text_panel)
        self.preferences_panel = PreferencesPanel(self.session)
        self.preferences_panel.changed.connect(self.tool_controls.sync_settings)
        self.preferences_panel.restart_requested.connect(self._restart)
        self.preferences_dock = self._dock(
            tr("Preferences"), "preferences_dock", self.preferences_panel
        )
        self.documentation_window: DocumentationWindow | None = None
        self.export_panel = ExportPanel(self.session)
        self.export_panel.exported.connect(lambda text: self.statusBar().showMessage(text, 5000))
        self.export_dock = self._dock(tr("Export"), "export_dock", self.export_panel)
        for dock in (self.align_dock, self.transform_dock, self.document_dock,
                     self.text_dock, self.preferences_dock, self.export_dock):  # fmt: skip
            self.tabifyDockWidget(self.objects_dock, dock)
            dock.hide()
        self.fill_stroke_dock.raise_()

        # Status bar ----------------------------------------------------------
        self.style_indicator = StyleIndicator(self.session)
        self.layer_selector = LayerSelector(self.session)
        self.coords_label = QLabel("")
        self.coords_label.setMinimumWidth(150)
        self.zoom_field = ZoomField(self.view.set_zoom)
        self.message_label = QLabel("")
        status = self.statusBar()
        status.setSizeGripEnabled(False)
        # All widgets are permanent so that temporary messages show in the middle
        # label (as in Inkscape) instead of being painted over the left widgets.
        status.addPermanentWidget(self.style_indicator)
        status.addPermanentWidget(labeled(tr("Layer"), self.layer_selector))
        status.addPermanentWidget(self.message_label, 1)
        status.messageChanged.connect(self.message_label.setText)
        status.addPermanentWidget(self.coords_label)
        status.addPermanentWidget(labeled("Z", self.zoom_field))

        for toggle in (a.toggle_rulers, a.toggle_commands, a.toggle_tool_controls,
                       a.toggle_toolbox, a.toggle_palette, a.toggle_statusbar):  # fmt: skip
            toggle.setChecked(True)
        self._init_snap_actions()
        a.show_bones.setChecked(True)
        self._sync_skeleton_actions()  # auto-key and keyframe locks, without signals
        self.session.rig.changed.connect(lambda _: self._sync_skeleton_actions())
        self.session.rig.changed.connect(lambda _: self.style_indicator.update())

        # Signals -------------------------------------------------------------
        self.view.cursor_moved.connect(self._on_cursor_moved)
        self.view.space_tapped.connect(self.acts.play.trigger)
        self.view.zoom_changed.connect(self._on_zoom_changed)
        self.view.view_changed.connect(self._update_rulers)
        self.session.history.changed.connect(lambda _: self._update_state())
        self.session.selection.changed.connect(lambda _ids: self._update_state())
        self.session.selection.changed.connect(
            lambda _ids: self.tool_controls.sync_from_selection()
        )
        self.session.document_replaced.connect(lambda _doc: self._update_state())

        self.live_server = LiveServer(EditorApi(self.session, live=True), self)
        self.live_server.tool_called.connect(
            lambda name: self.statusBar().showMessage(tr("AI: {0}").format(name), 2000)
        )
        if QSettings().value(ALLOW_AI_KEY, False, bool):
            a.allow_ai.setChecked(True)

        self.set_tool("select")
        self.resize(1280, 800)
        self._restore_window_state()
        self._update_state()

    # --- setup helpers ---------------------------------------------------

    def _build_commands_bar(self) -> QToolBar:
        """Inkscape's commands bar: file, edit, zoom, object and dialog shortcuts."""
        a = self.acts
        bar = QToolBar(tr("Commands Bar"))
        bar.setObjectName("commands_bar")
        bar.setIconSize(QSize(18, 18))
        for action in (
            a.new, a.open, a.save, None, a.import_svg, a.export_svg, None,
            a.undo, a.redo, None, a.copy, a.cut, a.paste, None,
            a.zoom_selection, a.zoom_drawing, a.zoom_fit, a.zoom_center_page, None,
            a.duplicate, None, a.group, a.ungroup, None,
            a.fill_stroke, a.text_font, a.objects, a.align, None,
            a.document_properties, a.preferences,
        ):  # fmt: skip
            bar.addAction(action) if action else bar.addSeparator()
        return bar

    def _dock(self, title: str, name: str, widget: QWidget) -> QDockWidget:
        dock = QDockWidget(title, self)
        dock.setObjectName(name)
        if not isinstance(widget, QScrollArea):
            # A panel scrolls on small screens instead of forcing a taller window.
            scroll = QScrollArea()
            scroll.setWidget(widget)
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            widget = scroll
        dock.setWidget(widget)
        dock.setMinimumWidth(260)
        # Tabs name the dialogs, as in Inkscape's dock (see ``update_dock_chrome``).
        dock.setTitleBarWidget(QWidget())
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        self._watch_dock(dock)
        return dock

    def _watch_dock(self, dock: QDockWidget) -> None:
        # Bound methods, not lambdas: Qt disconnects them when the window goes.
        dock.visibilityChanged.connect(self._dock_chrome_later)
        dock.topLevelChanged.connect(self._dock_chrome_later)
        dock.dockLocationChanged.connect(self._dock_chrome_later)

    def _dock_chrome_later(self, *_changed: object) -> None:
        # Qt is still moving tabs when these signals arrive.
        if not self._dock_chrome_pending:
            self._dock_chrome_pending = True
            QTimer.singleShot(0, self, self._update_dock_chrome)  # dies with the window

    def _update_dock_chrome(self) -> None:
        self._dock_chrome_pending = False
        docks = [d for d in self.findChildren(QDockWidget) if d is not self.timeline_dock]
        update_dock_chrome(self, docks)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._fitted:
            self._fitted = True
            if not QSettings().contains(WINDOW_STATE_KEY):
                self.resizeDocks([self.timeline_dock], [TIMELINE_HEIGHT], Qt.Orientation.Vertical)
                self._fit_side_docks()
            self._update_dock_chrome()
            self.view.fit_document()

    def _ask_color(self, color: Color) -> Color | None:
        chosen = QColorDialog.getColor(
            to_qcolor(color),
            self,
            tr("Choose color"),
            QColorDialog.ColorDialogOption.ShowAlphaChannel,
        )
        return from_qcolor(chosen) if chosen.isValid() else None

    def _restore_window_state(self) -> None:
        settings = QSettings()
        geometry_data = settings.value("window/geometry")
        if isinstance(geometry_data, QByteArray):
            self.restoreGeometry(geometry_data)
        state = settings.value(WINDOW_STATE_KEY)
        if isinstance(state, QByteArray):
            self.restoreState(state)  # which panels are open, and their sizes

    def set_tool(self, name: str) -> None:
        tool = self.tools[name]
        self._changing_tool = True
        try:
            if name not in POSE_MODE_TOOLS:
                # Every other tool edits the art, which is done at rest.
                self.session.rig.set_pose_mode(False)
            # Before activating: a tool may replace the message with its own hint.
            self.statusBar().showMessage(self.toolbox.actions_by_name[name].text(), 2000)
            self.view.set_tool(tool)
            self.toolbox.set_checked(name)
            self.tool_controls.show_for(name)
        finally:
            self._changing_tool = False

    def _update_state(self) -> None:
        history = self.session.history
        a = self.acts
        a.undo.setEnabled(history.can_undo())
        named = current_language() == DEFAULT_LANGUAGE  # the core names steps in English
        undo_name = history.undo_label() if named else ""
        redo_name = history.redo_label() if named else ""
        a.undo.setText(tr("&Undo {0}").format(undo_name).rstrip())
        a.redo.setEnabled(history.can_redo())
        a.redo.setText(tr("&Redo {0}").format(redo_name).rstrip())
        has_selection = not self.session.selection.is_empty()
        for action in (
            a.cut, a.copy, a.duplicate, a.delete, a.raise_, a.lower, a.to_front, a.to_back,
            a.object_to_path, a.group, a.ungroup, a.rotate_cw, a.rotate_ccw, a.flip_h, a.flip_v,
            a.zoom_selection, a.deselect, a.stroke_to_path, a.break_apart, a.simplify, a.reverse,
        ):  # fmt: skip
            action.setEnabled(has_selection)
        a.ungroup.setEnabled(any(isinstance(n, Group) for n in self.session.selection.nodes()))
        self.style_indicator.update()
        several = len(self.session.selection.ids) >= 2
        for action in (
            a.union, a.difference, a.intersection, a.exclusion, a.division, a.cut_path, a.combine,
        ):  # fmt: skip
            action.setEnabled(several)
        name = self.session.path.name if self.session.path else tr("Untitled")
        self.setWindowTitle(f"{name}{'*' if self.session.is_modified() else ''} — {APP_NAME}")
        self.view.viewport().update()

    def view_update_snapping(self) -> None:
        a, snap = self.acts, self.session.settings.snap
        snap.enabled = a.snap_enabled.isChecked()
        snap.grid = a.snap_grid.isChecked()
        snap.nodes = a.snap_nodes.isChecked()
        snap.edges = a.snap_edges.isChecked()
        snap.bbox = a.snap_bbox.isChecked()
        snap.page = a.snap_page.isChecked()
        for action in (a.snap_grid, a.snap_nodes, a.snap_edges, a.snap_bbox, a.snap_page):
            action.setEnabled(snap.enabled)

    def _init_snap_actions(self) -> None:
        a, snap = self.acts, self.session.settings.snap
        for action, value in (
            (a.snap_enabled, snap.enabled), (a.snap_grid, snap.grid), (a.snap_nodes, snap.nodes),
            (a.snap_edges, snap.edges), (a.snap_bbox, snap.bbox), (a.snap_page, snap.page),
        ):  # fmt: skip
            action.setChecked(value)

    def _on_cursor_moved(self, x: float, y: float) -> None:
        self.coords_label.setText(tr("X: {0:8.2f}   Y: {1:8.2f}").format(x, y))
        self.h_ruler.set_cursor(x, y)
        self.v_ruler.set_cursor(x, y)

    def _on_zoom_changed(self, zoom: float) -> None:
        self.zoom_field.show_zoom(zoom)

    def _update_rulers(self) -> None:
        self.h_ruler.update()
        self.v_ruler.update()

    # --- file ------------------------------------------------------------

    def maybe_save(self) -> bool:
        """Ask to save unsaved changes. Returns False if the user cancelled."""
        if not self.session.is_modified():
            return True
        answer = QMessageBox.warning(
            self,
            APP_NAME,
            tr("The document has unsaved changes. Save them?"),
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.file_save()
        return answer == QMessageBox.StandardButton.Discard

    def file_new(self) -> None:
        if self.maybe_save():
            self.session.new_document()

    def file_open(self) -> None:
        if not self.maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Open"), "", OPEN_FILTER)
        if path:
            self.open_path(Path(path))

    def open_path(self, path: Path) -> None:
        try:
            warnings = self.session.open(path)
        except (OSError, serializer.ProjectFormatError, SvgImportError) as exc:
            QMessageBox.critical(
                self, APP_NAME, tr("Could not open {0}:\n{1}").format(path.name, exc)
            )
            return
        self._show_import_warnings(path, warnings)

    def _show_import_warnings(self, path: Path, warnings: list[str]) -> None:
        if not warnings:
            return
        shown = warnings[:15]
        if len(warnings) > 15:
            shown.append(tr("… and {0} more").format(len(warnings) - 15))
        QMessageBox.warning(
            self,
            APP_NAME,
            tr("{0} was imported with some parts skipped:\n\n• ").format(path.name)
            + "\n• ".join(shown),
        )

    def file_import_svg(self) -> None:
        """Add an SVG to the current layer: one group per imported layer."""
        path, _ = QFileDialog.getOpenFileName(self, tr("Import SVG"), "", SVG_FILTER)
        if path:
            self.import_svg_path(Path(path))

    def import_svg_path(self, path: Path) -> None:
        try:
            result = import_svg(path)
        except (OSError, SvgImportError) as exc:
            QMessageBox.critical(
                self, APP_NAME, tr("Could not import {0}:\n{1}").format(path.name, exc)
            )
            return
        groups = layers_as_groups(result.document)
        if groups:
            layer = self.session.selection.current_layer()
            nodes: list[Node] = list(groups)
            self.session.execute(insert_nodes(layer, len(layer.children), nodes, tr("Import")))
            self.session.selection.set(g.id for g in groups)
        self._show_import_warnings(path, result.warnings)

    def animation_import_lipsync(self) -> None:
        """Key the selected switch group from a Papagayo / Rhubarb file."""
        doc, rig = self.session.document, self.session.rig
        group = next((g for i in self.session.selection.ids if (g := switch_of(doc, i))), None)
        if group is None:
            self.statusBar().showMessage(tr("Select a switch group (the mouth) first"), 4000)
            return
        if rig.animation(doc) is None:
            self.statusBar().showMessage(tr("Choose or create an animation in the Timeline"), 4000)
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Import Lip-sync"), "", LIPSYNC_FILTER)
        if path:
            self.import_lipsync_path(Path(path), group.id)

    def animation_generate_motion(self) -> None:
        """Key a motion on the selected objects, or on the selected bone if there are none."""
        doc, rig = self.session.document, self.session.rig
        animation = rig.animation(doc)
        if animation is None:
            self.statusBar().showMessage(tr("Choose or create an animation in the Timeline"), 4000)
            return
        ids = [n.id for n in self.session.selection.nodes() if isinstance(n, Element | Group)]
        found = find_bone(doc, rig.selected_bone_id) if rig.selected_bone_id else None
        if not ids and found is None:
            self.statusBar().showMessage(tr("Select an object or a bone first"), 4000)
            return
        names = [doc.get(i).name or i for i in ids] if ids else [found[1].name or found[1].id]
        dialog = MotionDialog(", ".join(names), animation.length, not ids, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.generate_motion(animation.id, ids, None if ids else found[1].id, dialog)
        except (MotionError, MeshError, AnimationError) as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return
        self.timeline_panel.enter_pose_mode()
        if ids:  # entering pose mode deselects, and another motion may go on top
            self.session.selection.set(ids)
        self.statusBar().showMessage(tr("Generated {0}").format(dialog.motion().kind), 4000)

    def generate_motion(
        self, animation_id: str, ids: list[str], bone_id: str | None, dialog: MotionDialog
    ) -> None:
        """One undo step. An object with no mesh gets one on its contour."""
        doc, rig = self.session.document, self.session.rig
        motion = dialog.motion()
        options = {
            "every": dialog.every.value(),
            "add": dialog.add.isChecked(),
            "first": dialog.first.value(),
            "last": dialog.last.value(),
            "locks": rig.keyframe_locks,
        }
        with self.session.history.transaction("Generate motion"):
            if bone_id is not None:
                self.session.execute(
                    generate_bone_motion(doc, animation_id, bone_id, motion, **options)
                )
            for node_id in ids:
                if doc.get(node_id).mesh is None:
                    self.session.execute(contour_mesh(doc, node_id, MOTION_MESH_POINTS))
                self.session.execute(
                    generate_mesh_motion(doc, animation_id, node_id, motion, **options)
                )

    def import_lipsync_path(self, path: Path, group_id: str) -> None:
        doc, rig = self.session.document, self.session.rig
        group = doc.find(group_id)
        try:
            lipsync = read_lipsync(path)
        except LipSyncError as exc:
            QMessageBox.critical(
                self, APP_NAME, tr("Could not import {0}:\n{1}").format(path.name, exc)
            )
            return
        if not isinstance(group, Group):
            return
        dialog = LipSyncDialog(lipsync, group, rig.frame, path.name, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            cmd, count = import_lipsync(
                doc, rig, group_id, lipsync, dialog.mapping(), dialog.start.value()
            )
        except SwitchError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        self.timeline_panel.enter_pose_mode()
        self.statusBar().showMessage(tr("Lip-sync: {0} mouth keys").format(count), 4000)

    def file_export_animation(self) -> None:
        """The Export panel on its Animation tab."""
        self._show_dock(self.export_dock)
        self.export_panel.show_animation()

    def file_export(self) -> None:
        """The Export panel on its Image tab."""
        self._show_dock(self.export_dock)
        self.export_panel.show_image()

    def file_save(self) -> bool:
        if self.session.path is None:
            return self.file_save_as()
        return self._save_to(self.session.path)

    def file_save_as(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(self, tr("Save project"), "", FILE_FILTER)
        if not path:
            return False
        target = Path(path)
        if target.suffix != serializer.FILE_EXTENSION:
            target = target.with_suffix(serializer.FILE_EXTENSION)
        return self._save_to(target)

    def _save_to(self, path: Path) -> bool:
        try:
            self.session.save(path)
        except OSError as exc:
            QMessageBox.critical(
                self, APP_NAME, tr("Could not save {0}:\n{1}").format(path.name, exc)
            )
            return False
        self.statusBar().showMessage(tr("Saved {0}").format(path), 3000)
        self._update_state()
        return True

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.maybe_save():
            QSettings().setValue("window/geometry", self.saveGeometry())
            QSettings().setValue(WINDOW_STATE_KEY, self.saveState())
            # Tool controls also change some preferences (pencil, eraser).
            save_preferences(self.session.settings)
            self.live_server.stop()
            if self.documentation_window is not None:
                self.documentation_window.close()
            event.accept()
        else:
            event.ignore()

    def edit_allow_ai(self) -> None:
        """Let an AI edit this document through ``chareditor-mcp`` (``connect_to_app``)."""
        on = self.acts.allow_ai.isChecked()
        if not on:
            self.live_server.stop()
        else:
            try:
                self.live_server.start()
            except LiveError as exc:
                # The saved choice stays: this window just could not honour it.
                with QSignalBlocker(self.acts.allow_ai):
                    self.acts.allow_ai.setChecked(False)
                self.statusBar().showMessage(str(exc), 6000)
                return
        QSettings().setValue(ALLOW_AI_KEY, on)
        self.statusBar().showMessage(tr("AI connection {0}").format("on" if on else "off"), 3000)

    # --- edit ------------------------------------------------------------

    def _cancel_tool(self) -> None:
        if self.view.tool is not None:
            self.view.tool.cancel()

    def edit_undo(self) -> None:
        self._cancel_tool()
        self.session.history.undo()

    def edit_redo(self) -> None:
        self._cancel_tool()
        self.session.history.redo()

    def edit_copy(self) -> None:
        ids = self.session.selection.ids
        if not ids:
            return
        text = clipboard.copy_nodes(self.session.document, ids)
        self._internal_clipboard = text
        self._paste_count = 0
        mime = QMimeData()
        mime.setData(clipboard.MIME_TYPE, QByteArray(text.encode("utf-8")))
        QGuiApplication.clipboard().setMimeData(mime)

    def edit_cut(self) -> None:
        self.edit_copy()
        self.edit_delete()

    def _clipboard_nodes(self) -> list[Node]:
        mime = QGuiApplication.clipboard().mimeData()
        text = self._internal_clipboard
        if mime is not None and mime.hasFormat(clipboard.MIME_TYPE):
            text = bytes(mime.data(clipboard.MIME_TYPE).data()).decode("utf-8")
        return clipboard.parse_nodes(text)

    def _paste(self, nodes: list[Node], offset: float) -> None:
        layer = self.session.selection.current_layer()
        self.session.execute(clipboard.paste_nodes(layer, nodes, (offset, offset)))
        self.session.selection.set(n.id for n in nodes)

    def edit_paste(self) -> None:
        nodes = self._clipboard_nodes()
        if nodes:
            self._paste_count += 1
            self._paste(nodes, self.session.settings.paste_offset * self._paste_count)

    def edit_paste_in_place(self) -> None:
        """Paste where the objects were copied from (Inkscape's Ctrl+Alt+V)."""
        nodes = self._clipboard_nodes()
        if nodes:
            self._paste(nodes, 0.0)

    def edit_duplicate(self) -> None:
        ids = self.session.selection.ids
        if ids:
            cmd, new_ids = clipboard.duplicate_nodes(self.session.document, ids)
            self.session.execute(cmd)
            self.session.selection.set(new_ids)

    def edit_delete(self) -> None:
        ids = self.session.selection.ids
        if ids:
            self.session.selection.clear()
            self.session.execute(delete_nodes(self.session.document, ids))

    def edit_select_all(self) -> None:
        doc = self.session.document
        everything = geometry.selectable_in_rect(doc, BBox(-1e12, -1e12, 2e12, 2e12))
        self.session.selection.set(everything)

    def edit_deselect(self) -> None:
        self.session.selection.clear()

    # --- object ----------------------------------------------------------

    def object_raise(self) -> None:
        self._z_order(raise_nodes)

    def object_lower(self) -> None:
        self._z_order(lower_nodes)

    def object_to_front(self) -> None:
        self._z_order(nodes_to_front)

    def object_to_back(self) -> None:
        self._z_order(nodes_to_back)

    def object_to_path(self) -> None:
        ids = self.session.selection.ids
        if ids:
            cmd = objects_to_paths(self.session.document, ids)
            if cmd.children:
                self.session.execute(cmd)

    def object_group(self) -> None:
        try:
            cmd, group_id = group_nodes(self.session.document, self.session.selection.ids)
        except StructureError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        self.session.selection.set([group_id])

    def object_switch(self) -> None:
        """Toggle Switch Group on the selected groups (off when all already are)."""
        doc = self.session.document
        groups = [n for i in self.session.selection.ids if isinstance(n := doc.find(i), Group)]
        on = not groups or not all(g.switch for g in groups)
        try:
            cmd = set_switch(doc, self.session.selection.ids, on)
        except SwitchError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        message = tr("Switch group: shows one child") if on else tr("Normal group")
        self.statusBar().showMessage(message, 3000)

    def switch_step(self, step: int) -> None:
        """Show the next / previous child of the selected switch groups (a
        selected child is replaced by the newly shown one)."""
        doc, selection = self.session.document, self.session.selection
        try:
            cmd, choices = step_switch(doc, self.session.rig, selection.ids, step)
        except SwitchError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        ids = []
        for node_id in selection.ids:
            node = doc.find(node_id)
            parent = node.parent if node is not None else None
            ids.append(choices.get(parent.id, node_id) if parent is not None else node_id)
        selection.set(list(dict.fromkeys(ids)))

    def object_ungroup(self) -> None:
        try:
            cmd, ids = ungroup_nodes(self.session.document, self.session.selection.ids)
        except StructureError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        self.session.selection.set(ids)

    def path_boolean(self, op: BooleanOp) -> None:
        try:
            cmd, ids = boolean_nodes(self.session.document, self.session.selection.ids, op)
        except BooleanError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        self.session.selection.set(ids)

    def clip_command(
        self,
        fn: Callable[[Document, list[str], ClipKind], tuple[CompoundCommand, list[str]]],
        kind: ClipKind,
    ) -> None:
        """Run a Clip / Mask command on the selection and select its result."""
        try:
            cmd, ids = fn(self.session.document, self.session.selection.ids, kind)
        except ClipError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        self.session.selection.set(ids)

    def path_command(self, fn: Callable[[Document, list[str]], PathCommandResult]) -> None:
        """Run a Path menu command on the selection and select its result."""
        try:
            result = fn(self.session.document, self.session.selection.ids)
        except PathOpError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        cmd, ids = result if isinstance(result, tuple) else (result, None)
        if not cmd.children:
            self.statusBar().showMessage(tr("{0}: nothing to change").format(cmd.label), 3000)
            return
        self.session.execute(cmd)
        if ids is not None:
            self.session.selection.set([ids] if isinstance(ids, str) else ids)

    def object_rotate_90(self, clockwise: bool) -> None:
        label = "Rotate 90° CW" if clockwise else "Rotate 90° CCW"
        selection_ops.rotate_selection(self.session, 90.0 if clockwise else -90.0, label)

    def object_flip(self, horizontal: bool) -> None:
        selection_ops.flip_selection(self.session, horizontal)

    def layer_add(self) -> None:
        self.layers.add_layer()

    def layer_rename(self) -> None:
        layer = self.session.selection.current_layer()
        name, ok = QInputDialog.getText(
            self, tr("Rename Layer"), tr("Layer name:"), text=layer.name
        )
        if ok and name.strip() and name.strip() != layer.name:
            self.session.execute(rename_node(self.session.document, layer.id, name.strip()))

    def layer_duplicate(self) -> None:
        layer = self.session.selection.current_layer()
        cmd, new_id = duplicate_layer(self.session.document, layer.id)
        self.session.execute(cmd)
        self.session.selection.clear()
        self.session.selection.set_current_layer(new_id)

    def _z_order(self, fn: Callable[[Document, list[str]], CompoundCommand]) -> None:
        ids = self.session.selection.ids
        if ids:
            cmd = fn(self.session.document, ids)
            if cmd.children:
                self.session.execute(cmd)

    # --- view ------------------------------------------------------------

    def view_zoom_in(self) -> None:
        self.view.zoom_by(2.0**0.5)

    def view_zoom_out(self) -> None:
        self.view.zoom_by(2.0**-0.5)

    def view_zoom_100(self) -> None:
        self.view.set_zoom(1.0)

    def view_zoom_fit(self) -> None:
        self.view.fit_document()

    def view_zoom_selection(self) -> None:
        box = selection_ops.selection_bbox(self.session)
        if box is not None:
            self.view.fit_rect(QRectF(box.x, box.y, box.width, box.height))

    def view_zoom_drawing(self) -> None:
        box = geometry.nodes_bbox(list(self.session.document.layers()))
        if box is None:
            self.view.fit_document()
        else:
            self.view.fit_rect(QRectF(box.x, box.y, box.width, box.height))

    def _show_tool_menu(self, items: list[MenuItem]) -> None:
        """Pop up a tool's menu at the pointer."""

        def fill(menu: QMenu, entries: list[MenuItem] | tuple[MenuItem, ...]) -> None:
            for item in entries:
                if not item.label:
                    menu.addSeparator()
                elif item.children:
                    fill(menu.addMenu(item.label), item.children)
                else:
                    action = menu.addAction(item.label)
                    action.setEnabled(item.enabled)
                    if item.checked is not None:
                        action.setCheckable(True)
                        action.setChecked(item.checked)
                    if item.action is not None:
                        action.triggered.connect(lambda _=False, f=item.action: f())

        menu = QMenu(self.view)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        fill(menu, items)
        self.tool_menu = menu  # kept for tests
        menu.popup(QCursor.pos())

    def _show_object_menu(self) -> None:
        """Pop up what can be done with the selected objects, at the pointer."""
        a = self.acts
        menu = QMenu(self.view)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        if self.session.selection.is_empty():
            menu.addActions([a.paste, a.paste_in_place])
            menu.addSeparator()
            menu.addActions([a.select_all, a.zoom_drawing])
        else:
            menu.addActions([a.cut, a.copy, a.paste, a.paste_in_place, a.duplicate, a.delete])
            menu.addSeparator()
            menu.addActions([a.group, a.ungroup])
            menu.addSeparator()
            menu.addActions([a.to_front, a.raise_, a.lower, a.to_back])
            menu.addSeparator()
            menu.addActions([a.flip_h, a.flip_v, a.rotate_cw, a.rotate_ccw])
            menu.addSeparator()
            menu.addAction(a.export_svg)
            paths = menu.addMenu(tr("&Path"))
            paths.addActions([a.object_to_path, a.stroke_to_path])
            paths.addSeparator()
            paths.addActions([a.union, a.difference, a.intersection, a.exclusion])
            paths.addSeparator()
            paths.addActions([a.combine, a.break_apart])
            clipping = menu.addMenu(tr("&Clip and Mask"))
            clipping.addActions([a.set_clip, a.release_clip, a.set_mask, a.release_mask])
            if self.session.document.skeletons:
                menu.addSeparator()
                menu.addActions([a.bind_bone, a.bind_smooth, a.unbind_bone])
            menu.addSeparator()
            menu.addActions([a.zoom_selection, a.deselect])
        self.tool_menu = menu  # kept for tests
        menu.popup(QCursor.pos())

    def _ask_text(self, title: str, label: str, default: str) -> str | None:
        text, ok = QInputDialog.getText(self, title, label, text=default)
        return text if ok else None

    def _zoom_at(self, pos: Point, factor: float) -> None:
        self.view.zoom_by(factor, self.view.mapFromScene(pos.x, pos.y).toPointF())

    def view_center_page(self) -> None:
        self.view.center_page()

    def view_update_toggles(self) -> None:
        self.view.show_grid = self.acts.toggle_grid.isChecked()
        self.session.settings.snap.grid_visible = self.view.show_grid
        for w in self._ruler_widgets:
            w.setVisible(self.acts.toggle_rulers.isChecked())
        self.view.viewport().update()

    def view_update_bars(self) -> None:
        """Apply View ▸ Show/Hide."""
        a = self.acts
        self.commands_bar.setVisible(a.toggle_commands.isChecked())
        self.tool_controls.setVisible(a.toggle_tool_controls.isChecked())
        self.toolbox.setVisible(a.toggle_toolbox.isChecked())
        self.palette_bar.setVisible(a.toggle_palette.isChecked())
        self.statusBar().setVisible(a.toggle_statusbar.isChecked())

    # --- dialogs ---------------------------------------------------------

    def _needed_width(self, dock: QDockWidget) -> int:
        """How wide a panel has to be so that nothing hides behind a horizontal scroll bar."""
        scroll = dock.widget()
        if not isinstance(scroll, QScrollArea) or scroll.widget() is None:
            return 0
        bar = scroll.verticalScrollBar().sizeHint().width()
        return scroll.widget().minimumSizeHint().width() + bar + 4

    def _fit_side_docks(self) -> None:
        """At the first start the panels at the side share one width, which has to fit the widest
        of them: clicking a tab shows another panel without widening the column. Translations
        make some panels wider than the minimum."""
        side = [
            d
            for d in self.findChildren(QDockWidget)
            if d is not self.timeline_dock and not d.isHidden()
        ]
        tabs = {t for d in side for t in (d, *self.tabifiedDockWidgets(d)) if not t.isHidden()}
        width = max((self._needed_width(d) for d in tabs), default=0)
        if side and width > max(d.width() for d in side):
            self.resizeDocks(side[:1], [width], Qt.Orientation.Horizontal)

    def _show_dock(self, dock: QDockWidget) -> None:
        # A new tab makes Qt widen the dock area to fit every tab title; keep
        # the width the user had (the tab bar scrolls instead).
        area = self.dockWidgetArea(dock)  # not the timeline, as wide as the window
        # Tabs in the back keep an old width, so take the widest. Hidden docks do not count.
        shown = [
            d
            for d in self.findChildren(QDockWidget)
            if not d.isHidden() and self.dockWidgetArea(d) == area
        ]
        width = max((d.width() for d in shown), default=0)
        dock.show()
        dock.raise_()
        # Wide enough for what the panel holds, so that nothing hides behind a scroll bar.
        if width:
            width = max(width, self._needed_width(dock))
        if width:
            self.resizeDocks([dock], [width], Qt.Orientation.Horizontal)
        self._update_dock_chrome()

    def _on_gradient_chosen(self) -> None:
        """Show the gradient's line on the canvas, where its stops are edited."""
        if not self.session.rig.pose_mode:
            self.set_tool("gradient")

    def show_fill_stroke(self) -> None:
        self._show_dock(self.fill_stroke_dock)

    def show_objects(self) -> None:
        self._show_dock(self.objects_dock)

    def show_align(self) -> None:
        self._show_dock(self.align_dock)

    def show_transform(self) -> None:
        self._show_dock(self.transform_dock)

    def show_document(self) -> None:
        self._show_dock(self.document_dock)

    # --- skeleton --------------------------------------------------------

    def skeleton_update_mode(self) -> None:
        """Apply Skeleton ▸ Pose Mode / Show Bones."""
        rig = self.session.rig
        rig.set_show_bones(self.acts.show_bones.isChecked())
        pose = self.acts.pose_mode.isChecked()
        if pose != rig.pose_mode:
            self._cancel_tool()
            if pose:
                self.set_tool("pose")
            else:
                rig.set_pose_mode(False)
                if self.view.tool is self.tools["pose"]:
                    self.set_tool("select")
            self.statusBar().showMessage(tr("Pose mode") if pose else tr("Edit mode"), 2000)

    def _sync_skeleton_actions(self) -> None:
        rig = self.session.rig
        for action, value in ((self.acts.pose_mode, rig.pose_mode),
                              (self.acts.show_bones, rig.show_bones),
                              (self.acts.auto_key, rig.auto_key),
                              (self.acts.lock_past, rig.keyframe_locks.past),
                              (self.acts.lock_future, rig.keyframe_locks.future)):  # fmt: skip
            if action.isChecked() != value:
                action.blockSignals(True)
                action.setChecked(value)
                action.blockSignals(False)
        tool = self.view.tool
        if tool is None or self._changing_tool:
            return
        if rig.pose_mode and tool.name not in POSE_MODE_TOOLS:
            # Pose mode entered from elsewhere (timeline, playback): pose with the pose tool.
            self.set_tool("pose")
        elif not rig.pose_mode and tool.name == "pose":
            # Left from elsewhere (a new document, the AI): the pose tool would go on posing.
            self.set_tool("select")

    def animation_update_auto_key(self) -> None:
        self.session.rig.set_auto_key(self.acts.auto_key.isChecked())

    def animation_update_keyframe_locks(self) -> None:
        self.timeline_panel.set_keyframe_locks(
            self.acts.lock_past.isChecked(), self.acts.lock_future.isChecked()
        )

    def show_timeline(self) -> None:
        self.timeline_dock.show()
        self.timeline_dock.raise_()

    def skeleton_bind(self) -> None:
        """Bind the selected objects to the selected bone."""
        bone_id = self.session.rig.selected_bone_id
        if bone_id is None:
            self.statusBar().showMessage(
                tr("Select the objects, then Shift+click a bone with the selector"), 4000
            )
            return
        try:
            cmd = bind_nodes(self.session.document, self.session.selection.ids, bone_id)
        except SkeletonError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        self.statusBar().showMessage(tr("Bound to the bone"), 3000)

    def skeleton_bind_smooth(self) -> None:
        """Let every bone of a skeleton bend the selected objects: the skeleton of the
        selected bone, or the only one."""
        doc = self.session.document
        found = find_bone(doc, self.session.rig.selected_bone_id or "")
        if found is not None:
            skeleton = found[0]
        elif len(doc.skeletons) == 1:
            skeleton = doc.skeletons[0]
        else:
            self.statusBar().showMessage(
                tr("Select the objects, then Shift+click a bone of the skeleton"), 4000
            )
            return
        try:
            cmd = bind_nodes_smooth(doc, self.session.selection.ids, skeleton.id)
        except SkeletonError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self.session.execute(cmd)
        self.statusBar().showMessage(
            tr("Bones of {0} now bend the selection").format(skeleton.name), 3000
        )

    def skeleton_unbind(self) -> None:
        if self.session.selection.ids:
            self.session.execute(unbind_nodes(self.session.document, self.session.selection.ids))

    def show_bones_panel(self) -> None:
        self._show_dock(self.bones_dock)

    def skeleton_reset_pose(self) -> None:
        if any(not s.pose.is_rest() for s in self.session.document.skeletons):
            self.session.execute(reset_pose(self.session.document))

    def show_text_font(self) -> None:
        self._show_dock(self.text_dock)

    def show_preferences(self) -> None:
        self._show_dock(self.preferences_dock)

    def page_fit_to_selection(self) -> None:
        self.document_panel.resize_to_content()

    def _restart(self) -> None:
        """Close, asking about unsaved work as usual, and start again if it did close, with the
        project file open (as saved: the question above has just offered to save it)."""
        if self.close():
            relaunch(self.session.path)

    def help_documentation(self) -> None:
        """The documentation in a window of its own, which can stay open beside this one."""
        if self.documentation_window is None:
            self.documentation_window = DocumentationWindow()
        self.documentation_window.show()
        self.documentation_window.raise_()
        self.documentation_window.activateWindow()

    def help_about(self) -> None:
        QMessageBox.about(
            self,
            tr("About {0}").format(APP_NAME),
            tr("<b>{0}</b><br>Vector character editor with an Inkscape-like interface.").format(
                APP_NAME
            )
            + "<br><br>"
            + tr("Released under the MIT licence. Includes Qt and PySide6 under the GNU LGPL v3."),
        )
