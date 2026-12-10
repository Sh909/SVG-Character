import json

import pytest
from PySide6.QtGui import QImage

from chareditor.api import EditorApi
from chareditor.cli.main import main


@pytest.fixture
def project(tmp_path) -> str:
    api = EditorApi()
    api.new_project(100, 100)
    api.create_skeleton("Hero")
    api.add_bone("root", start=[50, 50], end=[90, 50])
    api.create_rect(50, 45, 40, 10, name="arm", style={"stroke": "none"})
    api.bind(["arm"], "root")
    api.create_animation("wave", length=4)
    api.key_bones("wave", 2, {"root": {"rotation": 90}})
    path = tmp_path / "hero.chrproj"
    api.save_project(str(path))
    return str(path)


def test_info(project, capsys):
    assert main(["info", project]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["animations"][0]["name"] == "wave"
    assert data["path"] == str(EditorApi().session.path or project)


def test_info_outline(project, capsys):
    assert main(["info", project, "--detail", "outline"]) == 0
    assert "start" not in capsys.readouterr().out


def test_render_rest_and_animation(project, tmp_path):
    rest, posed = tmp_path / "rest.png", tmp_path / "posed.png"
    assert main(["render", project, "-o", str(rest), "--scale", "2"]) == 0
    assert QImage(str(rest)).width() == 200
    assert QImage(str(rest)).pixelColor(160, 100).alpha() == 255
    assert main(["render", project, "-o", str(posed), "--animation", "wave", "--frame", "2"]) == 0
    assert QImage(str(posed)).pixelColor(80, 50).alpha() == 0
    assert QImage(str(posed)).pixelColor(50, 80).alpha() == 255


def test_svg(project, tmp_path):
    out = tmp_path / "hero.svg"
    assert main(["svg", project, "-o", str(out)]) == 0
    assert "<svg" in out.read_text()


def test_export_uses_the_project_name_by_default(project, tmp_path, capsys):
    out = tmp_path / "build"
    assert main(["export", project, "-o", str(out), "--format", "godot", "--scale", "2"]) == 0
    written = json.loads(capsys.readouterr().out)["written"]
    assert any(p.endswith(".tres") for p in written)
    assert any("hero" in p for p in written)
    assert all(p.startswith(str(out)) for p in written)


@pytest.mark.parametrize(
    "args",
    [
        ["info", "missing.chrproj"],
        ["render", "PROJECT", "-o", "x.png", "--animation", "ghost"],
        ["render", "PROJECT", "-o", "x.png", "--animation", "wave", "--frame", "99"],
        ["export", "PROJECT", "-o", "OUT", "--animation", "ghost"],
    ],
)
def test_errors_exit_with_a_message(project, tmp_path, capsys, args):
    args = [a.replace("PROJECT", project).replace("OUT", str(tmp_path)) for a in args]
    if "-o" in args:
        args[args.index("-o") + 1] = str(tmp_path / args[args.index("-o") + 1])
    assert main(args) == 1
    error = capsys.readouterr().err
    assert error.startswith("chareditor-cli: ")
