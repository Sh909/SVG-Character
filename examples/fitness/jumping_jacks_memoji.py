"""Jumping jacks with the Memoji-like character (an experiment; the app uses the flat one).

    uv run python examples/fitness/jumping_jacks_memoji.py

Writes ``examples/fitness/jumping-jacks-memoji/``.
"""

from __future__ import annotations

from pathlib import Path

from character import symmetric_pose
from character_memoji import build_memoji_character

from chareditor.api.editor import EditorApi

OUT = Path(__file__).resolve().parent / "jumping-jacks-memoji"
ANIMATION = "jumping_jacks"


def main() -> None:
    api = EditorApi()
    character = build_memoji_character(api)

    api.create_animation(ANIMATION, fps=20, length=20, loop=True, close_loop=True)

    def pose(head: float = 0, **limbs: float) -> dict[str, dict[str, float]]:
        return {**symmetric_pose(**limbs), "head": {"rotation": head}}

    closed = pose()
    lift = pose(head=-3, arm=85, forearm=10, leg=9, shin=3, hips_y=-20)
    # A wide V: with a big head and short arms, the hands must stay clear of the face.
    opened = pose(head=2, arm=125, forearm=27, leg=16, shin=6, hips_y=4)
    open_dip = pose(head=3, arm=121, forearm=25, leg=16, shin=6, hips_y=7)
    closed_dip = pose(head=1, hips_y=3)
    keys = ((0, closed), (3, lift), (6, opened), (8, open_dip), (10, opened), (13, lift),
            (16, closed_dip), (18, closed))  # fmt: skip
    for frame, bones in keys:
        api.key_bones(ANIMATION, frame, bones)
    for frame, opacity in ((0, 1.0), (3, 0.4), (6, 1.0), (10, 1.0), (13, 0.4), (16, 1.0)):
        api.key_property(ANIMATION, frame, [character.shadow], opacity=opacity)
    # A blink while landing open.
    api.key_visibility(ANIMATION, 0, character.closed_eyes, False)
    api.key_visibility(ANIMATION, 8, character.closed_eyes, True)
    api.key_visibility(ANIMATION, 10, character.closed_eyes, False)

    OUT.mkdir(parents=True, exist_ok=True)
    api.save_project(str(OUT / "jumping-jacks-memoji.chrproj"), overwrite=True)
    api.export_svg(str(OUT / "jumping-jacks-memoji.svg"))
    api.export_sprites(str(OUT), "jumping-jacks-memoji", format="gif", background="#ffffff")
    api.export_sprites(str(OUT), "jumping-jacks-memoji-transparent", format="apng")
    previews = {
        "rest": api.render_preview(max_size=900),
        "face": api.render_preview(region=[130, 30, 140, 150], max_size=700),
        "strip": api.render_animation(ANIMATION, max_size=1600),
    }
    for name, image in previews.items():
        (OUT / f"preview-{name}.png").write_bytes(image.data)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
