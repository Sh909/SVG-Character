"""Build the first conquest assets (footman, house) and write projects and previews.

    uv run python examples/conquest/build_preview.py [OUT]

OUT defaults to ``examples/conquest/out``. Writes, per faction, ``footman_<faction>.chrproj`` and
``house_<faction>.chrproj``, plus preview PNGs: the footman at rest, its animations, the house
levels, every faction, the assets on the meadow at game size and in grey (the readability check
of the spec, section 8).
"""

from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Any

from footman import add_animations, build_footman
from house import LEVELS, add_house_animations, build_house
from palette import FACTIONS, MEADOW
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out"


def _image(png: Any) -> Image.Image:
    return Image.open(io.BytesIO(png.data)).convert("RGBA")


def _export(api: Any, scale: float) -> Image.Image:
    """The page as the game gets it: a transparent PNG at `scale` (0.5 = 1x, 1.0 = 2x)."""
    target = OUT / ".preview.png"
    api.export_png(str(target), scale=scale)
    image = Image.open(target).convert("RGBA")
    image.load()
    target.unlink()
    return image


def _row(images: list[Image.Image], gap: int = 16, background: str | None = None) -> Image.Image:
    width = sum(i.width for i in images) + gap * (len(images) + 1)
    height = max(i.height for i in images) + gap * 2
    sheet = Image.new("RGBA", (width, height), background or (0, 0, 0, 0))
    x = gap
    for image in images:
        sheet.alpha_composite(image, (x, gap + height - gap * 2 - image.height))
        x += image.width + gap
    return sheet


def main() -> None:
    from chareditor.api.editor import EditorApi

    OUT.mkdir(parents=True, exist_ok=True)
    api = EditorApi()

    footmen: dict[str, Image.Image] = {}
    houses: dict[str, list[Image.Image]] = {}
    small_footmen: dict[str, Image.Image] = {}
    small_houses: dict[str, list[Image.Image]] = {}
    for faction in FACTIONS:
        if faction != "neutral":
            build_footman(api, faction)
            add_animations(api)
            api.save_project(str(OUT / f"footman_{faction}.chrproj"), overwrite=True)
            footmen[faction] = _export(api, 4)
            small_footmen[faction] = _export(api, 0.5)
            if faction == "blue":
                (OUT / "footman-bones.png").write_bytes(
                    api.render_preview(show_bones=True, max_size=480).data
                )
                for name in ("walk", "cheer"):
                    strip = api.render_animation(name, columns=8, max_size=1600)
                    (OUT / f"footman-{name}.png").write_bytes(strip.data)
                api.export_sprites(
                    str(OUT), "footman_blue_walk", format="apng", animations=["walk"], scale=4
                )
        build_house(api, faction)
        add_house_animations(api)
        api.save_project(str(OUT / f"house_{faction}.chrproj"), overwrite=True)
        houses[faction] = []
        small_houses[faction] = []
        for level in LEVELS:
            api.show_switch_child(level)
            houses[faction].append(_export(api, 2))
            small_houses[faction].append(_export(api, 0.5))
        api.show_switch_child(LEVELS[0])

    _row([footmen["blue"]]).save(OUT / "footman.png")
    _row(list(footmen.values()), background="#ffffff").save(OUT / "footman-factions.png")
    _row(houses["blue"], background="#ffffff").save(OUT / "house-levels.png")
    _row([h[1] for h in houses.values()], background="#ffffff").save(OUT / "house-factions.png")

    # Readability: the assets at game size (1x = half the design size) on the meadow, and the
    # same scene in grey. Every faction's house at levels 1-3 on the top rows, squads below.
    scene = Image.new("RGBA", (5 * 130 + 20, 3 * 120 + 90), MEADOW.base)
    for col, levels in enumerate(small_houses.values()):
        for row, house in enumerate(levels):
            scene.alpha_composite(house, (10 + col * 130, row * 120 - 10))
    for col, man in enumerate(small_footmen.values()):
        for j in range(4):
            scene.alpha_composite(man, (20 + col * 130 + j * 20, 3 * 120 + 20 + (j % 2) * 8))
    scene.save(OUT / "scene-1x.png")
    ImageOps.grayscale(scene).save(OUT / "scene-grey.png")
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
