"""Jumping jacks: builds the fitness character and its animation, then saves and exports.

    uv run python examples/fitness/jumping_jacks.py

Writes ``examples/fitness/jumping-jacks/``: the ``.chrproj`` project, an SVG at rest, a GIF on
white, a transparent APNG and previews.
"""

from __future__ import annotations

from pathlib import Path

from character import build_character, symmetric_pose

from chareditor.api.editor import EditorApi

OUT = Path(__file__).resolve().parent / "jumping-jacks"
ANIMATION = "jumping_jacks"


def main() -> None:
    api = EditorApi()
    character = build_character(api)

    # One jumping jack in 20 frames at 20 fps: closed, jump, open, jump, closed.
    api.create_animation(ANIMATION, fps=20, length=20, loop=True, close_loop=True)
    closed = symmetric_pose()
    lift = symmetric_pose(arm=80, forearm=10, leg=8, shin=3, hips_y=-18)  # in the air
    opened = symmetric_pose(arm=150, forearm=22, leg=15, shin=6, hips_y=5)  # feet on the floor
    open_dip = symmetric_pose(arm=146, forearm=20, leg=15, shin=6, hips_y=8)  # knees give
    closed_dip = symmetric_pose(hips_y=3)
    keys = ((0, closed), (3, lift), (6, opened), (8, open_dip), (10, opened), (13, lift),
            (16, closed_dip), (18, closed))  # fmt: skip
    for frame, bones in keys:
        api.key_bones(ANIMATION, frame, bones)
    # The shadow fades while the feet are off the floor.
    for frame, opacity in ((0, 1.0), (3, 0.45), (6, 1.0), (10, 1.0), (13, 0.45), (16, 1.0)):
        api.key_property(ANIMATION, frame, [character.shadow], opacity=opacity)

    OUT.mkdir(parents=True, exist_ok=True)
    api.save_project(str(OUT / "jumping-jacks.chrproj"), overwrite=True)
    api.export_svg(str(OUT / "jumping-jacks.svg"))
    api.export_sprites(str(OUT), "jumping-jacks", format="gif", background="#ffffff")
    api.export_sprites(str(OUT), "jumping-jacks-transparent", format="apng")
    previews = {
        "rest": api.render_preview(show_bones=True, max_size=600),
        "strip": api.render_animation(ANIMATION, max_size=1600),
    }
    for name, image in previews.items():
        (OUT / f"preview-{name}.png").write_bytes(image.data)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
