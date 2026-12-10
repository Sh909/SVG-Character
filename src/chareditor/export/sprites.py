"""Image and animation export: one image, frames, animated files and sprite sheets.

Every frame is rendered headless (``render/offscreen.py``) with the pose and
visibility the animation has at that frame; the art itself is not touched.

- Area: the page; "content", one rectangle that fits the drawing in every
  frame of every exported animation, so frames line up and the character
  does not jump (found with a quick low-resolution pass over a region three
  times the page size); the same around the selected objects; or a given one.
- Objects: everything, or only the selected ones.
- Frames: a range, and how many images to take from it, evenly spread. An animated
  file or sheet then plays at the speed that keeps the animation's duration.
- Formats:
  * ``gif``, ``apng``, ``webp``: one animated file per animation (``animated.py``).
  * ``svg``: one vector file per frame, ``<base>_<animation>_0001.svg``...
  * ``png``: one PNG per frame, ``<base>_<animation>_0001.png``...
  * ``json``: a sprite sheet per animation plus a JSON in TexturePacker's
    "JSON Hash" layout (``frames`` with ``frame`` rectangles, ``meta``), read
    by Phaser and by importers for most engines.
  * ``godot``: a sprite sheet per animation plus ``<base>.tres``, a Godot 4
    ``SpriteFrames`` resource with every animation (fps and loop included);
    the sheets are referenced by relative path, so keep them next to it.
  * ``unity``: a sprite sheet per animation plus its ``.png.meta`` with the
    texture imported as Sprite (Multiple) and already sliced into
    ``<animation>_<n>`` sprites (pivot at the center).
"""

from __future__ import annotations

import json
import math
import random
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QImage, QPainter

from chareditor.core.animation import Animation
from chareditor.core.document import Document
from chareditor.core.geometry.transform import BBox
from chareditor.core.rig import Display, animation_display, isolated, outside_of
from chareditor.core.style import Color
from chareditor.core.svg.exporter import export_svg
from chareditor.export.animated import MAX_WEBP_SIDE, WRITERS, to_pillow
from chareditor.render.offscreen import MAX_IMAGE_SIDE, render_region
from chareditor.render.qt_path import to_qcolor

FORMATS = ("png", "json", "godot", "unity", "gif", "apng", "webp", "svg")
IMAGE_SUFFIXES = (".png", ".webp", ".svg")
PROBE_SIZE = 384  # pixels of the low-resolution pass that finds the content


@dataclass(frozen=True, slots=True)
class ExportOptions:
    format: str = "godot"
    scale: float = 1.0
    fit_content: bool = True  # else the page
    padding: int = 2  # transparent pixels around the content
    spacing: int = 2  # pixels between sheet cells
    columns: int = 0  # 0 = about square
    area: BBox | None = None  # a fixed rectangle: then fit_content does not count
    selection: tuple[str, ...] = ()  # the selected objects, for the next two
    fit_selection: bool = False  # the area fits them in every frame
    only_selection: bool = False  # the rest is hidden
    first_frame: int = 0
    last_frame: int | None = None  # None = the animation's last
    frame_count: int = 0  # images to take from the range, evenly spread; 0 = every frame
    background: Color | None = None  # None = transparent
    text_to_path: bool = False  # SVG


class ExportError(ValueError):
    """Nothing to export or bad options (message for the user)."""


def safe_name(name: str) -> str:
    """File-system friendly version of an animation or file name."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", name.strip()).strip("_")
    return cleaned or "animation"


# --- rendering ------------------------------------------------------------------------


def alpha_bounds(image: QImage) -> QRect | None:
    """Smallest rectangle holding every non-transparent pixel (None if empty)."""
    image = image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    width, height, stride = image.width(), image.height(), image.bytesPerLine()
    data = bytes(image.constBits())
    left, right, top, bottom = width, -1, height, -1
    for y in range(height):
        alpha = data[y * stride : y * stride + 4 * width][3::4]  # BGRA in memory
        stripped = alpha.lstrip(b"\0")
        if not stripped:
            continue
        top = min(top, y)
        bottom = y
        left = min(left, width - len(stripped))
        right = max(right, len(alpha.rstrip(b"\0")) - 1)
    if right < 0:
        return None
    return QRect(left, top, right - left + 1, bottom - top + 1)


def _frame_range(animation: Animation, options: ExportOptions) -> tuple[int, int]:
    last_frame = animation.length - 1
    last = last_frame if options.last_frame is None else min(options.last_frame, last_frame)
    return max(0, min(options.first_frame, last)), last


def frames_of(animation: Animation, options: ExportOptions) -> list[int]:
    """The frames to export of ``animation``: the range, or that many evenly spread in it. A loop
    leaves out the end of its range, so the step from the last image back to the first is like
    any other; if it kept the end, which nearly repeats the start, the loop would stutter. An
    animation that plays once keeps its first and last, where it ends being what matters."""
    first, last = _frame_range(animation, options)
    span = last - first + 1
    count = span if options.frame_count <= 0 else min(options.frame_count, span)
    if count == span:
        return list(range(first, last + 1))
    if count == 1:
        return [first]
    if animation.loop:
        return [first + k * span // count for k in range(count)]
    return [first + round(k * (span - 1) / (count - 1)) for k in range(count)]


def played_at(animation: Animation, frames: list[int], options: ExportOptions) -> Animation:
    """``animation`` at the speed that gives ``frames`` the time their range takes."""
    first, last = _frame_range(animation, options)
    span = last - first + 1
    if len(frames) == span:
        return animation
    return replace(animation, fps=animation.fps * len(frames) / span)


def _fit_displays(doc: Document, displays: list[Display | None]) -> BBox | None:
    region = BBox(-doc.width, -doc.height, 3 * doc.width, 3 * doc.height)
    probe = PROBE_SIZE / max(region.width, region.height)
    found: BBox | None = None
    for display in displays:
        bounds = alpha_bounds(render_region(doc, region, probe, display))
        if bounds is None:
            continue
        # One probe pixel of margin: thin parts may fall between samples.
        box = BBox(
            region.x + (bounds.x() - 1) / probe,
            region.y + (bounds.y() - 1) / probe,
            (bounds.width() + 2) / probe,
            (bounds.height() + 2) / probe,
        )
        found = box if found is None else found.united(box)
    return found


def content_rect(doc: Document, animations: list[Animation]) -> BBox | None:
    """Document rectangle that holds the drawing in every frame."""
    displays: list[Display | None] = [
        animation_display(doc, animation, frame)
        for animation in animations
        for frame in range(animation.length)
    ]
    found = _fit_displays(doc, displays)
    return found if found is not None else BBox(0.0, 0.0, doc.width, doc.height)


def visible_area(
    doc: Document,
    display: Display | None = None,
    selection: tuple[str, ...] = (),
    scale: float = 1.0,
) -> BBox | None:
    """Exactly what the drawing covers as ``display`` shows it, or only the ``selection``, snapped
    to whole pixels at ``scale``. None if nothing shows."""
    shown = isolated(doc, display or Display(), selection) if selection else display
    rough = _fit_displays(doc, [shown])
    if rough is None:
        return None
    rect = _snapped(rough, scale)
    bounds = alpha_bounds(render_region(doc, rect, scale, shown))
    if bounds is None:
        return None
    return BBox(
        rect.x + bounds.x() / scale,
        rect.y + bounds.y() / scale,
        bounds.width() / scale,
        bounds.height() / scale,
    )


def _snapped(rect: BBox, scale: float) -> BBox:
    """``rect`` grown to whole output pixels."""
    s = scale
    x0, y0 = math.floor(rect.x * s) / s, math.floor(rect.y * s) / s
    x1, y1 = math.ceil(rect.right * s) / s, math.ceil(rect.bottom * s) / s
    return BBox(x0, y0, x1 - x0, y1 - y0)


def _fit_rect(displays: list[Display | None], doc: Document, options: ExportOptions) -> BBox:
    rect = _fit_displays(doc, displays) or BBox(0.0, 0.0, doc.width, doc.height)
    pad = options.padding / options.scale
    return _snapped(
        BBox(rect.x - pad, rect.y - pad, rect.width + 2 * pad, rect.height + 2 * pad),
        options.scale,
    )


def _content_of(frames: list[list[QImage]], padding: int) -> QRect | None:
    """The union of the frames' non-transparent pixels plus ``padding``."""
    union: QRect | None = None
    for images in frames:
        for image in images:
            bounds = alpha_bounds(image)
            if bounds is not None:
                union = bounds if union is None else union.united(bounds)
    if union is None or not frames or not frames[0]:
        return None
    return union.adjusted(-padding, -padding, padding, padding).intersected(frames[0][0].rect())


def _on_background(image: QImage, color: Color) -> QImage:
    result = QImage(image.size(), QImage.Format.Format_ARGB32_Premultiplied)
    result.fill(to_qcolor(color))
    painter = QPainter(result)
    painter.drawImage(0, 0, image)
    painter.end()
    return result


def pack_sheet(
    frames: list[QImage], columns: int = 0, spacing: int = 0
) -> tuple[QImage, list[QRect]]:
    """Frames in a grid (row by row); returns the sheet and each frame's cell."""
    if not frames:
        raise ExportError("No frames to pack")
    w, h = frames[0].width(), frames[0].height()
    cols = columns if columns > 0 else math.ceil(math.sqrt(len(frames)))
    cols = min(cols, len(frames))
    rows = math.ceil(len(frames) / cols)
    sheet = QImage(cols * w + (cols - 1) * spacing, rows * h + (rows - 1) * spacing,
                   QImage.Format.Format_ARGB32_Premultiplied)  # fmt: skip
    if sheet.isNull() or max(sheet.width(), sheet.height()) > MAX_IMAGE_SIDE:
        raise ExportError("The sprite sheet would be too big: use a smaller scale or fewer frames")
    sheet.fill(Qt.GlobalColor.transparent)
    cells: list[QRect] = []
    painter = QPainter(sheet)
    try:
        for i, frame in enumerate(frames):
            cell = QRect((i % cols) * (w + spacing), (i // cols) * (h + spacing), w, h)
            painter.drawImage(cell.topLeft(), frame)
            cells.append(cell)
    finally:
        painter.end()
    return sheet, cells


# --- writers --------------------------------------------------------------------------


def _save(image: QImage, path: Path) -> Path:
    if not image.save(str(path), "PNG"):
        raise ExportError(f"Could not write {path}")
    return path


def _texturepacker_json(animation: Animation, sheet_name: str, sheet: QImage,
                        cells: list[QRect]) -> dict[str, object]:  # fmt: skip
    name = safe_name(animation.name)
    frames = {
        f"{name}_{i:04d}": {
            "frame": {"x": c.x(), "y": c.y(), "w": c.width(), "h": c.height()},
            "rotated": False,
            "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": c.width(), "h": c.height()},
            "sourceSize": {"w": c.width(), "h": c.height()},
            "duration": round(1000 / animation.fps) if animation.fps > 0 else 0,
        }
        for i, c in enumerate(cells)
    }
    return {
        "frames": frames,
        "meta": {
            "app": "Character Editor",
            "image": sheet_name,
            "format": "RGBA8888",
            "size": {"w": sheet.width(), "h": sheet.height()},
            "scale": "1",
            "frameTags": [
                {"name": animation.name, "from": 0, "to": len(cells) - 1, "direction": "forward"}
            ],
            "fps": animation.fps,
            "loop": animation.loop,
        },
    }


def _godot_string(text: str) -> str:
    """``text`` escaped for a quoted string in a Godot text resource."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def godot_sprite_frames(sheets: list[tuple[Animation, str, list[QRect]]]) -> str:
    """Godot 4 ``SpriteFrames`` text resource for packed sheets."""
    ext_lines: list[str] = []
    sub_lines: list[str] = []
    anim_entries: list[str] = []
    sub_count = 0
    for index, (animation, sheet_name, cells) in enumerate(sheets, start=1):
        ext_id = f"{index}_{safe_name(animation.name)}"
        ext_lines.append(f'[ext_resource type="Texture2D" path="{sheet_name}" id="{ext_id}"]')
        frames: list[str] = []
        for cell in cells:
            sub_count += 1
            sub_id = f"AtlasTexture_{sub_count}"
            sub_lines.append(
                f'[sub_resource type="AtlasTexture" id="{sub_id}"]\n'
                f'atlas = ExtResource("{ext_id}")\n'
                f"region = Rect2({cell.x()}, {cell.y()}, {cell.width()}, {cell.height()})"
            )
            frames.append(f'{{\n"duration": 1.0,\n"texture": SubResource("{sub_id}")\n}}')
        anim_entries.append(
            "{\n"
            f'"frames": [{", ".join(frames)}],\n'
            f'"loop": {"true" if animation.loop else "false"},\n'
            f'"name": &"{_godot_string(animation.name)}",\n'
            f'"speed": {float(animation.fps)}\n'
            "}"
        )
    steps = len(ext_lines) + len(sub_lines) + 1
    parts = [
        f'[gd_resource type="SpriteFrames" load_steps={steps} format=3]',
        "\n".join(ext_lines),
        "\n\n".join(sub_lines),
        f"[resource]\nanimations = [{', '.join(anim_entries)}]",
    ]
    return "\n\n".join(parts) + "\n"


def unity_meta(animation: Animation, sheet: QImage, cells: list[QRect],
               rng: random.Random | None = None) -> str:  # fmt: skip
    """``.png.meta`` importing the sheet as Sprite (Multiple), sliced in cells.

    Unity's sprite rectangles count y from the bottom of the texture.
    """
    rng = rng or random.Random()
    name = safe_name(animation.name)
    sprites: list[str] = []
    table: list[str] = []
    for i, cell in enumerate(cells):
        sprite_name = f"{name}_{i}"
        internal_id = rng.randrange(1, 2**62)
        y = sheet.height() - cell.y() - cell.height()
        sprites.append(
            f"""    - serializedVersion: 2
      name: {sprite_name}
      rect:
        serializedVersion: 2
        x: {cell.x()}
        y: {y}
        width: {cell.width()}
        height: {cell.height()}
      alignment: 0
      pivot: {{x: 0.5, y: 0.5}}
      border: {{x: 0, y: 0, z: 0, w: 0}}
      outline: []
      physicsShape: []
      tessellationDetail: 0
      bones: []
      spriteID: {rng.getrandbits(128):032x}
      internalID: {internal_id}
      vertices: []
      indices:
      edges: []
      weights: []"""
        )
        table.append(f"      {sprite_name}: {internal_id}")
    return f"""fileFormatVersion: 2
guid: {rng.getrandbits(128):032x}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 12
  mipmaps:
    enableMipMap: 0
  isReadable: 0
  textureSettings:
    serializedVersion: 2
    filterMode: 1
    aniso: 1
    mipBias: 0
    wrapU: 1
    wrapV: 1
    wrapW: 1
  alphaUsage: 1
  alphaIsTransparency: 1
  textureType: 8
  textureShape: 1
  spriteMode: 2
  spriteExtrude: 1
  spriteMeshType: 1
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: 100
  spriteSheet:
    serializedVersion: 2
    sprites:
{chr(10).join(sprites)}
    outline: []
    physicsShape: []
    bones: []
    spriteID:
    internalID: 0
    vertices: []
    indices:
    edges: []
    weights: []
    secondaryTextures: []
    nameFileIdTable:
{chr(10).join(table)}
  spritePackingTag:
  pSDRemoveMatte: 0
  userData:
  assetBundleName:
  assetBundleVariant:
"""


def export_animations(
    doc: Document,
    animations: list[Animation],
    folder: str | Path,
    base_name: str,
    options: ExportOptions,
) -> list[Path]:
    """Write ``animations`` in ``options.format``; returns the files written."""
    if not animations:
        raise ExportError("Choose at least one animation to export")
    if options.format not in FORMATS:
        raise ExportError(f"Unknown format {options.format!r}")
    if options.scale <= 0:
        raise ExportError("The scale must be positive")
    if (options.fit_selection or options.only_selection) and not options.selection:
        raise ExportError("Select the objects to export first")
    if options.area is not None and (options.area.width <= 0 or options.area.height <= 0):
        raise ExportError("The area to export has no size")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    base = safe_name(base_name)
    chosen = [(a, frames_of(a, options)) for a in animations]

    def shown(animation: Animation, frame: int) -> Display:
        display = animation_display(doc, animation, frame)
        return isolated(doc, display, options.selection) if options.only_selection else display

    def of_selection(animation: Animation, frame: int) -> Display:
        return isolated(doc, animation_display(doc, animation, frame), options.selection)

    # What decides the area: the selection in every frame, or all that is shown.
    fit = of_selection if options.fit_selection else shown
    fitted = options.area is None and (options.fit_selection or options.fit_content)
    if options.area is not None:
        rect = _snapped(options.area, options.scale)
    elif fitted:
        rect = _fit_rect([fit(a, f) for a, frames in chosen for f in frames], doc, options)
    else:
        rect = BBox(0.0, 0.0, doc.width, doc.height)

    def render(display_of: object) -> list[list[QImage]]:
        return [
            [render_region(doc, rect, options.scale, display_of(a, f)) for f in frames]  # type: ignore[operator]
            for a, frames in chosen
        ]

    rendered = render(shown)
    if fitted:
        guide = render(fit) if fit is not shown else rendered
        area = _content_of(guide, options.padding)
        if area is not None:
            s = options.scale
            rect = BBox(
                rect.x + area.x() / s, rect.y + area.y() / s, area.width() / s, area.height() / s
            )
            rendered = [[image.copy(area) for image in images] for images in rendered]
    if options.background is not None:
        rendered = [[_on_background(i, options.background) for i in images] for images in rendered]
    if options.format == "svg":
        return _write_svg_frames(doc, chosen, folder, base, rect, options, shown)
    written: list[Path] = []
    sheets: list[tuple[Animation, str, list[QRect]]] = []
    for (original, numbers), frames in zip(chosen, rendered, strict=True):
        animation = played_at(original, numbers, options)
        stem = f"{base}_{safe_name(animation.name)}"
        if options.format in WRITERS:
            written.append(_write_animated(frames, folder, stem, animation, options.format))
            continue
        if options.format == "png":
            for i, image in enumerate(frames, start=1):
                written.append(_save(image, folder / f"{stem}_{i:04d}.png"))
            continue
        sheet, cells = pack_sheet(frames, options.columns, options.spacing)
        sheet_path = _save(sheet, folder / f"{stem}.png")
        written.append(sheet_path)
        if options.format == "json":
            data = _texturepacker_json(animation, sheet_path.name, sheet, cells)
            json_path = folder / f"{stem}.json"
            json_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            written.append(json_path)
        elif options.format == "unity":
            meta_path = folder / f"{sheet_path.name}.meta"
            meta_path.write_text(unity_meta(animation, sheet, cells), encoding="utf-8")
            written.append(meta_path)
        else:
            sheets.append((animation, sheet_path.name, cells))
    if options.format == "godot":
        tres = folder / f"{base}.tres"
        tres.write_text(godot_sprite_frames(sheets), encoding="utf-8")
        written.append(tres)
    return written


def _write_animated(
    frames: list[QImage], folder: Path, stem: str, animation: Animation, format_name: str
) -> Path:
    suffix, write = WRITERS[format_name]
    if format_name == "webp" and max(frames[0].width(), frames[0].height()) > MAX_WEBP_SIDE:
        raise ExportError(f"WebP images can be up to {MAX_WEBP_SIDE} pixels: use a smaller scale")
    path = folder / f"{stem}{suffix}"
    try:
        write(frames, path, animation.fps, animation.loop)
    except OSError as exc:
        raise ExportError(f"Could not write {path}: {exc}") from exc
    return path


def _write_svg_frames(
    doc: Document,
    chosen: list[tuple[Animation, list[int]]],
    folder: Path,
    base: str,
    rect: BBox,
    options: ExportOptions,
    shown: Callable[[Animation, int], Display],
) -> list[Path]:
    omit = outside_of(doc, options.selection) if options.only_selection else frozenset()
    written = []
    for animation, frames in chosen:
        stem = f"{base}_{safe_name(animation.name)}"
        for i, frame in enumerate(frames, start=1):
            path = folder / f"{stem}_{i:04d}.svg"
            export_svg(
                doc,
                path,
                text_to_path=options.text_to_path,
                display=shown(animation, frame),
                area=rect,
                scale=options.scale,
                omit=omit,
            )
            written.append(path)
    return written


def export_image(
    doc: Document,
    path: str | Path,
    display: Display | None = None,
    area: BBox | None = None,
    scale: float = 1.0,
    only: tuple[str, ...] = (),
    background: Color | None = None,
    text_to_path: bool = False,
) -> Path:
    """Write one image of ``area`` (default: the page), as ``display`` shows the document, in the
    format of the file's extension (``IMAGE_SUFFIXES``). ``only`` hides everything but those
    objects. An SVG stays vector, so a background does not go in it."""
    target = Path(path)
    suffix = target.suffix.lower()
    if suffix not in IMAGE_SUFFIXES:
        raise ExportError(f"The file must end in {', '.join(IMAGE_SUFFIXES)}")
    if scale <= 0:
        raise ExportError("The scale must be positive")
    rect = area or BBox(0.0, 0.0, doc.width, doc.height)
    if rect.width <= 0 or rect.height <= 0:
        raise ExportError("The area to export has no size")
    target.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".svg":
        omit = outside_of(doc, only) if only else frozenset()
        shown = isolated(doc, display or Display(), only) if only else display
        export_svg(
            doc, target, text_to_path=text_to_path, display=shown, area=rect, scale=scale, omit=omit
        )
        return target
    shown = isolated(doc, display or Display(), only) if only else display
    image = render_region(doc, rect, scale, shown)
    if background is not None:
        image = _on_background(image, background)
    if suffix == ".webp":
        if max(image.width(), image.height()) > MAX_WEBP_SIDE:
            raise ExportError(
                f"WebP images can be up to {MAX_WEBP_SIDE} pixels: use a smaller scale"
            )
        to_pillow(image).save(target, format="WEBP", lossless=True)
        return target
    return _save(image, target)
