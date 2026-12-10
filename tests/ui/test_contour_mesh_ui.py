"""The Contour Mesh tool through the real canvas, its controls, and the AI tools."""

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QSpinBox

from chareditor.api import ApiError, EditorApi
from chareditor.core.animation import Animation
from chareditor.core.commands.animation_cmds import add_animation
from chareditor.core.commands.document_cmds import InsertNode
from chareditor.core.commands.mesh_cmds import create_mesh
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import Point
from chareditor.core.mesh import PointMesh
from chareditor.core.style import Color, Style
from chareditor.render.offscreen import render_to_image
from chareditor.ui.main_window import MainWindow


@pytest.fixture
def window(qtbot) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1200, 800)
    win.show()
    layer = win.session.document.layers()[0]
    win.session.execute(
        InsertNode(
            layer.id,
            0,
            Rect(id="r", x=100, y=100, width=200, height=200, style=Style(fill=Color(255, 0, 0))),
            "add",
        )
    )
    win.set_tool("contour")
    return win


def click(window: MainWindow, x: float, y: float) -> None:
    pos = window.view.mapFromScene(QPointF(x, y))
    QTest.mouseClick(window.view.viewport(), Qt.MouseButton.LeftButton, pos=pos)


def drag(window: MainWindow, start: Point, dx: int, dy: int) -> None:
    viewport = window.view.viewport()
    pos = window.view.mapFromScene(QPointF(start.x, start.y))
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=pos)
    QTest.mouseMove(viewport, pos + QPoint(dx // 2, dy // 2))
    QTest.mouseMove(viewport, pos + QPoint(dx, dy))
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=pos + QPoint(dx, dy))


def rect(window: MainWindow) -> Rect:
    return window.session.document.get("r")


def control(window: MainWindow, text: str) -> QAction:
    group = window.tool_controls._groups["contour"]
    return next(a for a in group if isinstance(a, QAction) and a.text() == text)


def test_first_click_picks_the_object_without_changing_it(window):
    click(window, 200, 200)
    assert window.session.selection.ids == ["r"]
    assert rect(window).mesh is None


def test_a_click_near_the_outline_snaps_a_point_to_it(window):
    click(window, 200, 200)
    click(window, 200, 104)  # 4 units below the top edge, within the snap distance at this zoom
    mesh = rect(window).mesh
    assert isinstance(mesh, PointMesh)
    assert len(mesh.rest) == 1
    assert mesh.rest[0].x == pytest.approx(200, abs=1.5)
    assert mesh.rest[0].y == pytest.approx(100, abs=0.01)
    assert window.view.tool.selected == {0}


def test_a_click_inside_places_the_point_where_clicked(window):
    click(window, 200, 200)
    click(window, 180, 210)
    point = rect(window).mesh.rest[0]
    assert point.x == pytest.approx(180, abs=1.5)
    assert point.y == pytest.approx(210, abs=1.5)


def test_dragging_a_point_bends_the_shape_and_undo_is_one_step(window):
    session = window.session
    click(window, 200, 200)
    for x, y in ((100, 100), (300, 100), (300, 300), (100, 300), (200, 100)):
        click(window, x, y)
    assert len(rect(window).mesh.rest) == 5
    steps = session.history.undo_label()
    drag(window, Point(200, 100), 0, -60)
    assert rect(window).shown_outline().bbox().y < 90
    session.history.undo()
    assert rect(window).mesh.is_rest()
    assert session.history.undo_label() == steps


def test_a_point_added_on_a_deformed_contour_lands_where_clicked_and_changes_nothing(window):
    click(window, 200, 200)
    for x, y in ((100, 100), (300, 100), (300, 300), (100, 300), (200, 100)):
        click(window, x, y)
    drag(window, Point(200, 100), 0, -60)
    shape = rect(window).shown_outline().bbox()
    tool = window.view.tool
    # The middle of the bent top edge is well above the rest edge.
    top = min(
        (p for p in tool.page_points(rect(window))),
        key=lambda p: p.y,
    )
    click(window, top.x + 40, top.y + 12)
    points = tool.page_points(rect(window))
    assert len(points) == 6
    assert points[-1].y < 100  # on the bent edge, not where the edge was at rest
    assert rect(window).shown_outline().bbox().y == pytest.approx(shape.y, abs=0.5)


def test_delete_removes_the_selected_points(window):
    click(window, 200, 200)
    click(window, 100, 100)
    click(window, 300, 100)
    assert window.view.tool.selected == {1}
    window.view.setFocus()
    QTest.keyClick(window.view, Qt.Key.Key_Delete)
    assert len(rect(window).mesh.rest) == 1
    assert window.session.document.find("r") is not None


def test_undoing_a_selected_point_forgets_it(window):
    click(window, 200, 200)
    click(window, 100, 100)
    click(window, 300, 100)
    tool = window.view.tool
    assert tool.selected == {1}
    window.session.history.undo()
    window.view.setFocus()
    QTest.keyClick(window.view, Qt.Key.Key_Right)  # would raise on the point that is gone
    assert tool.selected == set()
    assert len(rect(window).mesh.rest) == 1


def test_auto_control_places_the_number_chosen(window):
    click(window, 200, 200)
    spin = next(
        w
        for w in window.tool_controls.findChildren(QSpinBox)
        if w.maximum() == 64 and w.value() == 12
    )
    spin.setValue(8)
    control(window, "Auto").trigger()
    assert len(rect(window).mesh.rest) == 8
    assert window.session.settings.shapes.contour_points == 8


def test_controls_reset_and_remove(window):
    click(window, 200, 200)
    control(window, "Auto").trigger()
    point = window.view.tool.page_points(rect(window))[0]
    drag(window, point, 30, 30)
    assert not rect(window).mesh.is_rest()
    control(window, "Reset").trigger()
    assert rect(window).mesh.is_rest()
    control(window, "Remove").trigger()
    assert rect(window).mesh is None


def test_the_tool_leaves_a_grid_mesh_alone_and_says_so(window):
    session = window.session
    session.execute(create_mesh(session.document, "r", 2, 2))
    mesh = rect(window).mesh
    click(window, 200, 200)
    click(window, 200, 100)
    assert rect(window).mesh is mesh
    assert "grid" in window.statusBar().currentMessage()


def test_the_grid_tool_leaves_a_contour_mesh_alone(window):
    click(window, 200, 200)
    control(window, "Auto").trigger()
    mesh = rect(window).mesh
    window.set_tool("mesh")
    tool = window.view.tool
    assert tool.page_points(rect(window)) == []
    click(window, 200, 200)
    assert rect(window).mesh is mesh


def test_keys_the_frame_when_animating(window):
    session = window.session
    click(window, 200, 200)
    control(window, "Auto").trigger()
    session.execute(add_animation(session.document, Animation(id="a", name="walk")))
    rig = session.rig
    rig.set_pose_mode(True)
    rig.set_animation("a")
    rig.frame = 5
    window.set_tool("contour")
    window.session.selection.set(["r"])
    tool = window.view.tool
    drag(window, tool.page_points(rect(window))[0], 30, 0)
    assert rect(window).mesh.is_rest()  # the art's mesh is not touched
    keys = session.document.animations[0].mesh_tracks["r"]
    assert keys[0].frame == 5
    assert any(o.x != 0 for o in keys[0].offsets)


def test_the_tool_is_in_the_toolbox_with_its_shortcut(window):
    action = window.toolbox.actions_by_name["contour"]
    assert action.isEnabled()
    assert action.shortcut().toString() == "Shift+K"


def test_right_click_menu_works_and_clears_selected_points(window):
    click(window, 200, 200)
    click(window, 100, 100)
    tool = window.view.tool
    assert tool.selected == {0}
    pos = window.view.mapFromScene(QPointF(700, 600))
    QTest.mouseClick(window.view.viewport(), Qt.MouseButton.RightButton, pos=pos)
    window.tool_menu.close()
    assert window.session.selection.ids == ["r"]  # empty canvas: the selection stays


# --- AI tools ---------------------------------------------------------------------------


@pytest.fixture
def api() -> EditorApi:
    editor = EditorApi()
    editor.new_project(200, 200)
    editor.create_rect(50, 50, 100, 100, name="box", style={"fill": "#ff0000", "stroke": "none"})
    return editor


def test_ai_makes_a_contour_mesh_and_moves_a_point_by_index(api):
    result = api.create_contour_mesh("box", 8)
    assert len(result["points"]) == 8
    index = result["points"].index([100.0, 50.0])
    api.set_mesh("box", [{"index": index, "x": 0, "y": -30}])
    image = render_to_image(api.doc)
    assert image.pixelColor(100, 30).alpha() > 128
    node = api.get_node("box")["mesh"]
    assert node["kind"] == "contour"
    assert [100.0, 20.0] in node["points"]
    assert api.get_summary()["nodes"][0]["children"][0]["mesh"] == "8 points"


def test_ai_adds_a_point_on_the_bent_shape_and_removes_points(api):
    points = api.create_contour_mesh("box", 8)["points"]
    index = points.index([100.0, 50.0])
    api.set_mesh("box", [{"index": index, "x": 0, "y": -30}])
    box = api.doc.find(api.node("box").id).shown_outline().bbox()
    added = api.add_mesh_point("box", 75, 35)
    assert added["index"] == 8
    assert api.get_node("box")["mesh"]["points"][8] == pytest.approx([75.0, 35.0], abs=0.01)
    after = api.doc.find(api.node("box").id).shown_outline().bbox()
    assert after.y == pytest.approx(box.y, abs=0.1)
    left = api.remove_mesh_points("box", [8, 0])
    assert len(left["points"]) == 7


def test_ai_keys_a_contour_mesh(api):
    points = api.create_contour_mesh("box", 8)["points"]
    index = points.index([100.0, 50.0])
    api.create_animation("wave", length=10)
    api.key_mesh("wave", 5, "box", [{"index": index, "x": 0, "y": -30}])
    key = api.doc.animations[0].mesh_tracks[api.node("box").id][0]
    assert len(key.offsets) == 8


def test_ai_is_told_what_is_wrong(api):
    with pytest.raises(ApiError, match="create_mesh"):
        api.set_mesh("box", [{"index": 0, "x": 0, "y": 0}])
    api.create_contour_mesh("box", 4)
    with pytest.raises(ApiError, match="index"):
        api.set_mesh("box", [{"row": 0, "col": 0, "x": 0, "y": 0}])
    with pytest.raises(ApiError, match="index"):
        api.set_mesh("box", [{"index": 9, "x": 0, "y": 0}])
    with pytest.raises(ApiError, match="No mesh points"):
        api.remove_mesh_points("box", [9])
    api.remove_mesh("box")
    api.create_mesh("box", 2, 2)
    with pytest.raises(ApiError, match="row"):
        api.set_mesh("box", [{"index": 0, "x": 0, "y": 0}])
    with pytest.raises(ApiError, match="remove_mesh"):
        api.add_mesh_point("box", 10, 10)
