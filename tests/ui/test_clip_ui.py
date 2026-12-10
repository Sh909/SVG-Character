from PySide6.QtGui import QColor

from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.elements import Rect
from chareditor.core.style import Color, Style
from chareditor.ui.main_window import MainWindow


def make_window(qtbot) -> MainWindow:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    return window


def add(window, rect):
    layer = window.session.document.layers()[0]
    window.session.execute(InsertNode(layer.id, len(layer.children), rect))
    return rect


def test_clip_and_mask_menu_actions_and_canvas_painting(qtbot):
    window = make_window(qtbot)
    session = window.session
    body = add(window, Rect(x=100, y=100, width=200, height=200,
                            style=Style(fill=Color(255, 0, 0), stroke=None)))  # fmt: skip
    add(window, Rect(id="m", x=100, y=100, width=100, height=200,
                     style=Style(fill=Color(255, 255, 255), stroke=None)))  # fmt: skip
    session.selection.set([body.id, "m"])
    window.acts.set_mask.trigger()
    assert body.mask is not None and session.document.find("m") is None
    assert session.selection.ids == [body.id]
    # The canvas paints the mask through an offscreen layer.
    window.view.viewport().repaint()
    image = window.view.viewport().grab().toImage()
    left = window.view.mapFromScene(150, 200)
    right = window.view.mapFromScene(250, 200)
    ratio = image.devicePixelRatio()
    assert image.pixelColor(int(left.x() * ratio), int(left.y() * ratio)) == QColor(255, 0, 0)
    assert image.pixelColor(int(right.x() * ratio), int(right.y() * ratio)) != QColor(255, 0, 0)
    window.acts.release_mask.trigger()
    assert body.mask is None and len(session.selection.ids) == 2
    window.acts.set_clip.trigger()
    assert body.clip is not None
    window.acts.release_clip.trigger()
    window.acts.release_clip.trigger()  # nothing to release: status message only
    assert body.clip is None
    assert "no selected object" in window.statusBar().currentMessage()
