from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QMenu

from chareditor.core.animation import Interpolation
from chareditor.core.commands.animation_cmds import pose_bone, set_key_interpolation
from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.commands.skeleton_cmds import add_skeleton, bind_nodes
from chareditor.core.elements import Rect
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.ui.main_window import MainWindow
from chareditor.ui.panels.timeline_panel import (
    FRAME_WIDTH,
    LABEL_WIDTH,
    ROW_HEIGHT,
    RULER_HEIGHT,
)


def make_window(qtbot) -> MainWindow:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    session = window.session
    doc = session.document
    layer = doc.layers()[0]
    session.execute(InsertNode(layer.id, 0, Rect(id="arm", x=100, y=95, width=50, height=10)))
    session.execute(add_skeleton(doc, Skeleton(id="sk", bones=(
        Bone(id="upper", name="Upper", length=50, bind=BoneTransform(100, 100)),
        Bone(id="lower", name="Lower", parent="upper", length=30, bind=BoneTransform(50, 0)),
    ))))  # fmt: skip
    session.execute(bind_nodes(doc, ["arm"], "upper"))
    return window


def key_pos(frame: int, row: int) -> QPoint:
    return QPoint(
        int(LABEL_WIDTH + frame * FRAME_WIDTH + FRAME_WIDTH / 2),
        int(RULER_HEIGHT + row * ROW_HEIGHT + ROW_HEIGHT / 2),
    )


def test_new_animation_enters_pose_mode_and_keys_follow_frames(qtbot):
    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    assert window.timeline_dock.isVisible()
    assert not panel.key_button.isEnabled()
    panel.new_animation()
    animation = rig.animation(doc)
    assert animation is not None and rig.pose_mode
    assert window.view.tool is window.tools["pose"]
    assert [r.label for r in panel.view.rows()] == ["Upper", "Lower"]
    # Auto-key: posing at frame 0 and frame 10 makes two keys.
    window.session.execute(pose_bone(doc, rig, "upper", BoneTransform(100, 100, 0)))
    panel.frame.setValue(10)
    window.session.execute(pose_bone(doc, rig, "upper", BoneTransform(100, 100, 90)))
    assert rig.animation(doc).bone_tracks["upper"][1].frame == 10
    item = window.view.sync.item_for("arm")
    window.acts.prev_frame.trigger()
    assert rig.frame == 9
    halfway = item.sceneTransform()
    window.acts.next_frame.trigger()
    assert item.sceneTransform() != halfway  # the art follows the animation
    # Length and fps edit the animation; the frame is clamped.
    panel.length.setValue(8)
    assert rig.animation(doc).length == 8
    panel.fps.setValue(24)
    assert rig.animation(doc).fps == 24


def test_manual_keys_with_auto_key_off(qtbot):
    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    panel.new_animation()
    window.acts.auto_key.trigger()
    assert not rig.auto_key and not panel.auto_key.isChecked()
    assert pose_bone(doc, rig, "lower", BoneTransform(50, 0, 30)) is None
    rig.select_bone("upper")
    window.acts.insert_key.trigger()  # K: the selected bone and the pending one
    tracks = rig.animation(doc).bone_tracks
    assert set(tracks) == {"upper", "lower"} and rig.pending == {}


def test_drag_delete_and_interpolation_of_keys(qtbot):
    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    panel.new_animation()
    window.session.execute(pose_bone(doc, rig, "lower", BoneTransform(50, 0, 30)))
    view = panel.view
    qtbot.mousePress(view, Qt.MouseButton.LeftButton, pos=key_pos(0, 1))
    qtbot.mouseMove(view, key_pos(6, 1))
    qtbot.mouseRelease(view, Qt.MouseButton.LeftButton, pos=key_pos(6, 1))
    keys = rig.animation(doc).bone_tracks["lower"]
    assert [k.frame for k in keys] == [6] and rig.frame == 6
    assert rig.selected_bone_id == "lower"
    window.session.execute(
        set_key_interpolation(doc, rig.active_animation_id, "lower", 6, Interpolation.STEP)
    )
    assert rig.animation(doc).bone_tracks["lower"][0].interpolation == Interpolation.STEP
    view.setFocus()
    qtbot.keyClick(view, Qt.Key.Key_Delete)
    assert "lower" not in rig.animation(doc).bone_tracks
    # Undo brings the key back; scrubbing the ruler changes the frame.
    window.session.history.undo()
    assert "lower" in rig.animation(doc).bone_tracks
    qtbot.mouseClick(view, Qt.MouseButton.LeftButton, pos=QPoint(key_pos(3, 0).x(), 5))
    assert rig.frame == 3


def test_playback_loops_and_stops(qtbot):
    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    panel.new_animation()
    panel.fps.setValue(120)
    panel.length.setValue(3)
    panel.toggle_play()
    assert rig.playing and panel.play_button.text() == "Pause"
    qtbot.waitUntil(lambda: rig.frame == 2, timeout=2000)
    qtbot.waitUntil(lambda: rig.frame == 0, timeout=2000)  # loops
    panel.toggle_play()
    panel.loop.setChecked(False)
    rig.set_frame(0, doc)
    panel.toggle_play()
    qtbot.waitUntil(lambda: not rig.playing, timeout=2000)
    assert rig.frame == 2
    window.acts.play.trigger()
    assert rig.playing
    window.acts.play.trigger()
    assert not rig.playing


def test_visibility_keys_and_animation_management(qtbot, monkeypatch):
    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    panel.new_animation()
    panel.key_visibility(False)  # nothing selected
    assert "Select" in panel.message.text()
    window.session.selection.set(["arm"])
    rig.set_frame(4, doc)
    panel.key_visibility(False)
    rows = panel.view.rows()
    assert rows[-1].kind == "visibility" and rows[-1].track == "arm"
    assert not window.view.sync.item_for("arm").isVisible()
    rig.set_frame(2, doc)
    assert window.view.sync.item_for("arm").isVisible()  # before the key: as stored
    rig.set_frame(4, doc)
    assert not window.view.sync.item_for("arm").isVisible()
    panel.duplicate_animation()
    assert len(doc.animations) == 2 and rig.animation(doc).name.endswith("copy")
    monkeypatch.setattr(
        "chareditor.ui.panels.timeline_panel.QInputDialog.getText",
        lambda *a, **k: ("Run", True),
    )
    panel.rename_animation()
    assert rig.animation(doc).name == "Run"
    panel.delete_animation()
    assert len(doc.animations) == 1 and rig.active_animation_id is None
    # Switching to an editing tool leaves pose mode: the art shows at rest.
    window.set_tool("rect")
    assert window.view.sync.item_for("arm").isVisible()


def test_dragging_a_key_over_another_keeps_it_and_shrinking_clamps(qtbot):
    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    panel.new_animation()
    window.session.execute(pose_bone(doc, rig, "lower", BoneTransform(50, 0, 10)))
    rig.set_frame(4, doc)
    window.session.execute(pose_bone(doc, rig, "lower", BoneTransform(50, 0, 40)))
    view = panel.view
    qtbot.mousePress(view, Qt.MouseButton.LeftButton, pos=key_pos(0, 1))
    for frame in (2, 4, 6, 8):
        qtbot.mouseMove(view, key_pos(frame, 1))
    qtbot.mouseRelease(view, Qt.MouseButton.LeftButton, pos=key_pos(8, 1))
    keys = rig.animation(doc).bone_tracks["lower"]
    assert [k.frame for k in keys] == [4, 8]
    window.session.history.undo()  # one step
    assert [k.frame for k in rig.animation(doc).bone_tracks["lower"]] == [0, 4]
    rig.set_frame(20, doc)
    panel.length.setValue(10)
    assert rig.frame == 9 and panel.frame.value() == 9


def test_new_keys_are_smooth_and_tcb_dialog(qtbot, monkeypatch):
    from PySide6.QtWidgets import QDialog

    from chareditor.ui.panels.timeline_panel import KeyRef, TcbDialog

    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    panel.new_animation()
    window.session.execute(pose_bone(doc, rig, "lower", BoneTransform(50, 0, 30)))
    (key,) = rig.animation(doc).bone_tracks["lower"]
    assert key.interpolation == Interpolation.CLAMPED
    panel.view.repaint()  # draws the smooth key shape

    def accept(dialog: TcbDialog) -> QDialog.DialogCode:
        for box, value in zip(dialog.boxes, (0.5, 0.0, -0.5), strict=True):
            box.setValue(value)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(TcbDialog, "exec", accept)
    panel.view.edit_tcb(KeyRef("bone", "lower", 0))
    (key,) = rig.animation(doc).bone_tracks["lower"]
    assert (key.interpolation, key.tension, key.bias) == (Interpolation.TCB, 0.5, -0.5)
    panel.view.repaint()


def test_property_keys_rows_menu_and_panel(qtbot):
    from chareditor.core.animation import PropertyKey
    from chareditor.core.selection_style import set_selection_style
    from chareditor.ui.panels.timeline_panel import KeyRef

    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    panel.new_animation()
    window.session.selection.set(["arm"])
    set_selection_style(window.session, opacity=0.4)
    rig.set_frame(6, doc)
    set_selection_style(window.session, opacity=1.0)
    animation = rig.animation(doc)
    assert [k.frame for k in animation.opacity_tracks["arm"]] == [0, 6]
    assert doc.get("arm").style.opacity == 1.0  # keyed, art unchanged
    rows = [r for r in panel.view.rows() if r.kind == "opacity"]
    assert [r.track for r in rows] == ["arm"] and "opacity" in rows[0].label
    # The properties panel shows the animated value at the current frame.
    rig.set_frame(0, doc)
    assert window.properties.opacity.value() == 40
    # The key menu changes the interpolation of property keys too.
    panel.view._context_menu(KeyRef("opacity", "arm", 0), panel.view.mapToGlobal(key_pos(0, 2)))
    menu = panel.view.findChildren(QMenu)[-1]
    (step,) = [a for a in menu.actions() if a.text() == "Step (hold)"]
    step.trigger()
    assert rig.animation(doc).opacity_tracks["arm"][0] == PropertyKey(0, 0.4, Interpolation.STEP)
    menu.close()
    panel.view.repaint()


def ruler_pos(frame: int) -> QPoint:
    return QPoint(int(LABEL_WIDTH + frame * FRAME_WIDTH + FRAME_WIDTH / 2), 5)


def test_keyframes_locks_drag_menu_and_jumps(qtbot, monkeypatch):
    from PySide6.QtCore import QSettings

    from chareditor.core.animation import Keyframe

    window = make_window(qtbot)
    panel, rig, doc = window.timeline_panel, window.session.rig, window.session.document
    session = window.session
    assert rig.keyframe_locks.past and rig.keyframe_locks.future
    assert window.acts.lock_past.isChecked() and panel.lock_future.isChecked()
    panel.new_animation()
    session.execute(pose_bone(doc, rig, "upper", BoneTransform(100, 100, 0)))
    rig.set_frame(20, doc)
    session.execute(pose_bone(doc, rig, "upper", BoneTransform(100, 100, 40)))
    for frame in (5, 15):
        rig.set_frame(frame, doc)
        window.acts.add_keyframe.trigger()
    panel.add_keyframe()  # already one there
    assert "already" in panel.message.text()
    assert [k.frame for k in rig.animation(doc).keyframes] == [5, 15]
    # Posing between the keyframes keys them too, so they keep their pose.
    before = [rig.animation(doc).bone_offset_at("upper", f) for f in (5, 15)]
    rig.set_frame(10, doc)
    session.execute(pose_bone(doc, rig, "upper", BoneTransform(100, 100, 90)))
    track = rig.animation(doc).bone_tracks["upper"]
    assert [k.frame for k in track] == [0, 5, 10, 15, 20]
    assert [track[1].offset, track[3].offset] == before
    # Jumps: ] and [ go to the next / previous keyframe.
    window.acts.next_keyframe.trigger()
    assert rig.frame == 15
    window.acts.prev_keyframe.trigger()
    window.acts.prev_keyframe.trigger()
    assert rig.frame == 5
    # Dragging the last keyframe (15) to 18 retimes [5, 15] → [5, 18] and shifts the rest.
    view = panel.view
    qtbot.mousePress(view, Qt.MouseButton.LeftButton, pos=ruler_pos(15))
    qtbot.mouseMove(view, ruler_pos(18))
    qtbot.mouseRelease(view, Qt.MouseButton.LeftButton, pos=ruler_pos(18))
    animation = rig.animation(doc)
    assert [k.frame for k in animation.keyframes] == [5, 18]
    assert [k.frame for k in animation.bone_tracks["upper"]] == [0, 5, 12, 18, 23]
    assert view.keyframe_tooltip(18) == "Keyframe 18"
    window.session.history.undo()
    assert [k.frame for k in rig.animation(doc).keyframes] == [5, 15]  # one undo step
    # Renaming (double click) and the menu.
    monkeypatch.setattr(
        "chareditor.ui.panels.timeline_panel.QInputDialog.getText",
        lambda *a, **k: ("contact", True),
    )
    qtbot.mouseDClick(view, Qt.MouseButton.LeftButton, pos=ruler_pos(5))
    assert rig.animation(doc).keyframe_at(5) == Keyframe(5, "contact")
    view._keyframe_menu(5, 5, view.mapToGlobal(ruler_pos(5)))
    menu = view.findChildren(QMenu)[-1]
    (active,) = [a for a in menu.actions() if a.text() == "Active"]
    active.trigger()
    assert not rig.animation(doc).keyframe_at(5).active
    menu.close()
    monkeypatch.setattr(
        "chareditor.ui.panels.timeline_panel.QInputDialog.getInt", lambda *a, **k: (15, True)
    )
    view.duplicate_keyframe(5)
    assert "already" in panel.message.text()
    view._keyframe_menu(None, 8, view.mapToGlobal(ruler_pos(8)))
    menu = view.findChildren(QMenu)[-1]
    menu.actions()[0].trigger()  # "Add Keyframe at 8"
    assert rig.animation(doc).keyframe_at(8) is not None
    menu.close()
    view.repaint()
    # The locks are remembered.
    window.acts.lock_past.trigger()
    assert not rig.keyframe_locks.past and not panel.lock_past.isChecked()
    assert QSettings().value("animation/keyframe_lock_past") in (False, "false")
