"""Application actions, their shortcuts and menus, following Inkscape's layout.

Inkscape entries that are not implemented yet are created disabled so that the
menus and the commands bar look familiar; they get enabled as features land.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QMainWindow, QMenu, QMenuBar

from chareditor.core.commands.clip_cmds import release_clip_nodes, set_clip_nodes
from chareditor.core.commands.path_cmds import (
    break_apart_nodes,
    combine_nodes,
    cut_path_nodes,
    division_nodes,
    reverse_paths,
    simplify_nodes,
    stroke_to_path_nodes,
)
from chareditor.core.geometry.boolean import BooleanOp
from chareditor.core.i18n import N_, tr
from chareditor.ui.icons import icon

if TYPE_CHECKING:
    from chareditor.ui.main_window import MainWindow

Shortcut = str | QKeySequence.StandardKey | list[str]
NOT_AVAILABLE = N_("Not available yet")


@dataclass
class Actions:
    # File
    new: QAction
    open: QAction
    save: QAction
    save_as: QAction
    import_svg: QAction
    export_svg: QAction
    export_animation: QAction
    document_properties: QAction
    resize_page: QAction
    quit: QAction
    # Edit
    undo: QAction
    redo: QAction
    cut: QAction
    copy: QAction
    paste: QAction
    paste_in_place: QAction
    duplicate: QAction
    delete: QAction
    select_all: QAction
    deselect: QAction
    preferences: QAction
    allow_ai: QAction
    # View
    zoom_in: QAction
    zoom_out: QAction
    zoom_100: QAction
    zoom_selection: QAction
    zoom_drawing: QAction
    zoom_fit: QAction
    zoom_center_page: QAction
    toggle_grid: QAction
    toggle_rulers: QAction
    toggle_commands: QAction
    toggle_tool_controls: QAction
    toggle_toolbox: QAction
    toggle_palette: QAction
    toggle_statusbar: QAction
    # Layer
    add_layer: QAction
    rename_layer: QAction
    duplicate_layer: QAction
    # Object
    fill_stroke: QAction
    objects: QAction
    text_font: QAction
    set_clip: QAction
    # Skeleton
    pose_mode: QAction
    show_bones: QAction
    reset_pose: QAction
    bind_bone: QAction
    bind_smooth: QAction
    unbind_bone: QAction
    bones_panel: QAction
    # Animation
    play: QAction
    prev_frame: QAction
    next_frame: QAction
    insert_key: QAction
    import_lipsync: QAction
    generate_motion: QAction
    auto_key: QAction
    add_keyframe: QAction
    prev_keyframe: QAction
    next_keyframe: QAction
    lock_past: QAction
    lock_future: QAction
    timeline: QAction
    release_clip: QAction
    set_mask: QAction
    release_mask: QAction
    transform: QAction
    align: QAction
    group: QAction
    ungroup: QAction
    switch_group: QAction
    switch_next: QAction
    switch_previous: QAction
    to_front: QAction
    raise_: QAction
    lower: QAction
    to_back: QAction
    rotate_cw: QAction
    rotate_ccw: QAction
    flip_h: QAction
    flip_v: QAction
    # Path
    object_to_path: QAction
    union: QAction
    difference: QAction
    intersection: QAction
    exclusion: QAction
    stroke_to_path: QAction
    division: QAction
    cut_path: QAction
    combine: QAction
    break_apart: QAction
    simplify: QAction
    reverse: QAction
    # Snapping
    snap_enabled: QAction
    snap_grid: QAction
    snap_nodes: QAction
    snap_edges: QAction
    snap_bbox: QAction
    snap_page: QAction
    # Help
    documentation: QAction
    about: QAction


def _shortcuts(action: QAction, shortcut: Shortcut | None) -> None:
    if isinstance(shortcut, list):
        action.setShortcuts([QKeySequence(s) for s in shortcut])
    elif isinstance(shortcut, QKeySequence.StandardKey):
        action.setShortcuts(shortcut)
    elif shortcut:
        action.setShortcut(QKeySequence(shortcut))


def _action(
    window: QMainWindow,
    text: str,
    slot: Callable[[], object],
    shortcut: Shortcut | None = None,
    checkable: bool = False,
    icon_name: str = "",
) -> QAction:
    action = QAction(icon(icon_name), text, window) if icon_name else QAction(text, window)
    _shortcuts(action, shortcut)
    action.setCheckable(checkable)
    if checkable:
        action.toggled.connect(lambda _checked: slot())
    else:
        action.triggered.connect(lambda _checked=False: slot())
    window.addAction(action)
    return action


def _todo(window: QMainWindow, text: str, shortcut: str = "", icon_name: str = "") -> QAction:
    """Disabled placeholder for an Inkscape entry that is not implemented yet."""
    action = QAction(icon(icon_name), text, window) if icon_name else QAction(text, window)
    if shortcut:
        action.setShortcut(QKeySequence(shortcut))
    action.setEnabled(False)
    plain = text.replace("&", "").rstrip("…")
    action.setToolTip(f"{plain} — {NOT_AVAILABLE.lower()}")
    action.setStatusTip(NOT_AVAILABLE)
    return action


def create_actions(w: MainWindow) -> Actions:
    """Build actions bound to the slots of the main window ``w``."""
    std = QKeySequence.StandardKey
    return Actions(
        new=_action(w, tr("&New"), w.file_new, std.New, icon_name="doc-new"),
        open=_action(w, tr("&Open…"), w.file_open, std.Open, icon_name="doc-open"),
        save=_action(w, tr("&Save"), w.file_save, std.Save, icon_name="doc-save"),
        save_as=_action(w, tr("Save &As…"), w.file_save_as, "Ctrl+Shift+S"),
        import_svg=_action(w, tr("&Import…"), w.file_import_svg, "Ctrl+I", icon_name="doc-import"),
        export_animation=_action(
            w, tr("Export &Animation…"), w.file_export_animation, "Ctrl+Shift+X"
        ),
        export_svg=_action(
            w, tr("&Export…"), w.file_export, "Ctrl+Shift+E", icon_name="doc-export"
        ),
        document_properties=_action(
            w,
            tr("&Document Properties…"),
            w.show_document,
            "Ctrl+Shift+D",
            icon_name="dlg-document",
        ),
        resize_page=_action(
            w, tr("Resi&ze Page to Selection"), w.page_fit_to_selection, "Ctrl+Shift+R"
        ),
        quit=_action(w, tr("&Quit"), w.close, "Ctrl+Q"),
        undo=_action(w, tr("&Undo"), w.edit_undo, "Ctrl+Z", icon_name="undo"),
        redo=_action(w, tr("&Redo"), w.edit_redo, ["Ctrl+Shift+Z", "Ctrl+Y"], icon_name="redo"),
        cut=_action(w, tr("Cu&t"), w.edit_cut, std.Cut, icon_name="cut"),
        copy=_action(w, tr("&Copy"), w.edit_copy, std.Copy, icon_name="copy"),
        paste=_action(w, tr("&Paste"), w.edit_paste, std.Paste, icon_name="paste"),
        paste_in_place=_action(w, tr("Paste &In Place"), w.edit_paste_in_place, "Ctrl+Alt+V"),
        duplicate=_action(w, tr("D&uplicate"), w.edit_duplicate, "Ctrl+D", icon_name="duplicate"),
        delete=_action(w, tr("&Delete"), w.edit_delete, ["Delete", "Backspace"]),
        select_all=_action(w, tr("Select &All"), w.edit_select_all, "Ctrl+A"),
        deselect=_action(w, tr("D&eselect"), w.edit_deselect),
        preferences=_action(
            w, tr("P&references…"), w.show_preferences, "Ctrl+Shift+P", icon_name="dlg-preferences"
        ),
        allow_ai=_action(w, tr("Allow AI &Connection"), w.edit_allow_ai, checkable=True),
        zoom_in=_action(w, tr("Zoom &In"), w.view_zoom_in, ["+", "=", "Ctrl+="]),
        zoom_out=_action(w, tr("Zoom &Out"), w.view_zoom_out, ["-", "_"]),
        zoom_100=_action(w, tr("Zoom &1:1"), w.view_zoom_100, ["1", "Ctrl+1"]),
        zoom_selection=_action(
            w, tr("Zoom &Selection"), w.view_zoom_selection, "3", icon_name="zoom-selection"
        ),
        zoom_drawing=_action(
            w, tr("Zoom &Drawing"), w.view_zoom_drawing, "4", icon_name="zoom-drawing"
        ),
        zoom_fit=_action(
            w, tr("Zoom &Page"), w.view_zoom_fit, ["5", "Ctrl+0"], icon_name="zoom-page"
        ),
        zoom_center_page=_action(
            w, tr("&Center Page"), w.view_center_page, "Ctrl+4", icon_name="zoom-center-page"
        ),
        toggle_grid=_action(w, tr("Page &Grid"), w.view_update_toggles, "#", checkable=True),
        toggle_rulers=_action(w, tr("&Rulers"), w.view_update_toggles, "Ctrl+R", checkable=True),
        toggle_commands=_action(w, tr("&Commands Bar"), w.view_update_bars, checkable=True),
        toggle_tool_controls=_action(
            w, tr("&Tool Controls Bar"), w.view_update_bars, checkable=True
        ),
        toggle_toolbox=_action(w, tr("Tool&box"), w.view_update_bars, checkable=True),
        toggle_palette=_action(w, tr("&Palette"), w.view_update_bars, checkable=True),
        toggle_statusbar=_action(w, tr("&Statusbar"), w.view_update_bars, checkable=True),
        add_layer=_action(w, tr("&Add Layer"), w.layer_add, "Ctrl+Shift+N"),
        rename_layer=_action(w, tr("&Rename Layer…"), w.layer_rename),
        duplicate_layer=_action(w, tr("D&uplicate Current Layer"), w.layer_duplicate),
        fill_stroke=_action(
            w,
            tr("&Fill and Stroke…"),
            w.show_fill_stroke,
            "Ctrl+Shift+F",
            icon_name="dlg-fill-stroke",
        ),
        objects=_action(
            w, tr("Layers and Ob&jects…"), w.show_objects, "Ctrl+Shift+L", icon_name="dlg-objects"
        ),
        pose_mode=_action(w, tr("&Pose Mode"), w.skeleton_update_mode, "Ctrl+Tab", checkable=True),
        show_bones=_action(
            w, tr("Show &Bones"), w.skeleton_update_mode, "Ctrl+Shift+H", checkable=True
        ),
        reset_pose=_action(w, tr("&Reset to Bind Pose"), w.skeleton_reset_pose),
        bind_bone=_action(w, tr("B&ind to Bone"), w.skeleton_bind, "Ctrl+P"),
        bind_smooth=_action(
            w, tr("Bind S&mooth to Skeleton"), w.skeleton_bind_smooth, "Ctrl+Alt+P"
        ),
        unbind_bone=_action(w, tr("&Unbind from Bone"), w.skeleton_unbind),
        bones_panel=_action(w, tr("Bo&nes…"), w.show_bones_panel, "Ctrl+Shift+J"),
        play=_action(w, tr("&Play / Pause"), lambda: w.timeline_panel.toggle_play(), "Space"),
        prev_frame=_action(
            w, tr("P&revious Frame"), lambda: w.timeline_panel.step(-1), "Ctrl+Left"
        ),
        next_frame=_action(w, tr("&Next Frame"), lambda: w.timeline_panel.step(1), "Ctrl+Right"),
        insert_key=_action(w, tr("Insert &Key"), lambda: w.timeline_panel.key(), "K"),
        import_lipsync=_action(w, tr("Import &Lip-sync…"), w.animation_import_lipsync),
        generate_motion=_action(w, tr("&Generate Motion…"), w.animation_generate_motion),
        auto_key=_action(w, tr("&Auto-Key"), w.animation_update_auto_key, checkable=True),
        add_keyframe=_action(w, tr("Add Key&frame"), lambda: w.timeline_panel.add_keyframe()),
        prev_keyframe=_action(
            w, tr("Previous Keyframe"), lambda: w.timeline_panel.jump_keyframe(-1), "Left"
        ),
        next_keyframe=_action(
            w, tr("Next Keyframe"), lambda: w.timeline_panel.jump_keyframe(1), "Right"
        ),
        lock_past=_action(
            w, tr("Lock &Past Keyframe"), w.animation_update_keyframe_locks, checkable=True
        ),
        lock_future=_action(
            w, tr("Lock F&uture Keyframe"), w.animation_update_keyframe_locks, checkable=True
        ),
        timeline=_action(w, tr("&Timeline…"), w.show_timeline, "Ctrl+Alt+T"),
        set_clip=_action(w, tr("&Set Clip"), lambda: w.clip_command(set_clip_nodes, "clip")),
        release_clip=_action(
            w, tr("&Release Clip"), lambda: w.clip_command(release_clip_nodes, "clip")
        ),
        set_mask=_action(w, tr("&Set Mask"), lambda: w.clip_command(set_clip_nodes, "mask")),
        release_mask=_action(
            w, tr("&Release Mask"), lambda: w.clip_command(release_clip_nodes, "mask")
        ),
        text_font=_action(
            w, tr("&Text and Font…"), w.show_text_font, "Ctrl+Shift+T", icon_name="dlg-text"
        ),
        transform=_action(
            w, tr("Transfor&m…"), w.show_transform, "Ctrl+Shift+M", icon_name="dlg-transform"
        ),
        align=_action(
            w, tr("&Align and Distribute…"), w.show_align, "Ctrl+Shift+A", icon_name="dlg-align"
        ),
        group=_action(w, tr("&Group"), w.object_group, ["Ctrl+G"], icon_name="group"),
        ungroup=_action(
            w, tr("&Ungroup"), w.object_ungroup, ["Ctrl+Shift+G", "Ctrl+U"], icon_name="ungroup"
        ),
        switch_group=_action(w, tr("S&witch Group"), w.object_switch),
        switch_next=_action(w, tr("&Next Switch Child"), lambda: w.switch_step(1), "Alt+."),
        switch_previous=_action(
            w, tr("Pre&vious Switch Child"), lambda: w.switch_step(-1), "Alt+,"
        ),
        to_front=_action(w, tr("Raise to &Top"), w.object_to_front, "Home", icon_name="raise-top"),
        raise_=_action(w, tr("&Raise"), w.object_raise, "PgUp", icon_name="raise"),
        lower=_action(w, tr("&Lower"), w.object_lower, "PgDown", icon_name="lower"),
        to_back=_action(
            w, tr("Lower to &Bottom"), w.object_to_back, "End", icon_name="lower-bottom"
        ),
        rotate_cw=_action(
            w,
            tr("Rotate 90° &CW"),
            lambda: w.object_rotate_90(True),
            "Ctrl+]",
            icon_name="rotate-cw",
        ),
        rotate_ccw=_action(
            w,
            tr("Rotate 90° CC&W"),
            lambda: w.object_rotate_90(False),
            "Ctrl+[",
            icon_name="rotate-ccw",
        ),
        flip_h=_action(
            w, tr("Flip &Horizontal"), lambda: w.object_flip(True), "H", icon_name="flip-h"
        ),
        flip_v=_action(
            w, tr("Flip &Vertical"), lambda: w.object_flip(False), "V", icon_name="flip-v"
        ),
        object_to_path=_action(w, tr("Object to &Path"), w.object_to_path, "Ctrl+Shift+C"),
        union=_action(w, tr("&Union"), lambda: w.path_boolean(BooleanOp.UNION), "Ctrl++"),
        difference=_action(
            w, tr("&Difference"), lambda: w.path_boolean(BooleanOp.DIFFERENCE), "Ctrl+-"
        ),
        intersection=_action(
            w, tr("&Intersection"), lambda: w.path_boolean(BooleanOp.INTERSECTION), "Ctrl+*"
        ),
        exclusion=_action(
            w, tr("E&xclusion"), lambda: w.path_boolean(BooleanOp.EXCLUSION), "Ctrl+^"
        ),
        stroke_to_path=_action(
            w, tr("&Stroke to Path"), lambda: w.path_command(stroke_to_path_nodes), "Ctrl+Alt+C"
        ),
        division=_action(w, tr("Di&vision"), lambda: w.path_command(division_nodes), "Ctrl+/"),
        cut_path=_action(w, tr("Cut &Path"), lambda: w.path_command(cut_path_nodes), "Ctrl+Alt+/"),
        combine=_action(w, tr("&Combine"), lambda: w.path_command(combine_nodes), "Ctrl+K"),
        break_apart=_action(
            w, tr("Break &Apart"), lambda: w.path_command(break_apart_nodes), "Ctrl+Shift+K"
        ),
        simplify=_action(
            w,
            tr("Si&mplify"),
            lambda: w.path_command(
                lambda doc, ids: simplify_nodes(doc, ids, w.session.settings.simplify_threshold)
            ),
            "Ctrl+L",
        ),
        reverse=_action(w, tr("&Reverse"), lambda: w.path_command(reverse_paths)),
        snap_enabled=_action(
            w, tr("&Enable Snapping"), w.view_update_snapping, "%", checkable=True
        ),
        snap_grid=_action(w, tr("&Grid"), w.view_update_snapping, checkable=True),
        snap_nodes=_action(w, tr("&Nodes"), w.view_update_snapping, checkable=True),
        snap_edges=_action(w, tr("Object &Edges"), w.view_update_snapping, checkable=True),
        snap_bbox=_action(w, tr("&Bounding Boxes"), w.view_update_snapping, checkable=True),
        snap_page=_action(w, tr("&Page"), w.view_update_snapping, checkable=True),
        documentation=_action(w, tr("&Documentation"), w.help_documentation),
        about=_action(w, tr("&About"), w.help_about),
    )


def _fill(menu: QMenu, items: Sequence[QAction | QMenu | None]) -> None:
    for item in items:
        if item is None:
            menu.addSeparator()
        elif isinstance(item, QMenu):
            menu.addMenu(item)
        else:
            menu.addAction(item)


def _submenu(parent: QMenuBar | QMenu, title: str, items: Sequence[QAction | None]) -> QMenu:
    menu = QMenu(title, parent)
    _fill(menu, items)
    return menu


def build_menus(menubar: QMenuBar, a: Actions, window: QMainWindow) -> None:
    """Inkscape's menu bar trimmed to the app's scope: File, Edit, View, Layer,
    Object, Path, Text, Help."""
    m = menubar
    _fill(m.addMenu(tr("&File")), [
        a.new, a.open, None, a.save, a.save_as, None,
        a.import_svg, a.export_svg, a.export_animation, None,
        a.document_properties, None, a.quit,
    ])  # fmt: skip
    _fill(m.addMenu(tr("&Edit")), [
        a.undo, a.redo, None, a.cut, a.copy, a.paste, a.paste_in_place, None, a.duplicate,
        a.delete, None,
        a.select_all, a.deselect, None, a.resize_page, None, a.preferences, a.allow_ai,
    ])  # fmt: skip
    zoom = _submenu(m, tr("&Zoom"), [
        a.zoom_in, a.zoom_out, None, a.zoom_100, a.zoom_selection, a.zoom_drawing, a.zoom_fit,
        None, a.zoom_center_page,
    ])  # fmt: skip
    show_hide = _submenu(m, tr("Sh&ow/Hide"), [
        a.toggle_commands, a.toggle_tool_controls, a.toggle_toolbox, a.toggle_rulers,
        a.toggle_palette, a.toggle_statusbar,
    ])  # fmt: skip
    snapping = _submenu(m, tr("S&napping"), [
        a.snap_enabled, None, a.snap_grid, a.snap_nodes, a.snap_edges, a.snap_bbox, a.snap_page,
    ])  # fmt: skip
    _fill(m.addMenu(tr("&View")), [zoom, None, show_hide, None, a.toggle_grid, snapping])
    _fill(m.addMenu(tr("&Layer")), [
        a.objects, None, a.add_layer, a.rename_layer, a.duplicate_layer,
    ])  # fmt: skip
    _fill(m.addMenu(tr("&Object")), [
        a.objects, None, a.fill_stroke, a.text_font, a.transform, a.align, None,
        a.group, a.ungroup, None,
        a.switch_group, a.switch_next, a.switch_previous, None,
        _submenu(m, tr("Cli&p"), [a.set_clip, a.release_clip]),
        _submenu(m, tr("Mas&k"), [a.set_mask, a.release_mask]),
        None, a.to_front, a.raise_, a.lower, a.to_back, None,
        a.rotate_cw, a.rotate_ccw, a.flip_h, a.flip_v,
    ])  # fmt: skip
    _fill(m.addMenu(tr("&Path")), [
        a.object_to_path, a.stroke_to_path, None,
        a.union, a.difference, a.intersection, a.exclusion, a.division, a.cut_path, None,
        a.combine, a.break_apart, None,
        a.simplify, a.reverse,
    ])  # fmt: skip
    _fill(m.addMenu(tr("&Text")), [a.text_font])
    _fill(m.addMenu(tr("&Skeleton")), [
        a.pose_mode, a.show_bones, None, a.bind_bone, a.bind_smooth, a.unbind_bone, None,
        a.reset_pose, None, a.bones_panel,
    ])  # fmt: skip
    _fill(m.addMenu(tr("&Animation")), [
        a.play, a.prev_frame, a.next_frame, None, a.insert_key, a.auto_key, None,
        a.add_keyframe, a.prev_keyframe, a.next_keyframe, a.lock_past, a.lock_future, None,
        a.generate_motion, a.import_lipsync, None, a.timeline,
    ])  # fmt: skip
    _fill(m.addMenu(tr("&Help")), [a.documentation, None, a.about])
