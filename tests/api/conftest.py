import pytest

from chareditor.api import EditorApi


@pytest.fixture
def api() -> EditorApi:
    editor = EditorApi()
    editor.new_project(200, 200)
    return editor


@pytest.fixture
def rigged(api: EditorApi) -> EditorApi:
    """An upper arm and a forearm along +x, a rectangle bound to each."""
    api.create_skeleton("Hero")
    api.add_bone("upper", start=[50, 100], end=[100, 100])
    api.add_bone("fore", end=[150, 100], parent="upper")
    api.create_rect(50, 95, 50, 10, name="upper_art")
    api.create_rect(100, 95, 50, 10, name="fore_art")
    api.bind(["upper_art"], "upper")
    api.bind(["fore_art"], "fore")
    return api
