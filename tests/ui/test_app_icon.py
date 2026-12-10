from PySide6.QtCore import QSize

from chareditor.ui.icons import APP_ICON_PATH, APP_ICON_SIZES, app_icon


def test_app_icon_has_every_size_and_a_coloured_glass_tile(qapp):
    assert APP_ICON_PATH.exists()
    icon = app_icon()
    sizes = {(s.width(), s.height()) for s in icon.availableSizes()}
    assert sizes == {(s, s) for s in APP_ICON_SIZES}
    image = icon.pixmap(QSize(64, 64)).toImage()
    # Transparent corner, opaque blue tile inside the rounded square.
    assert image.pixelColor(0, 0).alpha() == 0
    tile = image.pixelColor(10, 40)
    assert tile.alpha() == 255
    assert tile.blue() > tile.red() and tile.blue() > 180
    # The glass character in the middle is lighter than the tile around it.
    body = image.pixelColor(31, 30)
    assert body.alpha() == 255
    assert body.lightness() > tile.lightness()
