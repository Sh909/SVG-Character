"""Project, inspection and export tools."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtCore import QBuffer, QIODevice, QPoint
from PySide6.QtGui import QColor, QImage, QPainter

from chareditor.api.base import ApiBase, ApiError, tool
from chareditor.api.summary import document_summary, node_details
from chareditor.core.animation import Animation
from chareditor.core.geometry.transform import BBox
from chareditor.core.project.serializer import ProjectFormatError
from chareditor.core.rig import (
    Display,
    animation_display,
    isolated,
    outside_of,
    posed_display,
)
from chareditor.core.style import Color
from chareditor.core.svg.exporter import export_svg as write_svg
from chareditor.core.svg.importer import SvgImportError
from chareditor.export.animated import read_image_frames, read_image_info
from chareditor.export.sprites import (
    FORMATS,
    ExportOptions,
    export_animations,
    frames_of,
    pack_sheet,
    visible_area,
)
from chareditor.render.bones import draw_skeleton
from chareditor.render.offscreen import ImageTooBigError, render_region

PREVIEW_BACKGROUND = QColor(216, 216, 216)
DEFAULT_PREVIEW_SIZE = 768
MAX_PREVIEW_SIZE = 2048
MAX_STRIP_FRAMES = 16
STRIP_GAP = 2


@dataclass(frozen=True, slots=True)
class PngImage:
    """A rendered image; the MCP server sends it as image content."""

    data: bytes
    width: int
    height: int


def _labelled_strip(arts: list[QImage], frames: list[int], cols: int) -> PngImage:
    """Frames side by side on grey, each with its number."""
    art, cells = pack_sheet(arts, cols, STRIP_GAP)
    image = QImage(art.size(), QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(PREVIEW_BACKGROUND)
    painter = QPainter(image)
    try:
        painter.drawImage(0, 0, art)
        painter.setPen(QColor(0, 0, 0))
        for frame, cell in zip(frames, cells, strict=True):
            painter.drawRect(cell)
            painter.drawText(cell.topLeft() + QPoint(4, 14), str(frame))
    finally:
        painter.end()
    return PngImage(_png_bytes(image), image.width(), image.height())


def _png_bytes(image: QImage) -> bytes:
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data().data())


class ProjectTools(ApiBase):
    def _result_state(self) -> dict[str, Any]:
        session = self.session
        return {
            "path": str(session.path) if session.path is not None else None,
            "modified": session.is_modified(),
            "can_undo": session.history.undo_label() or None,
            "can_redo": session.history.redo_label() or None,
        }

    def _check_unsaved(self, discard: bool) -> None:
        if not self.session.is_modified():
            return
        if self.live:
            raise ApiError(
                "The app holds the user's unsaved changes, which cannot be dropped from here: "
                "call save_project, or ask the user to save or discard them"
            )
        if not discard:
            raise ApiError(
                "The project has unsaved changes: call save_project first, or pass "
                "discard_changes=true to lose them"
            )

    @tool
    def new_project(
        self, width: float = 512.0, height: float = 512.0, discard_changes: bool = False
    ) -> dict[str, Any]:
        """Start an empty project with one layer. `width` and `height` are the page size
        in document units. Refuses to drop unsaved changes unless `discard_changes`."""
        self._check_unsaved(discard_changes)
        if width <= 0 or height <= 0:
            raise ApiError("The page size must be positive")
        self.session.new_document(width, height)
        return {**self._result_state(), "layer": self.doc.layers()[0].id}

    @tool
    def open_project(self, path: str, discard_changes: bool = False) -> dict[str, Any]:
        """Open a `.chrproj` project, or an `.svg` as a new unsaved project. Returns what
        the SVG import could not read in `warnings`. Refuses to drop unsaved changes unless
        `discard_changes`."""
        self._check_unsaved(discard_changes)
        target = Path(path).expanduser().resolve()
        if not target.is_file():
            raise ApiError(f"No file at {target}")
        try:
            warnings = self.session.open(target)
        except (ProjectFormatError, SvgImportError) as exc:
            raise ApiError(f"Cannot open {target}: {exc}") from exc
        return {**self._result_state(), "warnings": warnings}

    @tool
    def save_project(self, path: str | None = None, overwrite: bool = False) -> dict[str, Any]:
        """Save the project as a `.chrproj` at `path` (default: where it was opened or last
        saved). Replacing any other existing file needs `overwrite`."""
        if path is None:
            if self.session.path is None:
                raise ApiError("The project has no file yet: give a path")
            target = self.session.path
        else:
            target = Path(path).expanduser().resolve()
        if target.suffix.lower() != ".chrproj":
            raise ApiError(f"Project files end in .chrproj, got {target.name}")
        if target.exists() and target != self.session.path and not overwrite:
            raise ApiError(f"{target} already exists: pass overwrite=true to replace it")
        target.parent.mkdir(parents=True, exist_ok=True)
        self.session.save(target)
        return self._result_state()

    @tool
    def undo(self) -> dict[str, Any]:
        """Undo the last edit (one tool call or one `batch` is one step)."""
        if not self.session.history.undo():
            raise ApiError("Nothing to undo")
        return self._result_state()

    @tool
    def redo(self) -> dict[str, Any]:
        """Redo the last undone edit."""
        if not self.session.history.redo():
            raise ApiError("Nothing to redo")
        return self._result_state()

    @tool
    def show_in_app(self, animation: str | None = None, frame: int = 0) -> dict[str, Any]:
        """Show the user `animation` at `frame` in the app, by entering pose mode and moving its
        timeline. Without `animation`, go back to edit mode. Keys are not shown on the canvas
        otherwise. Only works after `connect_to_app`."""
        if not self.live:
            raise ApiError("There is no app to show it in: call connect_to_app first")
        rig = self.session.rig
        rig.set_playing(False)
        if animation is None:
            rig.set_pose_mode(False)
            return {"pose_mode": False}
        shown = self._animation_at(animation, frame)
        rig.set_animation(shown.id)
        rig.set_frame(frame, self.doc)
        rig.set_pose_mode(True)
        return {"pose_mode": True, "animation": shown.id, "frame": frame}

    # --- inspection -----------------------------------------------------------------

    @tool
    def get_summary(self, detail: str = "full") -> dict[str, Any]:
        """The project as a tree: layers, groups and objects with ids, names and page-space
        `bbox` [x, y, width, height]; skeletons with bones; animations with key counts. `detail`
        `"outline"` leaves out styles and bone positions. Use `get_node` for an object's
        geometry and `get_animation` for keys."""
        if detail not in ("full", "outline"):
            raise ApiError("detail must be 'full' or 'outline'")
        return {**self._result_state(), **document_summary(self.doc, detail)}

    @tool
    def get_node(self, ref: str) -> dict[str, Any]:
        """Everything about one object: local `geometry` (the fields `set_geometry` takes),
        full `style`, `transform` matrix [a, b, c, d, e, f], page-space `bbox` and `pivot`."""
        return node_details(self.doc, self.node(ref))

    def _animation_at(self, animation: str, frame: float) -> Animation:
        found = self.animation(animation)
        self._check_frame(found, frame)
        return found

    def _export_display(self, animation: str | None, frame: float) -> Display | None:
        """What exports draw: ``animation`` at ``frame``, or the rest pose."""
        if animation is None:
            return None
        return animation_display(self.doc, self._animation_at(animation, frame), frame)

    @staticmethod
    def _check_frame(animation: Animation, frame: float) -> None:
        if not 0 <= frame < animation.length:
            raise ApiError(
                f"Frame {frame} is outside {animation.name!r} (0 to {animation.length - 1})"
            )

    def _region(self, region: list[float] | None) -> BBox:
        if region is None:
            return BBox(0.0, 0.0, self.doc.width, self.doc.height)
        try:
            x, y, width, height = (float(v) for v in region)
        except (TypeError, ValueError) as exc:
            raise ApiError("region must be [x, y, width, height]") from exc
        if width <= 0 or height <= 0:
            raise ApiError("The region size must be positive")
        return BBox(x, y, width, height)

    @tool
    def render_preview(
        self,
        animation: str | None = None,
        frame: float = 0,
        show_bones: bool = False,
        region: list[float] | None = None,
        max_size: int = DEFAULT_PREVIEW_SIZE,
    ) -> PngImage:
        """Look at the project: a PNG of the page, or of `region` [x, y, width, height], on a
        grey background. With `animation`, as shown at `frame`; else the current pose (see
        `set_pose`). `show_bones` draws the bones with their names. `max_size` is the longest
        side in pixels (at most 2048); smaller images cost less to look at."""
        if not 1 <= max_size <= MAX_PREVIEW_SIZE:
            raise ApiError(f"max_size must be from 1 to {MAX_PREVIEW_SIZE}")
        rect = self._region(region)
        skeletons = list(self.doc.skeletons)
        if animation is not None:
            shown = self._animation_at(animation, frame)
            display = animation_display(self.doc, shown, frame)
            skeletons = [s.with_pose(shown.pose_for(s, frame)) for s in skeletons]
        else:
            display = posed_display(self.doc)
        scale = max_size / max(rect.width, rect.height)
        art = render_region(self.doc, rect, scale, display)
        image = QImage(art.size(), QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(PREVIEW_BACKGROUND)
        painter = QPainter(image)
        try:
            painter.drawImage(0, 0, art)
            if show_bones:
                painter.translate(-rect.x * scale, -rect.y * scale)
                for skeleton in skeletons:
                    draw_skeleton(painter, skeleton, scale)
        finally:
            painter.end()
        return PngImage(_png_bytes(image), image.width(), image.height())

    @tool
    def render_animation(
        self,
        animation: str,
        frames: list[int] | None = None,
        columns: int = 0,
        region: list[float] | None = None,
        max_size: int = DEFAULT_PREVIEW_SIZE,
    ) -> PngImage:
        """Look at a whole animation at once: one PNG with `frames` side by side in order, each
        labelled with its number. By default it samples at most 16 frames, always with the first
        and the last, so a jump when the animation loops shows. `region` as in `render_preview`;
        `columns` 0 makes it about square; `max_size` is the longest side of the whole image."""
        shown = self.animation(animation)
        if not 1 <= max_size <= MAX_PREVIEW_SIZE:
            raise ApiError(f"max_size must be from 1 to {MAX_PREVIEW_SIZE}")
        if frames is None:
            count = min(shown.length, MAX_STRIP_FRAMES)
            last = shown.length - 1
            frames = sorted({round(k * last / max(count - 1, 1)) for k in range(count)})
        if not frames:
            raise ApiError("Give at least one frame")
        for frame in frames:
            self._check_frame(shown, frame)
        rect = self._region(region)
        cols = min(columns if columns > 0 else math.ceil(math.sqrt(len(frames))), len(frames))
        rows = math.ceil(len(frames) / cols)
        scale = max_size / max(cols * rect.width, rows * rect.height)
        arts = [
            render_region(self.doc, rect, scale, animation_display(self.doc, shown, frame))
            for frame in frames
        ]
        return _labelled_strip(arts, frames, cols)

    @tool
    def inspect_image(self, path: str) -> dict[str, Any]:
        """Read an image file on disk, usually one just exported: format, size, how many frames,
        how long each one lasts in milliseconds, whether it loops, whether it has transparency.
        `view_image` shows its frames."""
        try:
            return read_image_info(Path(path).expanduser().resolve())
        except (OSError, ValueError) as exc:
            raise ApiError(f"Could not read {path}: {exc}") from exc

    @tool
    def view_image(
        self,
        path: str,
        frames: list[int] | None = None,
        columns: int = 0,
        max_size: int = DEFAULT_PREVIEW_SIZE,
    ) -> PngImage:
        """Look at the frames of an image file on disk, such as an exported GIF, APNG or WebP, in
        one PNG, each labelled with its number in the file (not its frame in the animation), on
        grey so transparency shows. By default it samples at most 16 frames, always with the first
        and last. `columns` 0 makes it about square;
        `max_size` is the longest side of the whole image."""
        if not 1 <= max_size <= MAX_PREVIEW_SIZE:
            raise ApiError(f"max_size must be from 1 to {MAX_PREVIEW_SIZE}")
        try:
            wanted, arts = read_image_frames(
                Path(path).expanduser().resolve(), frames, MAX_STRIP_FRAMES
            )
        except (OSError, ValueError) as exc:
            raise ApiError(f"Could not read {path}: {exc}") from exc
        cols = min(columns if columns > 0 else math.ceil(math.sqrt(len(arts))), len(arts))
        rows = math.ceil(len(arts) / cols)
        width, height = arts[0].width(), arts[0].height()
        scale = min(1.0, max_size / max(cols * width, rows * height))
        if scale < 1.0:
            arts = [
                a.scaled(max(1, round(width * scale)), max(1, round(height * scale))) for a in arts
            ]
        return _labelled_strip(arts, wanted, cols)

    # --- export ---------------------------------------------------------------------

    @tool
    def export_svg(
        self,
        path: str,
        animation: str | None = None,
        frame: float = 0,
        text_to_path: bool = False,
        region: list[float] | None = None,
        only: list[str] | None = None,
    ) -> dict[str, Any]:
        """Write an SVG at the rest pose, or as `animation` shows at `frame`. `text_to_path`
        writes texts as outlines, so they look the same without the font. `region`
        [x, y, width, height] replaces the page. `only` leaves out all but those objects; with no
        `region` it then fits them, as in `export_png`."""
        target = Path(path).expanduser().resolve()
        display = self._export_display(animation, frame)
        area = self._region(region) if region is not None else None
        ids = tuple(self.node_ids(only)) if only else ()
        shown = isolated(self.doc, display or Display(), ids) if ids else display
        omit = outside_of(self.doc, ids) if ids else frozenset()
        if ids and region is None:
            area = visible_area(self.doc, display, ids)
            if area is None:
                raise ApiError("Those objects show nothing")
        target.parent.mkdir(parents=True, exist_ok=True)
        write_svg(self.doc, target, text_to_path=text_to_path, display=shown, area=area, omit=omit)
        return {"written": [str(target)]}

    @tool
    def export_png(
        self,
        path: str,
        animation: str | None = None,
        frame: float = 0,
        scale: float = 1.0,
        region: list[float] | None = None,
        only: list[str] | None = None,
    ) -> dict[str, Any]:
        """Write one transparent PNG of the page, or of `region` [x, y, width, height], at the
        rest pose or as `animation` shows at `frame`. `scale` is pixels per document unit. `only`
        hides all but those objects; with no `region` it then fits them."""
        if scale <= 0:
            raise ApiError("The scale must be positive")
        target = Path(path).expanduser().resolve()
        display = self._export_display(animation, frame)
        ids = tuple(self.node_ids(only)) if only else ()
        shown = isolated(self.doc, display or Display(), ids) if ids else display
        area = self._region(region)
        if ids and region is None:
            fitted = visible_area(self.doc, display, ids, scale)
            if fitted is None:
                raise ApiError("Those objects show nothing")
            area = fitted
        try:
            image = render_region(self.doc, area, scale, shown)
        except ImageTooBigError as exc:
            raise ApiError(str(exc)) from exc
        target.parent.mkdir(parents=True, exist_ok=True)
        if not image.save(str(target), "PNG"):
            raise ApiError(f"Could not write {target}")
        return {"written": [str(target)], "size": [image.width(), image.height()]}

    @tool
    def export_sprites(
        self,
        folder: str,
        base_name: str,
        format: str = "godot",
        animations: list[str] | None = None,
        scale: float = 1.0,
        fit_content: bool = True,
        padding: int = 2,
        spacing: int = 2,
        columns: int = 0,
        first_frame: int = 0,
        last_frame: int | None = None,
        frame_count: int = 0,
        only: list[str] | None = None,
        region: list[float] | None = None,
        background: str | None = None,
    ) -> dict[str, Any]:
        """Export animations (default: all). `format`: `gif`, `apng`, `webp` (one animated file
        each), `png` or `svg` (numbered frames), `json` (sheet + TexturePacker JSON), `godot`
        (sheet + SpriteFrames .tres), `unity` (sheet + sliced sprite .meta). `first_frame` and
        `last_frame` choose a range; `frame_count` takes that many images from it, evenly spread,
        and animated files and sheets then play at the speed that keeps its duration (0 takes every
        frame). In a looping animation the spread leaves out the end of the range, so the loop does
        not stutter; in one that plays once it keeps the first and the last. The result says which
        frames each animation used. `only` exports just those objects and fits them in every
        frame. `region` [x, y, width, height] fixes the area. Otherwise `fit_content` crops to the
        art instead of the page, keeping `padding` pixels around it. `background` is a colour like
        "#ffffff" (default transparent; a GIF has no soft transparency). `spacing` is the gap
        between sheet cells; `columns` 0 makes the sheet about square."""
        if format not in FORMATS:
            raise ApiError(f"format must be one of {', '.join(FORMATS)}")
        chosen = (
            [self.animation(a) for a in animations]
            if animations is not None
            else list(self.doc.animations)
        )
        ids = tuple(self.node_ids(only)) if only else ()
        options = ExportOptions(
            format,
            scale,
            fit_content,
            padding,
            spacing,
            columns,
            area=self._region(region) if region is not None else None,
            selection=ids,
            fit_selection=bool(ids) and region is None,
            only_selection=bool(ids),
            first_frame=first_frame,
            last_frame=last_frame,
            frame_count=frame_count,
            background=Color.from_hex(background) if background is not None else None,
        )
        target = Path(folder).expanduser().resolve()
        written = export_animations(self.doc, chosen, target, base_name, options)
        return {
            "written": [str(p) for p in written],
            "frames": {a.name: frames_of(a, options) for a in chosen},
        }
