"""Animated image files: GIF, APNG and animated WebP, written with Pillow.

- GIF has 256 colours and pixels that are either see-through or not, so soft edges turn
  hard unless a background is chosen. All frames share one palette, so colours do not
  flicker from frame to frame.
- APNG and WebP keep full colour and transparency. WebP is written lossless. The APNG file is
  named ``.png``.
- Delays alternate between whole units so the file lasts what the animation lasts.
"""

from __future__ import annotations

import itertools
from pathlib import Path

from PIL import Image
from PySide6.QtGui import QImage

ALPHA_THRESHOLD = 128  # a GIF pixel under this alpha is see-through
TRANSPARENT_INDEX = 255
MIN_GIF_DELAY_MS = 20  # players slow down anything faster
MAX_WEBP_SIDE = 16383
_VP8X_FLAGS = 20  # where the flags of a WebP's extended header are
_ALPHA_FLAG = 0x10


def to_pillow(image: QImage) -> Image.Image:
    """``image`` as straight-alpha RGBA."""
    rgba = image.convertToFormat(QImage.Format.Format_RGBA8888)
    size = (rgba.width(), rgba.height())
    return Image.frombytes(
        "RGBA", size, bytes(rgba.constBits()), "raw", "RGBA", rgba.bytesPerLine()
    )


def frame_delays_ms(fps: float, count: int, unit_ms: int = 1, shortest_ms: int = 1) -> list[int]:
    """A delay for each frame, in whole ``unit_ms``. 12 fps cannot have equal whole delays, so
    they alternate to add up to the real duration (24 frames: 83 and 84 ms, 2 s in all)."""
    step = 1000.0 / fps if fps > 0 else 100.0
    moments = [unit_ms * round(k * step / unit_ms) for k in range(count + 1)]
    return [max(shortest_ms, b - a) for a, b in itertools.pairwise(moments)]


def gif_delays_ms(fps: float, count: int) -> list[int]:
    """A GIF counts in hundredths of a second. Over fast animations players slow down what is too
    short, so nothing goes under ``MIN_GIF_DELAY_MS``."""
    return frame_delays_ms(fps, count, unit_ms=10, shortest_ms=MIN_GIF_DELAY_MS)


def _shared_palette(frames: list[Image.Image]) -> Image.Image:
    """A palette for every frame, with its last entry left free for the see-through pixels."""
    width, height = frames[0].size
    sheet = Image.new("RGB", (width * len(frames), height))
    for i, frame in enumerate(frames):
        sheet.paste(frame.convert("RGB"), (i * width, 0))
    return sheet.quantize(colors=TRANSPARENT_INDEX, method=Image.Quantize.MEDIANCUT)


def write_gif(frames: list[QImage], path: Path, fps: float, loop: bool) -> None:
    images = [to_pillow(f) for f in frames]
    # Colours of see-through pixels must not take up the palette.
    solid = []
    for image in images:
        flat = Image.new("RGB", image.size, (0, 0, 0))
        flat.paste(image, mask=image.getchannel("A").point(_is_solid))
        solid.append(flat)
    palette = _shared_palette(solid)
    converted = []
    for flat, image in zip(solid, images, strict=True):
        # Without dithering a gradient comes out in stripes.
        indexed = flat.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG)
        clear = image.getchannel("A").point(lambda a: 255 - _is_solid(a))
        indexed.paste(TRANSPARENT_INDEX, mask=clear)
        converted.append(indexed)
    options = {"loop": 0} if loop else {}
    converted[0].save(
        path,
        format="GIF",
        save_all=True,
        append_images=converted[1:],
        duration=gif_delays_ms(fps, len(converted)),
        disposal=2,
        transparency=TRANSPARENT_INDEX,
        optimize=False,
        **options,
    )


def _is_solid(alpha: int) -> int:
    return 255 if alpha >= ALPHA_THRESHOLD else 0


def write_apng(frames: list[QImage], path: Path, fps: float, loop: bool) -> None:
    images = [to_pillow(f) for f in frames]
    images[0].save(
        path,
        format="PNG",
        save_all=True,
        append_images=images[1:],
        duration=frame_delays_ms(fps, len(images)),
        loop=0 if loop else 1,
        disposal=1,  # each frame starts from a clear canvas
        blend=0,
    )


def write_webp(frames: list[QImage], path: Path, fps: float, loop: bool) -> None:
    images = [to_pillow(f) for f in frames]
    images[0].save(
        path,
        format="WEBP",
        save_all=True,
        append_images=images[1:],
        duration=frame_delays_ms(fps, len(images)),
        loop=0 if loop else 1,
        lossless=True,
        allow_mixed=False,
    )
    _mark_alpha(path)


def _mark_alpha(path: Path) -> None:
    """Say the file has transparency. The encoder crops frames to what changes and looks only at
    those: with an opaque shape on a clear canvas it leaves this flag off, and some readers then
    paint the clear canvas black."""
    data = bytearray(path.read_bytes())
    if data[12:16] == b"VP8X":
        data[_VP8X_FLAGS] |= _ALPHA_FLAG
        path.write_bytes(data)


def read_image_info(path: Path) -> dict[str, object]:
    """What a file on disk holds: format, size, frames and their times, loop, transparency."""
    with Image.open(path) as image:
        count = getattr(image, "n_frames", 1)
        durations = []
        clear = False
        for index in range(count):
            image.seek(index)
            image.load()
            durations.append(int(image.info.get("duration", 0)))
            if not clear:
                alpha = image.convert("RGBA").getchannel("A").getextrema()
                clear = alpha[0] < 255
        info: dict[str, object] = {
            "format": image.format,
            "size": list(image.size),
            "frames": count,
            "durations_ms": durations,
            "total_ms": sum(durations),
            "has_transparency": clear,
        }
        if count > 1:
            # GIF has no entry at all to play once; APNG and WebP count the plays, 0 for ever.
            loops = image.info.get("loop", 1 if image.format == "GIF" else 0)
            info["loops"] = loops == 0
    return info


def read_image_frames(
    path: Path, frames: list[int] | None, most: int
) -> tuple[list[int], list[QImage]]:
    """Those frames of a file, or at most ``most`` of them spread out with the first and last."""
    with Image.open(path) as image:
        count = getattr(image, "n_frames", 1)
        if frames is None:
            shown = min(count, most)
            frames = sorted({round(k * (count - 1) / max(shown - 1, 1)) for k in range(shown)})
        if not frames:
            raise ValueError("Give at least one frame")
        wrong = [f for f in frames if not 0 <= f < count]
        if wrong:
            raise ValueError(f"No frames {wrong}: it has {count}")
        arts = []
        for index in frames:
            image.seek(index)
            rgba = image.convert("RGBA")
            data = rgba.tobytes("raw", "RGBA")
            art = QImage(data, rgba.width, rgba.height, QImage.Format.Format_RGBA8888)
            arts.append(art.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied))
    return frames, arts


WRITERS = {
    "gif": (".gif", write_gif),
    # An APNG is a PNG that animates: viewers and engines that know only PNG still open it, and
    # many do not open the ".apng" name.
    "apng": (".png", write_apng),
    "webp": (".webp", write_webp),
}
