"""The owl's animations for the puzzle game: idle, think, celebrate and oops.

    uv run python examples/puzzles/owl_animations.py

Writes ``examples/puzzles/owl/``: the project, an SVG of the rest pose, a white-background GIF
and a transparent APNG per animation, a Godot sprite sheet and preview PNGs.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from owl import Owl, build_owl

OUT = Path(__file__).resolve().parent / "owl"
FPS = 20

Bones = dict[str, dict[str, float]]


def _wings(lift: float, flap_r: float | None = None) -> Bones:
    """Mirrored wings: positive `lift` swings them outwards and up (140 is over the head)."""
    return {
        "wing_l": {"rotation": lift},
        "wing_r": {"rotation": -(lift if flap_r is None else flap_r)},
    }


def _key(api: Any, animation: str, keys: list[tuple[int, Bones]]) -> None:
    for frame, bones in keys:
        api.key_bones(animation, frame, bones)


def add_idle(api: Any, owl: Owl) -> None:
    """Breathing, a look to the side and a blink: 2.4 s loop."""
    name = "idle"
    api.create_animation(name, fps=FPS, length=48, loop=True, close_loop=True)
    _key(
        api,
        name,
        [
            (
                0,
                {
                    "root": {"y": 0},
                    "body": {"rotation": 0},
                    "head": {"rotation": 0},
                    **_wings(0),
                    "tuft_l": {"rotation": 0},
                    "tuft_r": {"rotation": 0},
                },
            ),
            (12, {"body": {"rotation": 1.5}, "head": {"rotation": -2}, **_wings(3)}),
            (
                24,
                {
                    "root": {"y": 1.5},
                    "body": {"rotation": 0},
                    "head": {"rotation": 3},
                    **_wings(1),
                    "tuft_l": {"rotation": -4},
                    "tuft_r": {"rotation": 4},
                },
            ),
            (
                36,
                {
                    "root": {"y": 0},
                    "body": {"rotation": -1.5},
                    "head": {"rotation": 1},
                    **_wings(3),
                    "tuft_l": {"rotation": 0},
                    "tuft_r": {"rotation": 0},
                },
            ),
        ],
    )
    _key(
        api,
        name,
        [
            (0, {"gaze": {"x": 0, "y": 0}}),
            (8, {"gaze": {"x": 5, "y": -1}}),
            (18, {"gaze": {"x": 5, "y": -1}}),
            (24, {"gaze": {"x": 0, "y": 0}}),
        ],
    )
    api.key_visibility(name, 0, owl.closed_eyes, False)
    api.key_visibility(name, 32, owl.closed_eyes, True)
    api.key_visibility(name, 35, owl.closed_eyes, False)


def add_think(api: Any, owl: Owl) -> None:
    """Head tilted, right wing tip under the beak, eyes up, one brow raised: 2 s loop."""
    name = "think"
    api.create_animation(name, fps=FPS, length=40, loop=True, close_loop=True)
    rest: Bones = {
        "head": {"rotation": 0},
        "gaze": {"x": 0, "y": 0},
        **_wings(0),
        "brow_l": {"y": 0, "rotation": 0},
        "brow_r": {"y": 0, "rotation": 0},
        "body": {"rotation": 0},
    }
    thinking: Bones = {
        "head": {"rotation": -10},
        "gaze": {"x": -5, "y": -7},
        "wing_l": {"rotation": 4},
        "wing_r": {"rotation": 104},
        "brow_l": {"y": -7, "rotation": 6},
        "brow_r": {"y": 1, "rotation": 4},
        "body": {"rotation": -2},
    }
    tap: Bones = {**thinking, "wing_r": {"rotation": 96}, "head": {"rotation": -12}}
    _key(
        api, name, [(0, rest), (8, thinking), (16, tap), (20, thinking), (24, tap), (30, thinking)]
    )
    api.key_visibility(name, 0, owl.closed_eyes, False)
    api.key_visibility(name, 26, owl.closed_eyes, True)
    api.key_visibility(name, 28, owl.closed_eyes, False)


def add_celebrate(api: Any, owl: Owl) -> None:
    """Crouch, jump with the wings up, happy ^ ^ eyes, land: 1.5 s loop."""
    name = "celebrate"
    api.create_animation(name, fps=FPS, length=30, loop=True, close_loop=True)
    _key(
        api,
        name,
        [
            (
                0,
                {
                    "root": {"y": 0},
                    **_wings(0),
                    "head": {"rotation": 0},
                    "tuft_l": {"rotation": 0},
                    "tuft_r": {"rotation": 0},
                },
            ),
            (4, {"root": {"y": 5}, **_wings(18), "head": {"rotation": 0}}),
            (
                10,
                {
                    "root": {"y": -46},
                    **_wings(138),
                    "head": {"rotation": -4},
                    "tuft_l": {"rotation": -14},
                    "tuft_r": {"rotation": 14},
                },
            ),
            (13, {"root": {"y": -50}, **_wings(105), "head": {"rotation": 3}}),
            (
                16,
                {
                    "root": {"y": -44},
                    **_wings(140),
                    "head": {"rotation": -3},
                    "tuft_l": {"rotation": -8},
                    "tuft_r": {"rotation": 8},
                },
            ),
            (
                21,
                {
                    "root": {"y": 5},
                    **_wings(30),
                    "head": {"rotation": 0},
                    "tuft_l": {"rotation": 6},
                    "tuft_r": {"rotation": -6},
                },
            ),
            (
                25,
                {
                    "root": {"y": 0},
                    **_wings(0),
                    "tuft_l": {"rotation": 0},
                    "tuft_r": {"rotation": 0},
                },
            ),
        ],
    )
    for frame, opacity in ((0, 1.0), (4, 1.0), (10, 0.45), (16, 0.45), (21, 1.0)):
        api.key_property(name, frame, [owl.shadow], opacity=opacity)
    api.key_visibility(name, 0, owl.happy_eyes, False)
    api.key_visibility(name, 5, owl.happy_eyes, True)
    api.key_visibility(name, 24, owl.happy_eyes, False)


def add_oops(api: Any, owl: Owl) -> None:
    """A wrong answer: worried brows, eyes down, a small head shake: 1.5 s loop."""
    name = "oops"
    api.create_animation(name, fps=FPS, length=30, loop=True, close_loop=True)
    worried: Bones = {
        "brow_l": {"y": -5, "rotation": -12},
        "brow_r": {"y": -5, "rotation": 12},
        "gaze": {"x": 0, "y": 4},
        **_wings(-6),
    }
    rest: Bones = {
        "brow_l": {"y": 0, "rotation": 0},
        "brow_r": {"y": 0, "rotation": 0},
        "gaze": {"x": 0, "y": 0},
        **_wings(0),
        "head": {"rotation": 0},
        "root": {"y": 0},
    }
    _key(
        api,
        name,
        [
            (0, rest),
            (5, {**worried, "head": {"rotation": 7}, "root": {"y": 3}}),
            (9, {"head": {"rotation": -7}}),
            (13, {"head": {"rotation": 6}}),
            (17, {"head": {"rotation": -4}}),
            (21, {**worried, "head": {"rotation": 0}, "root": {"y": 3}}),
        ],
    )
    api.key_visibility(name, 0, owl.closed_eyes, False)
    api.key_visibility(name, 22, owl.closed_eyes, True)
    api.key_visibility(name, 24, owl.closed_eyes, False)


def add_animations(api: Any, owl: Owl) -> None:
    add_idle(api, owl)
    add_think(api, owl)
    add_celebrate(api, owl)
    add_oops(api, owl)


def main() -> None:
    from chareditor.api.editor import EditorApi

    api = EditorApi()
    owl = build_owl(api)
    add_animations(api, owl)

    OUT.mkdir(parents=True, exist_ok=True)
    api.save_project(str(OUT / "owl.chrproj"), overwrite=True)
    api.export_svg(str(OUT / "owl.svg"))
    api.export_sprites(str(OUT), "owl", format="gif", background="#ffffff")
    api.export_sprites(str(OUT), "owl-transparent", format="apng")
    api.export_sprites(str(OUT), "owl-godot", format="godot")
    (OUT / "preview-rest.png").write_bytes(api.render_preview(max_size=900).data)
    (OUT / "preview-bones.png").write_bytes(api.render_preview(show_bones=True, max_size=900).data)
    for name in ("idle", "think", "celebrate", "oops"):
        strip = api.render_animation(name, max_size=1600)
        (OUT / f"preview-{name}.png").write_bytes(strip.data)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
