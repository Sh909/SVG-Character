"""Build every exercise of ``exercises.py`` as a transparent APNG (flat style).

    uv run python examples/fitness/build_all.py OUT_DIR [--style flat|memoji] [--only slug ...]
                                [--preview DIR] [--projects DIR] [--check]

Every animation has the same canvas, scale and floor line, so they line up in the app. With
``--preview`` it also writes a strip of sampled frames per exercise (to check them by eye), and
with ``--projects`` the ``.chrproj`` of each one (to open and edit in the editor). ``--check``
prints the anatomy and contact problems ``posing.check`` finds, and builds nothing.
"""

from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

from character import build_character
from character_side import build_side_character
from exercises import EXERCISES, MAT, Exercise
from memoji_fitness import build_memoji_front, build_memoji_side
from posing import FLOOR, Rig, check, frames, key_animation

from chareditor.api.editor import EditorApi

REGION = [-80.0, -40.0, 560.0, 490.0]  # x, y, width, height of every animation
SCALE = 2.0  # @2x for iOS: 1120 x 980 pixels


BUILDERS = {
    "flat": {"front": build_character, "side": build_side_character},
    "memoji": {"front": build_memoji_front, "side": build_memoji_side},
}


def build(api: EditorApi, ex: Exercise, style: str = "flat") -> None:
    character = BUILDERS[style][ex.view](api)
    rig = Rig(api)
    poses = frames(rig, ex.keys(rig), ex.length)
    behind: list[str] = []
    for make in ex.props:
        behind += make(api)
    shadow: str | None = character.shadow
    if ex.floor == "mat":
        mat = api.create_rect(-60, FLOOR - 3, 520, 9, rx=4.5, ry=4.5, name="mat",
                              style={"fill": MAT, "stroke": "none"})["id"]  # fmt: skip
        behind.append(mat)
    if ex.floor != "shadow":
        api.delete([character.shadow])
        shadow = None
    else:  # under the feet of the first pose
        solved = rig.solve(poses[0])
        feet = [solved.tips[n][0] for n in solved.tips if n.startswith(("shin", "foot"))]
        api.set_geometry(character.shadow, {"cx": sum(feet) / len(feet)})
    if ex.behind:
        api.reorder(ex.behind, "back")
    if behind:
        api.reorder(behind, "back")
    key_animation(api, rig, ex.slug, poses, ex.fps, shadow)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--projects", type=Path)
    parser.add_argument("--style", choices=sorted(BUILDERS), default="flat")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    chosen = [e for e in EXERCISES if not args.only or e.slug in args.only]
    api = EditorApi()
    if args.check:
        for ex in chosen:
            BUILDERS[args.style][ex.view](api)
            rig = Rig(api)
            poses = frames(rig, ex.keys(rig), ex.length)
            for line in check(rig, poses, ex.view == "side", ex.floor == "mat", ex.allow):
                print(f"{ex.slug}: {line}")
        return
    args.out.mkdir(parents=True, exist_ok=True)
    for ex in chosen:
        build(api, ex, args.style)
        with tempfile.TemporaryDirectory() as tmp:
            result = api.export_sprites(tmp, ex.slug, format="apng", animations=[ex.slug],
                                        region=REGION, scale=SCALE)  # fmt: skip
            made = next(Path(tmp).glob("*.png"))
            shutil.move(made, args.out / f"{ex.slug}.png")
        if args.preview:
            args.preview.mkdir(parents=True, exist_ok=True)
            count = min(ex.length, 8)
            sample = sorted({round(i * (ex.length - 1) / (count - 1)) for i in range(count)})
            strip = api.render_animation(ex.slug, frames=sample, columns=len(sample),
                                         region=REGION, max_size=1600)  # fmt: skip
            (args.preview / f"{ex.slug}.png").write_bytes(strip.data)
        if args.projects:
            args.projects.mkdir(parents=True, exist_ok=True)
            api.save_project(str(args.projects / f"{ex.slug}.chrproj"), overwrite=True)
        print(f"{ex.slug}: {len(result.get('files', [])) or 1} file(s)", flush=True)


if __name__ == "__main__":
    main()
