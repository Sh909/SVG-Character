"""Export by selection, frame ranges and the animated formats, checked in the files written."""

from dataclasses import replace

import pytest
from lxml import etree
from PIL import Image
from PySide6.QtGui import QImage

from chareditor.core.animation import Animation, BoneKey, Interpolation
from chareditor.core.commands.history import History
from chareditor.core.commands.mesh_cmds import create_mesh, set_mesh_offsets
from chareditor.core.commands.skeleton_cmds import add_skeleton, bind_nodes
from chareditor.core.document import Document
from chareditor.core.elements import Rect
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.rig import Display, animation_display, isolated, outside_of
from chareditor.core.skeleton import Bone, BoneTransform, Skeleton
from chareditor.core.style import Color, GradientStop, LinearGradient, Style
from chareditor.export.animated import (
    frame_delays_ms,
    gif_delays_ms,
    read_image_info,
    to_pillow,
)
from chareditor.export.sprites import (
    ExportError,
    ExportOptions,
    export_animations,
    export_image,
    frames_of,
    played_at,
    visible_area,
)

RED, BLUE, WHITE = Color(255, 0, 0), Color(0, 0, 255), Color(255, 255, 255)
SVG = "{http://www.w3.org/2000/svg}"


def flat(color: Color) -> Style:
    return Style(fill=color, stroke=None)


@pytest.fixture
def doc() -> Document:
    """A red square on a bone that slides 40 units right in 10 frames, a blue one that stays."""
    document = Document.new(200, 200)
    layer = document.layers()[0]
    layer.append(Rect(id="red", x=10, y=10, width=20, height=20, style=flat(RED)))
    layer.append(Rect(id="blue", x=100, y=100, width=30, height=50, style=flat(BLUE)))
    history = History(document)
    history.execute(add_skeleton(document, Skeleton(id="s", bones=(Bone(id="b"),))))
    history.execute(bind_nodes(document, ["red"], "b"))
    keys = (
        BoneKey(0, BoneTransform(), Interpolation.LINEAR),
        BoneKey(10, BoneTransform(x=40.0), Interpolation.LINEAR),
    )
    document.animations = [
        Animation(id="slide", name="Slide", length=11, fps=10.0, bone_tracks={"b": keys}),
        Animation(id="other", name="Other", length=3, fps=10.0),
    ]
    return document


def slide(doc: Document) -> list[Animation]:
    return [doc.animations[0]]


def solid(image: QImage, x: int, y: int) -> bool:
    return image.pixelColor(x, y).alpha() > 128


# --- frames -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("first", "last", "count", "expected"),
    [
        (0, None, 0, list(range(11))),
        (2, 5, 0, [2, 3, 4, 5]),
        (0, None, 3, [0, 5, 10]),
        (0, 10, 2, [0, 10]),
        (0, None, 1, [0]),
        (4, 8, 1, [4]),
        (0, None, 500, list(range(11))),  # no more than there are
        (20, 30, 0, [10]),  # past the end: clamped
        (8, 3, 0, [3]),  # backwards: one frame
    ],
)
def test_frames_of_a_range_that_plays_once(doc, first, last, count, expected):
    once = replace(doc.animations[0], loop=False)
    options = ExportOptions(first_frame=first, last_frame=last, frame_count=count)
    assert frames_of(once, options) == expected


def test_a_loop_leaves_out_the_end_so_it_does_not_stutter():
    loop = Animation(id="a", name="A", length=20, fps=12.0, loop=True)
    assert frames_of(loop, ExportOptions(frame_count=8)) == [0, 2, 5, 7, 10, 12, 15, 17]
    assert frames_of(loop, ExportOptions(frame_count=4)) == [0, 5, 10, 15]
    assert frames_of(loop, ExportOptions(frame_count=1)) == [0]
    assert frames_of(loop, ExportOptions()) == list(range(20))  # all of it: its own last frame
    assert frames_of(loop, ExportOptions(first_frame=10, frame_count=2)) == [10, 15]


@pytest.mark.parametrize("loop", [True, False])
def test_taking_fewer_images_keeps_the_duration(doc, loop):
    options = ExportOptions(frame_count=3)
    animation = replace(doc.animations[0], loop=loop)
    fast = played_at(animation, frames_of(animation, options), options)
    assert 3 / fast.fps == pytest.approx(animation.length / animation.fps)


def test_a_range_with_fewer_images_keeps_the_duration_of_the_range(doc):
    options = ExportOptions(first_frame=2, last_frame=9, frame_count=4)
    animation = doc.animations[0]
    fast = played_at(animation, frames_of(animation, options), options)
    assert 4 / fast.fps == pytest.approx(8 / animation.fps)


def test_gif_dithers_a_gradient_instead_of_stripes(tmp_path):
    """A column of a horizontal gradient would be one flat colour without dithering."""
    document = Document.new(300, 40)
    stops = (GradientStop(0, Color(200, 220, 255)), GradientStop(1, Color(90, 80, 230)))
    fill = LinearGradient(stops=stops, x1=0, y1=0, x2=300, y2=0)
    many = (GradientStop(0, RED), GradientStop(0.5, Color(0, 255, 0)), GradientStop(1, BLUE))
    document.layers()[0].append(
        Rect(id="g", x=0, y=0, width=150, height=40, style=Style(fill=fill, stroke=None))
    )
    other = LinearGradient(stops=many, x1=150, y1=0, x2=300, y2=0)
    document.layers()[0].append(
        Rect(id="h", x=150, y=0, width=150, height=40, style=Style(fill=other, stroke=None))
    )
    document.animations = [Animation(id="a", name="A", length=2, fps=10.0)]
    options = ExportOptions(format="gif", fit_content=False)
    path = export_animations(document, document.animations, tmp_path, "x", options)[0]
    with Image.open(path) as gif:
        rgb = gif.convert("RGB")
    mixed = sum(len({rgb.getpixel((x, y)) for y in range(5, 35)}) > 1 for x in range(5, 295))
    assert mixed > 20


def test_a_range_alone_keeps_the_speed(doc):
    options = ExportOptions(first_frame=2, last_frame=5)
    animation = doc.animations[0]
    assert played_at(animation, frames_of(animation, options), options).fps == 10.0


# --- isolating --------------------------------------------------------------------------


def test_isolating_hides_the_rest_and_keeps_what_holds_the_object(doc):
    display = isolated(doc, Display(), ("red",))
    assert display.visible(doc.get("red"))
    assert not display.visible(doc.get("blue"))
    assert "red" not in outside_of(doc, ("red",))
    assert doc.layers()[0].id not in outside_of(doc, ("red",))
    assert "blue" in outside_of(doc, ("red",))


def test_isolating_a_group_keeps_its_children(doc):
    layer = doc.layers()[0]
    assert "red" not in outside_of(doc, (layer.id,))
    assert "blue" not in outside_of(doc, (layer.id,))


def test_visible_area_is_exactly_the_selection(doc):
    assert visible_area(doc, None, ("blue",)) == BBox(100, 100, 30, 50)
    assert visible_area(doc, None, ("red",)) == BBox(10, 10, 20, 20)
    assert visible_area(doc) == BBox(10, 10, 120, 140)


def test_visible_area_follows_what_is_shown(doc):
    shown = animation_display(doc, doc.animations[0], 10)
    assert visible_area(doc, shown, ("red",)) == BBox(50, 10, 20, 20)


def test_visible_area_at_a_scale_is_in_document_units(doc):
    area = visible_area(doc, None, ("blue",), 2.0)
    assert (area.width, area.height) == (30, 50)


# --- one image --------------------------------------------------------------------------


def test_image_of_the_selection_only(doc, tmp_path):
    area = visible_area(doc, None, ("blue",))
    path = export_image(doc, tmp_path / "a.png", None, area, 2.0, ("blue",))
    image = QImage(str(path))
    assert (image.width(), image.height()) == (60, 100)
    assert image.pixelColor(30, 50).blue() == 255


def test_image_area_without_only_shows_the_others_inside_it(doc, tmp_path):
    path = export_image(doc, tmp_path / "a.png", None, BBox(0, 0, 200, 200))
    assert solid(QImage(str(path)), 20, 20) and solid(QImage(str(path)), 110, 110)
    path = export_image(doc, tmp_path / "b.png", None, BBox(0, 0, 200, 200), 1.0, ("blue",))
    assert not solid(QImage(str(path)), 20, 20) and solid(QImage(str(path)), 110, 110)


def test_image_with_a_background(doc, tmp_path):
    path = export_image(doc, tmp_path / "a.png", None, None, 1.0, (), WHITE)
    image = QImage(str(path))
    assert image.pixelColor(190, 190).alpha() == 255
    assert image.pixelColor(190, 190).red() == 255
    assert image.pixelColor(20, 20).green() == 0


def test_image_as_webp_keeps_its_transparency(doc, tmp_path):
    path = export_image(doc, tmp_path / "a.webp", None, BBox(0, 0, 200, 200))
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
    assert rgba.getpixel((20, 20)) == (255, 0, 0, 255)
    assert rgba.getpixel((190, 190))[3] == 0


def test_image_as_svg_of_an_area_and_only_those_objects(doc, tmp_path):
    path = export_image(doc, tmp_path / "a.svg", None, BBox(100, 100, 30, 50), 2.0, ("blue",))
    root = etree.fromstring(path.read_bytes())
    assert root.get("viewBox") == "100 100 30 50"
    assert root.get("width") == "60" and root.get("height") == "100"
    ids = {e.get("id") for e in root.iter()}
    assert "blue" in ids
    assert "red" not in ids  # really left out, not just hidden


def test_image_with_a_wrong_extension_or_empty_area(doc, tmp_path):
    with pytest.raises(ExportError, match=r"\.png"):
        export_image(doc, tmp_path / "a.bmp")
    with pytest.raises(ExportError, match="no size"):
        export_image(doc, tmp_path / "a.png", None, BBox(0, 0, 0, 10))
    with pytest.raises(ExportError, match="positive"):
        export_image(doc, tmp_path / "a.png", None, None, 0.0)


# --- animations and the selection -------------------------------------------------------


def test_fitting_the_selection_follows_it_through_the_frames(doc, tmp_path):
    """The area holds the red square in every frame, and shows only it with only_selection."""
    options = ExportOptions(
        format="png", padding=0, selection=("red",), fit_selection=True, only_selection=True
    )
    written = export_animations(doc, slide(doc), tmp_path, "x", options)
    assert len(written) == 11
    first = QImage(str(written[0]))
    # 20 wide + 40 travelled, 20 high.
    assert (first.width(), first.height()) == (60, 20)
    assert solid(first, 5, 10) and not solid(first, 55, 10)
    last = QImage(str(written[-1]))
    assert solid(last, 55, 10) and not solid(last, 5, 10)


def test_selection_area_without_only_shows_others_that_enter_it(doc, tmp_path):
    doc.get("blue").x = 25  # blue now overlaps the area red travels through
    doc.get("blue").y = 15
    options = ExportOptions(format="png", padding=0, selection=("red",), fit_selection=True)
    written = export_animations(doc, slide(doc), tmp_path, "x", options)
    image = QImage(str(written[-1]))
    assert (image.width(), image.height()) == (60, 20)  # still the red square's area
    assert image.pixelColor(20, 10).blue() == 255  # blue shows

    written = export_animations(
        doc,
        slide(doc),
        tmp_path,
        "y",
        ExportOptions(
            format="png", padding=0, selection=("red",), fit_selection=True, only_selection=True
        ),
    )
    assert QImage(str(written[-1])).pixelColor(20, 10).alpha() == 0  # hidden


def test_only_one_animation_among_several(doc, tmp_path):
    options = ExportOptions(format="png", padding=0, selection=("red",), fit_selection=True)
    written = export_animations(doc, [doc.animations[1]], tmp_path, "x", options)
    assert [p.name for p in written] == [f"x_Other_{i:04d}.png" for i in (1, 2, 3)]


def test_a_given_area_is_kept_exactly(doc, tmp_path):
    options = ExportOptions(format="png", area=BBox(0, 0, 50, 40), scale=2.0)
    written = export_animations(doc, slide(doc), tmp_path, "x", options)
    image = QImage(str(written[0]))
    assert (image.width(), image.height()) == (100, 80)


def test_a_selection_is_needed_to_export_by_selection(doc, tmp_path):
    with pytest.raises(ExportError, match="Select"):
        export_animations(
            doc, slide(doc), tmp_path, "x", ExportOptions(format="png", fit_selection=True)
        )
    with pytest.raises(ExportError, match="no size"):
        export_animations(
            doc, slide(doc), tmp_path, "x", ExportOptions(format="png", area=BBox(0, 0, 0, 0))
        )


def test_frame_count_decides_how_many_files(doc, tmp_path):
    options = ExportOptions(format="png", frame_count=3)
    once = replace(doc.animations[0], loop=False)
    written = export_animations(doc, [once], tmp_path, "x", options)
    assert len(written) == 3
    last = QImage(str(written[-1]))
    # The third image is the last frame of the animation: red at its end.
    assert solid(last, last.width() - 5, 5) or solid(last, last.width() - 5, last.height() - 5)


def test_range_is_applied_to_sheets_and_their_data(doc, tmp_path):
    options = ExportOptions(format="json", frame_count=4, spacing=0, columns=4, padding=0)
    written = export_animations(doc, slide(doc), tmp_path, "x", options)
    data = next(p for p in written if p.suffix == ".json").read_text(encoding="utf-8")
    assert data.count('"frame":') == 4
    assert '"fps": 3.6' in data  # 4 images over 11 frames at 10 fps


def test_background_goes_on_every_frame(doc, tmp_path):
    options = ExportOptions(format="png", background=WHITE, fit_content=False)
    written = export_animations(doc, slide(doc), tmp_path, "x", options)
    assert QImage(str(written[3])).pixelColor(195, 195).red() == 255
    assert QImage(str(written[3])).pixelColor(195, 195).alpha() == 255


# --- animated files ---------------------------------------------------------------------


def test_gif_has_every_frame_with_the_right_time_and_loops(doc, tmp_path):
    options = ExportOptions(format="gif", padding=0)
    path = export_animations(doc, slide(doc), tmp_path, "x", options)[0]
    assert path.suffix == ".gif"
    with Image.open(path) as gif:
        assert gif.is_animated
        assert gif.n_frames == 11
        assert gif.info["duration"] == 100
        assert gif.info["loop"] == 0


@pytest.mark.parametrize(("fps", "count"), [(12.0, 12), (7.0, 9), (30.0, 40), (10.0, 5)])
def test_gif_delays_add_up_to_the_duration(fps, count):
    delays = gif_delays_ms(fps, count)
    assert len(delays) == count
    assert all(d % 10 == 0 for d in delays)
    assert abs(sum(delays) - count * 1000 / fps) <= 5
    assert max(delays) - min(delays) <= 10


@pytest.mark.parametrize(("fps", "count"), [(12.0, 24), (7.0, 9), (30.0, 40), (10.0, 5)])
def test_millisecond_delays_add_up_to_the_duration(fps, count):
    delays = frame_delays_ms(fps, count)
    assert len(delays) == count
    assert sum(delays) == round(count * 1000 / fps)
    assert max(delays) - min(delays) <= 1


@pytest.mark.parametrize("name", ["apng", "webp"])
def test_full_colour_files_last_what_the_animation_lasts(doc, tmp_path, name):
    """24 images at 12 fps are 2 s; equal whole milliseconds would make them 1.992 s."""
    animation = replace(doc.animations[0], fps=12.0, length=24)
    options = ExportOptions(format=name, padding=0)
    path = export_animations(doc, [animation], tmp_path, "x", options)[0]
    info = read_image_info(path)
    # WebP's encoder merges identical frames in a row (the square stops at frame 10) and adds
    # their times, so only the total is the same in both.
    assert info["total_ms"] == 2000


def test_gif_delays_never_get_too_short_to_play():
    assert min(gif_delays_ms(120.0, 10)) >= 20


def test_gif_that_does_not_loop(doc, tmp_path):
    once = replace(doc.animations[0], loop=False)
    path = export_animations(doc, [once], tmp_path, "x", ExportOptions(format="gif"))[0]
    with Image.open(path) as gif:
        assert "loop" not in gif.info


def test_gif_shows_the_motion_with_a_clean_background(doc, tmp_path):
    """Each frame must show the square where it is, and not leave a trail behind it."""
    options = ExportOptions(format="gif", padding=0, selection=("red",), fit_selection=True,
                            only_selection=True)  # fmt: skip
    path = export_animations(doc, slide(doc), tmp_path, "x", options)[0]
    with Image.open(path) as gif:
        gif.seek(0)
        start = gif.convert("RGBA")
        assert start.getpixel((5, 10))[3] == 255
        assert start.getpixel((5, 10))[0] > 200
        assert start.getpixel((55, 10))[3] == 0
        gif.seek(10)
        end = gif.convert("RGBA")
        assert end.getpixel((55, 10))[3] == 255
        assert end.getpixel((5, 10))[3] == 0  # no trail


def test_gif_keeps_colours_of_a_gradient_near(tmp_path):
    document = Document.new(100, 20)
    stops = (GradientStop(0, RED), GradientStop(1, BLUE))
    fill = LinearGradient(stops=stops, x1=0, y1=0, x2=100, y2=0)
    document.layers()[0].append(
        Rect(id="g", x=0, y=0, width=100, height=20, style=Style(fill=fill, stroke=None))
    )
    document.animations = [Animation(id="a", name="A", length=2, fps=10.0)]
    options = ExportOptions(format="gif", fit_content=False)
    path = export_animations(document, document.animations, tmp_path, "x", options)[0]
    with Image.open(path) as gif:
        rgba = gif.convert("RGBA")
    assert rgba.getpixel((5, 10))[0] > 200
    assert rgba.getpixel((95, 10))[2] > 200
    middle = rgba.getpixel((50, 10))
    assert 90 < middle[0] < 170 and 90 < middle[2] < 170


def test_gif_on_a_background_has_no_see_through_pixels(doc, tmp_path):
    options = ExportOptions(format="gif", background=WHITE, fit_content=False)
    path = export_animations(doc, slide(doc), tmp_path, "x", options)[0]
    with Image.open(path) as gif:
        rgba = gif.convert("RGBA")
    assert rgba.getpixel((195, 195))[3] == 255
    assert rgba.getpixel((195, 195))[0] > 240


@pytest.mark.parametrize(("name", "suffix"), [("apng", ".png"), ("webp", ".webp")])
def test_full_colour_animated_files(doc, tmp_path, name, suffix):
    options = ExportOptions(format=name, padding=0, frame_count=5)
    path = export_animations(doc, slide(doc), tmp_path, "x", options)[0]
    assert path.suffix == suffix
    with Image.open(path) as image:
        assert image.is_animated
        assert image.n_frames == 5
        image.seek(4)
        last = image.convert("RGBA")
        image.seek(0)
        first = image.convert("RGBA")
    assert first.size == last.size
    # The art is there, and the see-through is really see-through.
    assert any(first.getpixel((x, 10))[:3] == (255, 0, 0) for x in range(first.width))
    assert any(first.getpixel((x, 10))[3] == 0 for x in range(first.width))
    # Its time keeps the duration: 5 images over 11 frames at 10 fps.
    with Image.open(path) as image:
        image.load()  # a WebP tells it only with a frame loaded
        assert image.info["duration"] == pytest.approx(220, abs=1)


def test_apng_does_not_leave_a_trail(doc, tmp_path):
    options = ExportOptions(format="apng", padding=0, selection=("red",), fit_selection=True,
                            only_selection=True)  # fmt: skip
    path = export_animations(doc, slide(doc), tmp_path, "x", options)[0]
    with Image.open(path) as image:
        image.seek(10)
        end = image.convert("RGBA")
    assert end.getpixel((55, 10))[3] == 255
    assert end.getpixel((5, 10))[3] == 0


def test_svg_frames_are_real_vectors_of_the_frame(doc, tmp_path):
    options = ExportOptions(format="svg", frame_count=2, padding=0, selection=("red",),
                            fit_selection=True, only_selection=True)  # fmt: skip
    once = replace(doc.animations[0], loop=False)
    written = export_animations(doc, [once], tmp_path, "x", options)
    assert [p.name for p in written] == ["x_Slide_0001.svg", "x_Slide_0002.svg"]
    first, last = (etree.fromstring(p.read_bytes()) for p in written)
    assert first.get("viewBox") == "10 10 60 20"
    assert last.find(f".//{SVG}*[@id='red']").get("transform") != first.find(
        f".//{SVG}*[@id='red']"
    ).get("transform")
    assert not any(e.get("id") == "blue" for e in first.iter())


def test_animated_export_goes_through_a_mesh_with_a_gradient(tmp_path):
    document = Document.new(200, 100)
    stops = (GradientStop(0, RED), GradientStop(1, BLUE))
    fill = LinearGradient(stops=stops, x1=20, y1=0, x2=120, y2=0)
    document.layers()[0].append(
        Rect(id="r", x=20, y=20, width=100, height=60, style=Style(fill=fill, stroke=None))
    )
    history = History(document)
    history.execute(create_mesh(document, "r", 2, 2))
    history.execute(set_mesh_offsets(document, "r", (Point(30, 0),) * 9))
    document.animations = [Animation(id="a", name="A", length=2, fps=10.0)]
    path = export_animations(
        document,
        document.animations,
        tmp_path,
        "x",
        ExportOptions(format="webp", fit_content=False),
    )[0]
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
    assert rgba.getpixel((30, 50))[3] == 0  # the shape moved away from here
    assert rgba.getpixel((55, 50))[0] > 200  # with its red end


def test_to_pillow_undoes_premultiplied_alpha():
    image = QImage(1, 1, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0x80800000)  # half transparent, pure red
    assert to_pillow(image).getpixel((0, 0))[0] > 250
