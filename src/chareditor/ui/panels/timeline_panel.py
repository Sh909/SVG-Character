"""Timeline panel (docked at the bottom): animations, playback and keys.

- Top bar: animation selector (new, duplicate, rename, delete), frame rate,
  length, loop, auto-key, key (K), play / pause and frame navigation.
- Below, ``TimelineView``: a frame ruler and one row per bone (of the visible
  skeletons) and per visibility track, with keys as diamonds. Click a frame
  to go there (drag to scrub); drag a key to move it in time; right click a
  key to change its interpolation (and TCB parameters) or delete it; Delete
  removes the selected key. "Show" / "Hide" key the visibility of the selected objects.
  Animated opacity / fill / stroke (◐) and switch groups (⇄; the key tooltip
  names the child) get rows too.
- Keyframes (Synfig) are triangles on the ruler with a line across the rows
  (grey when inactive). Drag one to retime the keys around it, double click
  to rename it, right click for the rest; right click the ruler to add one.
  "Lock ◀" / "Lock ▶" keep what the previous / next keyframe shows while
  keying between them (saved with ``QSettings``).

Choosing an animation or playing enters pose mode. Like the other panels it
is a view: every change is a command.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from PySide6.QtCore import QEvent, QPointF, QRectF, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QHelpEvent,
    QKeyEvent,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QToolButton,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.animation import (
    INTERPOLATED_KINDS,
    PROPERTY_KINDS,
    Animation,
    BoneKey,
    Interpolation,
    KeyframeLocks,
    PropertyKey,
)
from chareditor.core.commands.animation_cmds import (
    AnimationError,
    add_animation,
    add_keyframe,
    delete_key,
    duplicate_keyframe,
    key_bones,
    remove_animation,
    remove_keyframe,
    replace_animation,
    set_key_interpolation,
    set_key_tcb,
    set_keyframe,
    set_visibility_key,
    update_animation,
)
from chareditor.core.commands.base import Command
from chareditor.core.document import Document
from chareditor.core.i18n import N_, tr, without_mnemonic
from chareditor.core.ids import new_id
from chareditor.core.session import Session
from chareditor.ui import theme

LABEL_WIDTH = 130
FRAME_WIDTH = 16
RULER_HEIGHT = 20
ROW_HEIGHT = 18
MIN_VISIBLE_ROWS = 2  # the user can make the panel as tall as they like
DRAG_KEY = "timeline-drag"
LOCK_PAST_SETTING = "animation/keyframe_lock_past"
LOCK_FUTURE_SETTING = "animation/keyframe_lock_future"


@dataclass(frozen=True, slots=True)
class Row:
    kind: str  # a track kind (``animation.TRACK_FIELDS``)
    track: str  # bone or node id
    label: str


@dataclass(frozen=True, slots=True)
class KeyRef:
    kind: str
    track: str
    frame: int


# What a row of an animated property says it animates.
ROW_KINDS = (N_("opacity"), N_("fill"), N_("stroke"))


class TimelineView(QWidget):
    """Frame ruler and key rows of the active animation."""

    def __init__(self, panel: TimelinePanel) -> None:
        super().__init__()
        self.panel = panel
        self.selected: KeyRef | None = None
        self.selected_keyframe: int | None = None
        self._drag: KeyRef | None = None
        self._drag_keyframe: int | None = None
        # The animation when the key drag started: every move starts from it,
        # so keys passed over on the way are not replaced.
        self._drag_origin: Animation | None = None
        self._scrubbing = False
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setMouseTracking(False)

    @property
    def session(self) -> Session:
        return self.panel.session

    def rows(self) -> list[Row]:
        doc = self.session.document
        rows: list[Row] = []
        for skeleton in doc.skeletons:
            if not skeleton.visible:
                continue
            # Depth first, parents before children (as in the Bones panel).
            stack = list(reversed(skeleton.children(None)))
            while stack:
                bone = stack.pop()
                rows.append(Row("bone", bone.id, bone.name or bone.id))
                stack += reversed(skeleton.children(bone.id))
        animation = self.session.rig.animation(doc)
        if animation is not None:
            for kind in PROPERTY_KINDS:
                for node_id in animation.tracks(kind):
                    node = doc.find(node_id)
                    name = (node.name or node.id) if node is not None else node_id
                    rows.append(Row(kind, node_id, f"◐ {name} · {tr(kind)}"))
            for node_id in animation.visibility_tracks:
                node = doc.find(node_id)
                name = (node.name or node.id) if node is not None else node_id
                rows.append(Row("visibility", node_id, f"👁 {name}"))
            for node_id in animation.mesh_tracks:
                node = doc.find(node_id)
                name = (node.name or node.id) if node is not None else node_id
                rows.append(Row("mesh", node_id, tr("▦ {0} · mesh").format(name)))
            for group_id in animation.switch_tracks:
                node = doc.find(group_id)
                name = (node.name or node.id) if node is not None else group_id
                rows.append(Row("switch", group_id, f"⇄ {name}"))
        return rows

    def sizeHint(self) -> QSize:
        animation = self.session.rig.animation(self.session.document)
        length = animation.length if animation is not None else 24
        return QSize(LABEL_WIDTH + (length + 1) * FRAME_WIDTH,
                     RULER_HEIGHT + max(len(self.rows()), 1) * ROW_HEIGHT)  # fmt: skip

    def refresh(self) -> None:
        self.setMinimumSize(self.sizeHint())
        self.update()

    # --- geometry ---------------------------------------------------------------------

    @staticmethod
    def frame_x(frame: int) -> float:
        return LABEL_WIDTH + frame * FRAME_WIDTH + FRAME_WIDTH / 2

    @staticmethod
    def frame_at(x: float) -> int:
        return max(0, int((x - LABEL_WIDTH) // FRAME_WIDTH))

    def row_at(self, y: float) -> Row | None:
        index = int((y - RULER_HEIGHT) // ROW_HEIGHT)
        rows = self.rows()
        return rows[index] if y >= RULER_HEIGHT and 0 <= index < len(rows) else None

    def keyframe_at(self, pos: QPointF) -> int | None:
        """Frame of the keyframe under ``pos`` on the ruler."""
        animation = self.session.rig.animation(self.session.document)
        if animation is None or pos.y() >= RULER_HEIGHT or pos.x() < LABEL_WIDTH:
            return None
        frame = self.frame_at(pos.x())
        return frame if animation.keyframe_at(frame) is not None else None

    def keyframe_tooltip(self, frame: int) -> str:
        animation = self.session.rig.animation(self.session.document)
        keyframe = animation.keyframe_at(frame) if animation is not None else None
        if keyframe is None:
            return ""
        text = tr("Keyframe {0}").format(frame) + (f": {keyframe.name}" if keyframe.name else "")
        return text + ("" if keyframe.active else " (inactive)")

    def key_tooltip(self, key: KeyRef) -> str:
        """What a key does, for switch keys (the child it shows)."""
        animation = self.session.rig.animation(self.session.document)
        if key.kind != "switch" or animation is None:
            return ""
        found = next((k for k in animation.switch_tracks.get(key.track, ())
                      if k.frame == key.frame), None)  # fmt: skip
        child = self.session.document.find(found.child) if found is not None else None
        name = (child.name or child.id) if child is not None else "?"
        return tr("Frame {0}: shows {1}").format(key.frame, name)

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            pos = QPointF(event.pos())
            key, keyframe = self.key_at(pos), self.keyframe_at(pos)
            text = self.key_tooltip(key) if key is not None else ""
            if keyframe is not None:
                text = self.keyframe_tooltip(keyframe)
            if text:
                QToolTip.showText(event.globalPos(), text, self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

    def key_at(self, pos: QPointF) -> KeyRef | None:
        animation = self.session.rig.animation(self.session.document)
        row = self.row_at(pos.y())
        if animation is None or row is None or pos.x() < LABEL_WIDTH:
            return None
        frame = self.frame_at(pos.x())
        tracks = animation.tracks(row.kind)
        if any(k.frame == frame for k in tracks.get(row.track, ())):
            return KeyRef(row.kind, row.track, frame)
        return None

    # --- painting ---------------------------------------------------------------------

    def paintEvent(self, event: QPaintEvent) -> None:
        colors = theme.colors()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        text = self.palette().text().color()
        doc = self.session.document
        rig = self.session.rig
        animation = rig.animation(doc)
        length = animation.length if animation is not None else 0
        width, height = self.width(), self.height()
        painter.fillRect(self.rect(), self.palette().base())
        if animation is None:
            painter.setPen(text)
            painter.drawText(QRectF(8, 0, width - 8, RULER_HEIGHT * 2),
                             Qt.AlignmentFlag.AlignVCenter,
                             tr("No animation: create one with New"))  # fmt: skip
            painter.end()
            return
        # Frames beyond the animation's end are dimmed.
        end_x = LABEL_WIDTH + length * FRAME_WIDTH
        painter.fillRect(QRectF(end_x, 0, width - end_x, height), QColor(colors.desk))
        current_x = LABEL_WIDTH + rig.frame * FRAME_WIDTH
        accent = QColor(0, 122, 255)
        painter.fillRect(QRectF(current_x, 0, FRAME_WIDTH, height),
                         QColor(accent.red(), accent.green(), accent.blue(), 50))  # fmt: skip
        # Ruler
        painter.setPen(text)
        for frame in range(length + 1):
            x = LABEL_WIDTH + frame * FRAME_WIDTH
            major = frame % 5 == 0
            painter.setPen(QPen(text if major else QColor(150, 150, 150), 1))
            painter.drawLine(QPointF(x, RULER_HEIGHT - (8 if major else 4)), QPointF(x, height))
            if major and frame < length:
                painter.drawText(QPointF(x + 2, RULER_HEIGHT - 8), str(frame))
        # Keyframes: a triangle on the ruler and a dashed line across the rows.
        for keyframe in animation.keyframes:
            x = self.frame_x(keyframe.frame)
            color = QColor(230, 80, 60) if keyframe.active else QColor(150, 150, 150)
            if keyframe.frame == self.selected_keyframe:
                color = QColor(255, 170, 0)
            painter.setPen(QPen(color, 1, Qt.PenStyle.DashLine))
            painter.drawLine(QPointF(x, RULER_HEIGHT), QPointF(x, height))
            painter.setPen(QPen(color.darker(140), 1))
            painter.setBrush(color)
            painter.drawPolygon(QPolygonF([QPointF(x - 5, 2), QPointF(x + 5, 2),
                                           QPointF(x, RULER_HEIGHT - 4)]))  # fmt: skip
        painter.setBrush(Qt.BrushStyle.NoBrush)
        # Rows
        selected_bone = rig.selected_bone_id
        for i, row in enumerate(self.rows()):
            y = RULER_HEIGHT + i * ROW_HEIGHT
            if row.kind == "bone" and row.track == selected_bone:
                tint = QColor(accent)
                tint.setAlpha(30)
                painter.fillRect(QRectF(0, y, width, ROW_HEIGHT), tint)
            painter.setPen(QPen(QColor(150, 150, 150, 90), 1))
            painter.drawLine(QPointF(0, y + ROW_HEIGHT), QPointF(width, y + ROW_HEIGHT))
            painter.setPen(text)
            painter.drawText(QRectF(4, y, LABEL_WIDTH - 8, ROW_HEIGHT),
                             Qt.AlignmentFlag.AlignVCenter, row.label)  # fmt: skip
            tracks = animation.tracks(row.kind)
            for key in tracks.get(row.track, ()):
                ref = KeyRef(row.kind, row.track, key.frame)
                self._draw_key(painter, key.frame, y, ref == self.selected, key)
        painter.end()

    def _draw_key(self, painter: QPainter, frame: int, y: float, selected: bool,
                  key: object) -> None:  # fmt: skip
        cx, cy, r = self.frame_x(frame), y + ROW_HEIGHT / 2, 5.0
        visible = getattr(key, "visible", True)
        interp = getattr(key, "interpolation", Interpolation.LINEAR)
        color = QColor(255, 170, 0) if selected else QColor(0, 122, 255)
        if not visible:
            color = QColor(120, 120, 120)
        painter.setPen(QPen(QColor(255, 255, 255) if selected else color.darker(140), 1))
        painter.setBrush(color)
        if interp == Interpolation.STEP:
            painter.drawRect(QRectF(cx - r + 1, cy - r + 1, 2 * r - 2, 2 * r - 2))
        elif interp == Interpolation.EASE:
            painter.drawEllipse(QPointF(cx, cy), r - 0.5, r - 0.5)
        elif interp in (Interpolation.CLAMPED, Interpolation.TCB):
            # Smooth keys: a rounded square; TCB keys have a dot in the middle.
            painter.drawRoundedRect(QRectF(cx - r, cy - r + 1, 2 * r, 2 * r - 2), 3, 3)
            if interp == Interpolation.TCB:
                painter.setBrush(painter.pen().color())
                painter.drawEllipse(QPointF(cx, cy), 1.5, 1.5)
        else:
            painter.drawPolygon(QPolygonF([QPointF(cx, cy - r), QPointF(cx + r, cy),
                                           QPointF(cx, cy + r), QPointF(cx - r, cy)]))  # fmt: skip

    # --- interaction ------------------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        doc = self.session.document
        rig = self.session.rig
        if rig.animation(doc) is None:
            return
        key = self.key_at(pos)
        keyframe = self.keyframe_at(pos)
        row = self.row_at(pos.y())
        if row is not None and row.kind == "bone":
            rig.select_bone(row.track)
        if event.button() == Qt.MouseButton.RightButton:
            at = event.globalPosition().toPoint()
            if key is not None:
                self.selected = key
                self._context_menu(key, at)
            elif pos.y() < RULER_HEIGHT and pos.x() >= LABEL_WIDTH:
                self.selected_keyframe = keyframe
                self._keyframe_menu(keyframe, self.frame_at(pos.x()), at)
                self.update()
            return
        self.panel.enter_pose_mode()
        self.selected_keyframe = keyframe
        if keyframe is not None:
            self.selected = None
            self._drag_keyframe = keyframe
            self._drag_origin = self.session.rig.animation(doc)
        elif key is not None:
            self.selected = key
            self._drag = key
            self._drag_origin = self.session.rig.animation(doc)
        elif pos.x() >= LABEL_WIDTH:
            self.selected = None
            self._scrubbing = True
        if pos.x() >= LABEL_WIDTH:
            rig.set_frame(self.frame_at(pos.x()), doc)
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        doc = self.session.document
        rig = self.session.rig
        animation = rig.animation(doc)
        if animation is None:
            return
        frame = min(self.frame_at(event.position().x()), animation.length - 1)
        if self._scrubbing:
            rig.set_frame(frame, doc)
        elif self._drag_keyframe is not None and self._drag_origin is not None:
            origin, start = self._drag_origin, self._drag_keyframe
            low, high = origin.keyframe_range(start)
            frame = max(frame, low) if high is None else min(max(frame, low), high)
            if frame == self.selected_keyframe:
                return
            moved = origin.with_keyframe_moved(start, frame)
            self.session.execute(replace_animation(doc, moved, "Move keyframe", DRAG_KEY))
            self.selected_keyframe = frame
            rig.set_frame(frame, doc)
        elif self._drag is not None and self._drag_origin is not None:
            drag = self._drag
            if frame == (self.selected.frame if self.selected else drag.frame):
                return
            moved = self._drag_origin.with_key_moved(drag.kind, drag.track, drag.frame, frame)
            self.session.execute(replace_animation(doc, moved, "Move key", DRAG_KEY))
            self.selected = replace(drag, frame=frame)
            rig.set_frame(frame, doc)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag = None
        self._drag_keyframe = None
        self._drag_origin = None
        self._scrubbing = False
        self.session.history.end_merge()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        keyframe = self.keyframe_at(event.position())
        if keyframe is not None:
            self.rename_keyframe(keyframe)
            return
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and self.selected:
            self.delete_selected()
            return
        super().keyPressEvent(event)

    def delete_selected(self) -> None:
        animation = self.session.rig.animation(self.session.document)
        key = self.selected
        if animation is None or key is None:
            return
        self.session.execute(
            delete_key(self.session.document, animation.id, key.kind, key.track, key.frame)
        )
        self.selected = None

    def _context_menu(self, key: KeyRef, at: object) -> None:
        animation = self.session.rig.animation(self.session.document)
        if animation is None:
            return
        menu = QMenu(self)
        if key.kind in INTERPOLATED_KINDS:
            choices = (
                (Interpolation.CLAMPED, tr("Smooth (clamped)")),
                (Interpolation.TCB, tr("Smooth (TCB)")),
                (Interpolation.LINEAR, tr("Linear")),
                (Interpolation.EASE, tr("Ease in-out")),
                (Interpolation.STEP, tr("Step (hold)")),
            )
            current = self._interpolated_key(animation, key)
            for interp, text in choices:
                cmd = set_key_interpolation(
                    self.session.document, animation.id, key.track, key.frame, interp, key.kind
                )
                action = menu.addAction(text)
                action.setCheckable(True)
                action.setChecked(current is not None and current.interpolation == interp)
                action.triggered.connect(lambda _=False, c=cmd: self.session.execute(c))
            menu.addAction(tr("TCB Settings…")).triggered.connect(
                lambda _=False: self.edit_tcb(key)
            )
            menu.addSeparator()
        menu.addAction(tr("Delete key")).triggered.connect(lambda _=False: self.delete_selected())
        menu.popup(at)  # type: ignore[arg-type]

    def _keyframe_menu(self, keyframe: int | None, frame: int, at: object) -> None:
        """Menu of the keyframe at ``keyframe``, or to add one at ``frame``."""
        animation = self.session.rig.animation(self.session.document)
        if animation is None:
            return
        found = animation.keyframe_at(keyframe) if keyframe is not None else None
        menu = QMenu(self)
        if keyframe is None or found is None:
            menu.addAction(tr("Add Keyframe at {0}").format(frame)).triggered.connect(
                lambda _=False: self.panel.add_keyframe(frame)
            )
            menu.popup(at)  # type: ignore[arg-type]
            return
        doc, animation_id = self.session.document, animation.id
        menu.addAction(tr("Rename…")).triggered.connect(
            lambda _=False: self.rename_keyframe(keyframe)
        )
        active = menu.addAction(tr("Active"))
        active.setCheckable(True)
        active.setChecked(found.active)
        active.triggered.connect(
            lambda on: self.panel.run(lambda: set_keyframe(doc, animation_id, keyframe, active=on))
        )
        menu.addAction(tr("Duplicate to Frame…")).triggered.connect(
            lambda _=False: self.duplicate_keyframe(keyframe)
        )
        menu.addSeparator()
        menu.addAction(tr("Delete Keyframe")).triggered.connect(
            lambda _=False: self.panel.run(lambda: remove_keyframe(doc, animation_id, keyframe))
        )
        menu.addAction(tr("Delete Keyframe and Its Keys")).triggered.connect(
            lambda _=False: self.panel.run(
                lambda: remove_keyframe(doc, animation_id, keyframe, with_keys=True)
            )
        )
        menu.popup(at)  # type: ignore[arg-type]

    def rename_keyframe(self, frame: int) -> None:
        animation = self.session.rig.animation(self.session.document)
        keyframe = animation.keyframe_at(frame) if animation is not None else None
        if animation is None or keyframe is None:
            return
        name, ok = QInputDialog.getText(
            self, tr("Rename keyframe"), tr("Name:"), text=keyframe.name
        )
        if ok:
            doc = self.session.document
            self.panel.run(lambda: set_keyframe(doc, animation.id, frame, name=name.strip()))

    def duplicate_keyframe(self, frame: int) -> None:
        """Ask for a frame and copy what the keyframe at ``frame`` shows there."""
        rig = self.session.rig
        doc = self.session.document
        animation = rig.animation(doc)
        if animation is None:
            return
        default = rig.frame if animation.keyframe_at(rig.frame) is None else frame + 1
        target, ok = QInputDialog.getInt(
            self, tr("Duplicate keyframe"), tr("To frame:"), default, 0, 9_999
        )
        if ok and self.panel.run(lambda: duplicate_keyframe(doc, animation.id, frame, target)):
            self.selected_keyframe = target
            rig.set_frame(target, doc)

    @staticmethod
    def _interpolated_key(animation: Animation, key: KeyRef) -> BoneKey | PropertyKey | None:
        found = next(
            (k for k in animation.tracks(key.kind).get(key.track, ()) if k.frame == key.frame),
            None,
        )
        return found if isinstance(found, BoneKey | PropertyKey) else None

    def edit_tcb(self, key: KeyRef) -> None:
        """Ask for the tension, continuity and bias of a bone or property key
        (makes it TCB)."""
        animation = self.session.rig.animation(self.session.document)
        found = self._interpolated_key(animation, key) if animation is not None else None
        if animation is None or found is None:
            return
        dialog = TcbDialog(found, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        tension, continuity, bias = dialog.values()
        doc = self.session.document
        self.session.execute(
            set_key_tcb(
                doc, animation.id, key.track, key.frame, tension, continuity, bias, key.kind
            )
        )


class TcbDialog(QDialog):
    """Tension / continuity / bias of a TCB key, each in [-1, 1]."""

    def __init__(self, key: BoneKey | PropertyKey, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("TCB Settings"))
        form = QFormLayout(self)
        self.boxes: list[QDoubleSpinBox] = []
        hints = (
            (tr("Tension"), key.tension, tr("1 = tight (slow through the key), -1 = loose")),
            (tr("Continuity"), key.continuity, tr("0 = smooth, ±1 = sharp corner")),
            (tr("Bias"), key.bias, tr("-1 = lean towards the next key, 1 = the previous one")),
        )
        for label, value, hint in hints:
            box = QDoubleSpinBox()
            box.setRange(-1.0, 1.0)
            box.setSingleStep(0.1)
            box.setDecimals(2)
            box.setValue(value)
            box.setToolTip(hint)
            form.addRow(label, box)
            self.boxes.append(box)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self) -> tuple[float, float, float]:
        t, c, b = (box.value() for box in self.boxes)
        return t, c, b


class TimelinePanel(QWidget):
    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self._syncing = False
        self._shown: list[Animation] | None = None
        # Asked to enter pose mode (the window switches to the pose tool).
        self.request_pose_mode = lambda: session.rig.set_pose_mode(True)

        self.animations = QComboBox()
        self.animations.setMinimumWidth(140)
        self.new_button = QToolButton(text=tr("New"))
        self.duplicate_button = QToolButton(text=tr("Duplicate"))
        self.rename_button = QToolButton(text=tr("Rename"))
        self.delete_button = QToolButton(text=tr("Delete"))
        self.fps = QDoubleSpinBox()
        self.fps.setRange(1.0, 120.0)
        self.fps.setDecimals(1)
        self.fps.setSuffix(tr(" fps"))
        self.fps.setKeyboardTracking(False)
        self.length = QSpinBox()
        self.length.setRange(1, 10_000)
        self.length.setSuffix(tr(" frame"))  # at its minimum, 1
        self.length.setKeyboardTracking(False)
        self.length.valueChanged.connect(
            lambda v: self.length.setSuffix(tr(" frame") if v == 1 else tr(" frames"))
        )
        self.loop = QCheckBox(tr("Loop"))
        self.close_loop = QCheckBox(tr("Close"))
        self.close_loop.setToolTip(
            tr("The last keys go on to the first ones, so the loop needs no key to come back")
        )
        self.auto_key = QCheckBox(tr("Auto-key"))
        # The Skeleton menu's own entry, so the words are already translated; hiding the bones
        # shows the art (or what is animated) without them in the way.
        self.show_bones = QCheckBox(without_mnemonic(tr("Show &Bones")))
        shortcut = QKeySequence("Ctrl+Shift+H").toString(QKeySequence.SequenceFormat.NativeText)
        self.show_bones.setToolTip(f"{self.show_bones.text()} ({shortcut})")
        self.key_button = QPushButton(tr("Key (K)"))
        self.keyframe_button = QToolButton(text=tr("+ Keyframe"))
        self.keyframe_button.setToolTip(tr("Mark the current frame as a keyframe"))
        self.lock_past = QToolButton(text=tr("Lock ◀"), checkable=True)
        self.lock_past.setToolTip(tr("Keying between keyframes keeps what the previous one shows"))
        self.lock_future = QToolButton(text=tr("Lock ▶"), checkable=True)
        self.lock_future.setToolTip(tr("Keying between keyframes keeps what the next one shows"))
        self.play_button = QPushButton(tr("Play"))
        self.first_button = QToolButton(text="|◀")
        self.prev_button = QToolButton(text="◀")
        self.frame = QSpinBox()
        self.frame.setRange(0, 9_999)
        self.frame.setKeyboardTracking(False)
        self.next_button = QToolButton(text="▶")
        self.last_button = QToolButton(text="▶|")
        self.show_button = QToolButton(text=tr("Show"))
        self.show_button.setToolTip(tr("Show the selected objects from this frame on"))
        self.hide_button = QToolButton(text=tr("Hide"))
        self.hide_button.setToolTip(tr("Hide the selected objects from this frame on"))
        self.message = QLabel("")

        # Two rows: in one the panel would force a window too wide for a laptop screen.
        animation_row = QHBoxLayout()
        for w in (self.animations, self.new_button, self.duplicate_button, self.rename_button,
                  self.delete_button, self.fps, self.length, self.loop,
                  self.close_loop):  # fmt: skip
            animation_row.addWidget(w)
        animation_row.addStretch(1)
        keys_row = QHBoxLayout()
        for w in (self.first_button, self.prev_button, self.play_button, self.next_button,
                  self.last_button, QLabel(tr("Frame")), self.frame):  # fmt: skip
            keys_row.addWidget(w)
        keys_row.addSpacing(12)
        for w in (self.show_bones, self.auto_key, self.key_button, self.show_button,
                  self.hide_button, self.keyframe_button, self.lock_past,
                  self.lock_future):  # fmt: skip
            keys_row.addWidget(w)
        keys_row.addStretch(1)
        self.view = TimelineView(self)
        scroll = QScrollArea()
        scroll.setWidget(self.view)
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(RULER_HEIGHT + MIN_VISIBLE_ROWS * ROW_HEIGHT + 2)
        self.scroll = scroll
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addLayout(animation_row)
        layout.addLayout(keys_row)
        layout.addWidget(scroll, 1)
        layout.addWidget(self.message)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

        self.animations.currentIndexChanged.connect(self._on_animation_chosen)
        self.new_button.clicked.connect(self.new_animation)
        self.duplicate_button.clicked.connect(self.duplicate_animation)
        self.rename_button.clicked.connect(self.rename_animation)
        self.delete_button.clicked.connect(self.delete_animation)
        self.fps.valueChanged.connect(lambda v: self._edit(lambda a: replace(a, fps=v), "FPS"))
        self.length.valueChanged.connect(
            lambda v: self._edit(lambda a: replace(a, length=v), "Animation length")
        )
        self.loop.toggled.connect(lambda on: self._edit(lambda a: replace(a, loop=on), "Loop"))
        # Done with a number, the arrow keys go back to moving through the animation.
        for field in (self.fps, self.length, self.frame):
            field.editingFinished.connect(field.clearFocus)
        self.close_loop.toggled.connect(
            lambda on: self._edit(lambda a: replace(a, close_loop=on), "Close loop")
        )
        self.auto_key.toggled.connect(lambda on: None if self._syncing else
                                      session.rig.set_auto_key(on))  # fmt: skip
        self.show_bones.toggled.connect(lambda on: None if self._syncing else
                                        session.rig.set_show_bones(on))  # fmt: skip
        self.key_button.clicked.connect(self.key)
        self.keyframe_button.clicked.connect(lambda: self.add_keyframe())
        for button in (self.lock_past, self.lock_future):
            button.toggled.connect(self._on_lock_toggled)
        self._load_keyframe_locks()
        self.play_button.clicked.connect(self.toggle_play)
        self.first_button.clicked.connect(lambda: self._go(0))
        self.last_button.clicked.connect(lambda: self._go(10**9))
        self.prev_button.clicked.connect(lambda: self.step(-1))
        self.next_button.clicked.connect(lambda: self.step(1))
        self.frame.valueChanged.connect(lambda v: None if self._syncing else self._go(v))
        self.show_button.clicked.connect(lambda: self.key_visibility(True))
        self.hide_button.clicked.connect(lambda: self.key_visibility(False))
        session.rig.changed.connect(lambda _: self.sync())
        session.document_replaced.connect(self._on_document_replaced)
        session.document.changed.connect(self._on_document_changed)
        self.sync()

    @property
    def document(self) -> Document:
        return self.session.document

    # --- model → view -----------------------------------------------------------------

    def _on_document_replaced(self, doc: Document) -> None:
        doc.changed.connect(self._on_document_changed)
        self.sync()

    def _on_document_changed(self, _change: object) -> None:
        rig = self.session.rig
        animation = rig.animation(self.document)
        if rig.active_animation_id and animation is None:
            rig.set_animation(None)  # deleted (or undone)
        elif animation is not None and rig.frame >= animation.length:
            rig.set_frame(animation.length - 1, self.document)  # the animation got shorter
        self.sync()

    def sync(self) -> None:
        rig = self.session.rig
        animation = rig.animation(self.document)
        self._syncing = True
        try:
            if self.document.animations is not self._shown:
                self.animations.clear()
                self.animations.addItem(tr("(none: free pose)"), None)
                for a in self.document.animations:
                    self.animations.addItem(a.name, a.id)
                self._shown = self.document.animations
            index = self.animations.findData(rig.active_animation_id)
            self.animations.setCurrentIndex(max(index, 0))
            has = animation is not None
            for w in (self.duplicate_button, self.rename_button, self.delete_button, self.fps,
                      self.length, self.loop, self.key_button, self.play_button,
                      self.first_button, self.prev_button, self.next_button, self.last_button,
                      self.frame, self.show_button, self.hide_button,
                      self.keyframe_button):  # fmt: skip
                w.setEnabled(has)
            self.close_loop.setEnabled(has and animation.loop)
            if animation is not None:
                self.fps.setValue(animation.fps)
                self.length.setValue(animation.length)
                self.loop.setChecked(animation.loop)
                self.close_loop.setChecked(animation.close_loop)
                self.frame.setMaximum(animation.length - 1)
            self.frame.setValue(rig.frame)
            self.auto_key.setChecked(rig.auto_key)
            self.show_bones.setChecked(rig.show_bones)
            self.lock_past.setChecked(rig.keyframe_locks.past)
            self.lock_future.setChecked(rig.keyframe_locks.future)
            self.play_button.setText(tr("Pause") if rig.playing else tr("Play"))
        finally:
            self._syncing = False
        if rig.playing and animation is not None:
            self.timer.start(max(1, round(1000 / animation.fps)))
        else:
            self.timer.stop()
        self.view.refresh()

    # --- view → model -----------------------------------------------------------------

    def enter_pose_mode(self) -> None:
        if not self.session.rig.pose_mode:
            self.request_pose_mode()

    def _on_animation_chosen(self, index: int) -> None:
        if self._syncing:
            return
        animation_id = self.animations.itemData(index)
        self.session.rig.set_playing(False)
        self.session.rig.set_animation(animation_id)
        if animation_id is not None:
            self.enter_pose_mode()

    def _edit(self, edit: object, label: str) -> None:
        animation = self.session.rig.animation(self.document)
        if self._syncing or animation is None:
            return
        self.session.execute(update_animation(self.document, animation.id, edit, label))  # type: ignore[arg-type]

    def new_animation(self) -> None:
        animation = Animation(name=f"Animation {len(self.document.animations) + 1}")
        self.session.execute(add_animation(self.document, animation))
        self.session.rig.set_animation(animation.id)
        self.enter_pose_mode()

    def duplicate_animation(self) -> None:
        animation = self.session.rig.animation(self.document)
        if animation is None:
            return
        copy = replace(animation, id=new_id("animation"), name=f"{animation.name} copy")
        self.session.execute(add_animation(self.document, copy))
        self.session.rig.set_animation(copy.id)

    def rename_animation(self) -> None:
        animation = self.session.rig.animation(self.document)
        if animation is None:
            return
        name, ok = QInputDialog.getText(
            self, tr("Rename animation"), tr("Name:"), text=animation.name
        )
        if ok and name.strip():
            self._edit(lambda a: replace(a, name=name.strip()), "Rename animation")

    def delete_animation(self) -> None:
        animation = self.session.rig.animation(self.document)
        if animation is None:
            return
        self.session.rig.set_animation(None)
        self.session.execute(remove_animation(self.document, animation.id))

    def key(self) -> None:
        """Key the selected bone and the pending ones at the current frame (K)."""
        rig = self.session.rig
        selected = [rig.selected_bone_id] if rig.selected_bone_id else []
        try:
            cmd = key_bones(self.document, rig, selected)
        except AnimationError as exc:
            self.message.setText(str(exc))
            return
        self.message.setText("")
        self.session.execute(cmd)
        rig.clear_pending()

    def run(self, make: Callable[[], Command]) -> bool:
        """Build a command and execute it; an ``AnimationError`` goes to the
        message line. Returns whether it ran."""
        try:
            cmd = make()
        except AnimationError as exc:
            self.message.setText(str(exc))
            return False
        self.message.setText("")
        self.session.execute(cmd)
        return True

    def add_keyframe(self, frame: int | None = None) -> None:
        """Mark ``frame`` (the current frame by default) as a keyframe."""
        animation = self.session.rig.animation(self.document)
        if animation is None:
            return
        frame = self.session.rig.frame if frame is None else frame
        doc = self.document
        if self.run(lambda: add_keyframe(doc, animation.id, frame)):
            self.view.selected_keyframe = frame
            self.view.update()

    def jump_keyframe(self, direction: int) -> None:
        """Go to the previous (-1) or next (1) keyframe."""
        animation = self.session.rig.animation(self.document)
        if animation is None:
            return
        before, after = animation.neighbour_keyframes(self.session.rig.frame, active_only=False)
        target = before if direction < 0 else after
        if target is not None:
            self._go(target)

    def set_keyframe_locks(self, past: bool, future: bool) -> None:
        """Turn the keyframe locks on or off (remembered between sessions)."""
        self.session.rig.set_keyframe_locks(KeyframeLocks(past, future))
        settings = QSettings()
        settings.setValue(LOCK_PAST_SETTING, past)
        settings.setValue(LOCK_FUTURE_SETTING, future)

    def _on_lock_toggled(self, _on: bool) -> None:
        if not self._syncing:
            self.set_keyframe_locks(self.lock_past.isChecked(), self.lock_future.isChecked())

    def _load_keyframe_locks(self) -> None:
        settings = QSettings()
        current = self.session.rig.keyframe_locks

        def flag(key: str, default: bool) -> bool:
            value = settings.value(key, default)
            return value.lower() in ("true", "1") if isinstance(value, str) else bool(value)

        past = flag(LOCK_PAST_SETTING, current.past)
        future = flag(LOCK_FUTURE_SETTING, current.future)
        self.session.rig.set_keyframe_locks(KeyframeLocks(past, future))

    def key_visibility(self, visible: bool) -> None:
        animation = self.session.rig.animation(self.document)
        if animation is None:
            return
        try:
            cmd = set_visibility_key(
                self.document, animation.id, self.session.selection.ids, self.session.rig.frame,
                visible, self.session.rig.keyframe_locks,
            )  # fmt: skip
        except AnimationError as exc:
            self.message.setText(tr("{0} (in the Layers panel)").format(exc))
            return
        self.message.setText("")
        self.session.execute(cmd)

    def toggle_play(self) -> None:
        rig = self.session.rig
        if rig.animation(self.document) is None:
            return
        self.enter_pose_mode()
        rig.set_playing(not rig.playing)

    def step(self, delta: int) -> None:
        if self.session.rig.animation(self.document) is None:
            return
        self.enter_pose_mode()
        self.session.rig.step(self.document, delta)

    def _go(self, frame: int) -> None:
        self.enter_pose_mode()
        self.session.rig.set_frame(frame, self.document)

    def _tick(self) -> None:
        rig = self.session.rig
        animation = rig.animation(self.document)
        if animation is None or not rig.pose_mode:
            rig.set_playing(False)
            return
        if not animation.loop and rig.frame >= animation.length - 1:
            rig.set_playing(False)
            return
        rig.step(self.document, 1)
