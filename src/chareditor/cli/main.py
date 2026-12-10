"""Command line for build pipelines: inspect, render and export projects.

Editing stays in the app and the MCP server; this only reads projects.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from chareditor.api import EditorApi
from chareditor.export.sprites import FORMATS


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chareditor-cli", description="Inspect, render and export Character Editor projects."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    info = commands.add_parser("info", help="print the project as JSON")
    info.add_argument("project")
    info.add_argument("--detail", choices=("full", "outline"), default="full")

    render = commands.add_parser("render", help="write one PNG")
    render.add_argument("project")
    render.add_argument("-o", "--output", required=True, help="PNG file")
    render.add_argument("--animation", help="animation to show (default: the rest pose)")
    render.add_argument("--frame", type=float, default=0.0)
    render.add_argument("--scale", type=float, default=1.0, help="pixels per document unit")

    svg = commands.add_parser("svg", help="write an SVG")
    svg.add_argument("project")
    svg.add_argument("-o", "--output", required=True, help="SVG file")
    svg.add_argument("--animation", help="animation to show (default: the rest pose)")
    svg.add_argument("--frame", type=float, default=0.0)
    svg.add_argument("--text-to-path", action="store_true", help="write texts as outlines")

    inspect = commands.add_parser("inspect", help="print what an exported image holds")
    inspect.add_argument("image")

    export = commands.add_parser("export", help="export animations for a game")
    export.add_argument("project")
    export.add_argument("-o", "--output", required=True, help="output folder")
    export.add_argument("--format", choices=FORMATS, default="godot")
    export.add_argument("--name", help="base file name (default: the project's)")
    export.add_argument(
        "--animation", action="append", help="animation to export, repeatable (default: all)"
    )
    export.add_argument("--scale", type=float, default=1.0, help="pixels per document unit")
    export.add_argument("--page", action="store_true", help="use the whole page, not the art")
    export.add_argument("--padding", type=int, default=2, help="pixels around the art")
    export.add_argument("--spacing", type=int, default=2, help="pixels between sheet cells")
    export.add_argument("--columns", type=int, default=0, help="sheet columns (0: about square)")
    export.add_argument("--first", type=int, default=0, help="first frame of the range")
    export.add_argument("--last", type=int, help="last frame of the range (default: the last)")
    export.add_argument(
        "--count", type=int, default=0, help="images to take from the range, evenly spread"
    )
    export.add_argument(
        "--only", action="append", help="export only this object, fitted; repeatable"
    )
    export.add_argument("--background", help="colour behind the art, like #ffffff")
    return parser


def _run(api: EditorApi, args: argparse.Namespace) -> dict[str, Any]:
    if args.command == "info":
        return api.get_summary(args.detail)
    if args.command == "render":
        return api.export_png(args.output, args.animation, args.frame, args.scale)
    if args.command == "svg":
        return api.export_svg(args.output, args.animation, args.frame, args.text_to_path)
    assert api.session.path is not None
    return api.export_sprites(
        args.output,
        args.name or api.session.path.stem,
        args.format,
        args.animation,
        args.scale,
        not args.page,
        args.padding,
        args.spacing,
        args.columns,
        args.first,
        args.last,
        args.count,
        args.only,
        None,
        args.background,
    )


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        api = EditorApi()
        if args.command == "inspect":
            print(json.dumps(api.inspect_image(args.image), indent=2))
            return 0
        api.open_project(args.project)
        result = _run(api, args)
    except (ValueError, OSError) as exc:
        print(f"chareditor-cli: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
