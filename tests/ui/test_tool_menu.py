from chareditor.tools.base import SEPARATOR, MenuItem
from chareditor.ui.main_window import MainWindow


def test_tools_can_pop_up_menus_with_submenus(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    picked = []
    window.tool_context.show_menu([
        MenuItem("One", lambda: picked.append(1)),
        SEPARATOR,
        MenuItem("Off", enabled=False),
        MenuItem("More", children=(MenuItem("Two", lambda: picked.append(2), checked=True),)),
    ])  # fmt: skip
    menu = window.tool_menu
    actions = menu.actions()
    assert [a.text() for a in actions] == ["One", "", "Off", "More"]
    assert actions[1].isSeparator() and not actions[2].isEnabled()
    actions[0].trigger()
    (two,) = actions[3].menu().actions()
    assert two.isChecked()
    two.trigger()
    assert picked == [1, 2]
    menu.close()
