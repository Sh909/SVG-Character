from chareditor.core.animation import SwitchKey
from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.document import Group
from chareditor.core.elements import Rect
from chareditor.ui.main_window import MainWindow
from chareditor.ui.panels.timeline_panel import KeyRef


def make_window(qtbot) -> MainWindow:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    layer = window.session.document.layers()[0]
    mouth = Group(id="mouth", name="Mouth", children=[
        Rect(id="closed", name="Closed", width=10, height=2),
        Rect(id="open", name="Open", width=10, height=8),
    ])  # fmt: skip
    window.session.execute(InsertNode(layer.id, 0, mouth))
    return window


def test_switch_group_menu_shortcut_layers_and_timeline(qtbot):
    window = make_window(qtbot)
    session, doc = window.session, window.session.document
    session.selection.set(["mouth"])
    window.acts.switch_group.trigger()
    assert doc.get("mouth").switch and doc.get("mouth").active == "open"
    sync = window.view.sync
    assert not sync.item_for("closed").isVisible() and sync.item_for("open").isVisible()
    # Layers panel greys the hidden child and offers "Show in Switch".
    layers = window.layers
    assert (
        layers.item("closed").foreground(0).color().name()
        != layers.item("open").foreground(0).color().name()
    )
    menu = layers.context_menu("closed")
    (show,) = [a for a in menu.actions() if a.text() == "Show in Switch"]
    show.trigger()
    assert doc.get("mouth").active == "closed"
    group_menu = layers.context_menu("mouth")
    assert [a.isChecked() for a in group_menu.actions() if a.text() == "Switch Group"] == [True]
    # Alt+. (Next Switch Child) with a child selected selects the shown one.
    session.selection.set(["closed"])
    window.acts.switch_next.trigger()
    assert doc.get("mouth").active == "open" and session.selection.ids == ["open"]
    # In pose mode with an animation the change is keyed and shown in the timeline.
    panel = window.timeline_panel
    panel.new_animation()
    session.rig.set_frame(3, doc)
    assert session.rig.pose_mode
    session.selection.set(["mouth"])  # pose mode: picked in the Layers panel
    window.acts.switch_previous.trigger()
    animation = session.rig.animation(doc)
    assert animation.switch_tracks == {"mouth": (SwitchKey(3, "closed"),)}
    assert doc.get("mouth").active == "open"
    rows = panel.view.rows()
    assert [r.track for r in rows if r.kind == "switch"] == ["mouth"]
    assert panel.view.key_tooltip(KeyRef("switch", "mouth", 3)) == "Frame 3: shows Closed"
    panel.view.repaint()
    # Toggling again turns it back into a normal group.
    session.selection.set(["mouth"])
    window.acts.switch_group.trigger()
    assert not doc.get("mouth").switch


def test_import_lipsync_dialog(qtbot, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QDialog

    from chareditor.ui.lipsync_dialog import KEEP, LipSyncDialog

    window = make_window(qtbot)
    session, doc = window.session, window.session.document
    session.selection.set(["mouth"])
    window.acts.switch_group.trigger()
    window.timeline_panel.new_animation()
    path = tmp_path / "talk.tsv"
    path.write_text("0.00\tclosed\n0.25\tOpen\n0.50\tB\n", encoding="utf-8")
    seen = {}

    def accept(dialog: LipSyncDialog) -> QDialog.DialogCode:
        seen["mapping"] = dialog.mapping()
        seen["texts"] = [c.currentText() for c in dialog.combos]
        dialog.start.setValue(2)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(LipSyncDialog, "exec", accept)
    window.import_lipsync_path(path, "mouth")
    # Mapped by name (case-insensitive); B has no child and keeps the mouth.
    assert seen["mapping"] == {"closed": "closed", "Open": "open", "B": None}
    assert seen["texts"] == ["Closed", "Open", KEEP]
    animation = session.rig.animation(doc)
    fps = animation.fps
    assert animation.switch_tracks["mouth"] == (
        SwitchKey(2, "closed"),
        SwitchKey(2 + round(0.25 * fps), "open"),
    )
