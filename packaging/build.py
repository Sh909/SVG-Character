"""Build a standalone Character Editor for the platform this runs on (Windows, Linux or macOS).

    uv run python packaging/build.py

PyInstaller cannot cross-compile: run it on Windows for the .exe, on Linux (or WSL) for the
Linux build and on a Mac for the .app. On Windows and Linux the program is one self-contained
executable, shipped in ``dist/CharacterEditor-<ver>-windows.zip`` and
``dist/CharacterEditor-<ver>-linux.tar.gz`` with the README, the licence, the third-party licences
(``licenses/``; Qt is LGPL, so its licence goes with the program) and, on Linux, the icon. One
file (the user's choice): it unpacks itself into a temporary folder at every start, so it starts a
little slower than a folder build. On macOS it is ``dist/Character Editor.app`` (a folder build
inside the bundle, the licences in ``Contents/Resources/licenses``) zipped as
``dist/CharacterEditor-<ver>-macos-<arch>.zip``; the .app runs only on the architecture of the Mac
that built it (arm64 or x86_64) and needs macOS 14 or newer, as PySide6 6.12 does.

On Linux, build with a uv-managed Python (``UV_PYTHON_PREFERENCE=only-managed uv sync``, as
``build-linux-wsl.sh`` does): a distro's Python is built against that distro's glibc, so the
binary would not start on older systems.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import zipfile
from importlib.metadata import distribution, version
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
WORK = ROOT / "build"
NAME = "CharacterEditor"
ICON_SVG = ROOT / "src" / "chareditor" / "ui" / "resources" / "app-icon.svg"
ICO_SIZES = [(s, s) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)]
APP = DIST / "Character Editor.app"
PACKAGING = Path(__file__).resolve().parent
LICENSES = WORK / "licenses"
# Distributions inside the build whose licence texts ship with it (Qt / PySide6 wheels carry none:
# their LGPL text comes from packaging/licenses).
LICENSED_DISTRIBUTIONS = ("lxml", "skia-pathops", "pillow")


def platform_tag() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform == "darwin":
        return f"macos-{platform.machine()}"
    raise SystemExit(f"Unsupported platform: {sys.platform}")


def render_icon(target: Path) -> Path:
    """The app icon as a PNG and, on Windows, a multi-size .ico for the .exe (on macOS an
    .icns for the .app)."""
    from PIL import Image
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    app = QGuiApplication.instance() or QGuiApplication(["build"])
    side = 1024 if sys.platform == "darwin" else 256
    image = QImage(side, side, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(str(ICON_SVG)).render(painter)
    painter.end()
    png = target / "app-icon.png"
    image.save(str(png))
    del app
    if sys.platform == "darwin":
        icns = target / "app-icon.icns"
        Image.open(png).save(icns)  # Pillow writes every size from 16 to 1024 px
        return icns
    if sys.platform != "win32":
        return png
    ico = target / "app-icon.ico"
    Image.open(png).save(ico, sizes=ICO_SIZES)
    return ico


def gather_licenses(target: Path) -> Path:
    """Copy the app's licence and every bundled component's licence into one folder."""
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    shutil.copy(ROOT / "LICENSE", target / "LICENSE.txt")
    shutil.copy(PACKAGING / "THIRD-PARTY-NOTICES.txt", target)
    for text in (PACKAGING / "licenses").glob("*.txt"):
        shutil.copy(text, target)
    python_license = Path(sysconfig.get_paths()["stdlib"]) / "LICENSE.txt"
    if python_license.exists():
        shutil.copy(python_license, target / "Python-LICENSE.txt")
    for name in LICENSED_DISTRIBUTIONS:
        dist = distribution(name)
        for file in dist.files or []:
            if "licen" in file.name.lower() and not file.name.endswith(".py"):
                stem = Path(file.name).stem
                shutil.copy(file.locate(), target / f"{name}-{stem}.txt")
    return target


def warn_about_distro_python() -> None:
    """A distro's Python ties the Linux build to that distro's glibc (see the module docstring)."""
    if sys.platform.startswith("linux") and sys.base_prefix.startswith(("/usr", "/opt")):
        print(
            f"WARNING: building with {sys.base_prefix}, not a uv-managed Python; the binary may"
            " not start on older distros. Use UV_PYTHON_PREFERENCE=only-managed uv sync.",
            file=sys.stderr,
        )


def main() -> None:
    import PyInstaller.__main__

    tag = platform_tag()
    warn_about_distro_python()
    WORK.mkdir(exist_ok=True)
    icon = render_icon(WORK)
    licenses = gather_licenses(LICENSES)
    PyInstaller.__main__.run(
        [
            str(PACKAGING / f"{NAME}.spec"),
            "--noconfirm",
            "--clean",
            "--distpath",
            str(DIST),
            "--workpath",
            str(WORK),
        ]
    )
    release = f"{NAME}-{version('chareditor')}-{tag}"
    if tag.startswith("macos"):
        target = DIST / f"{release}.zip"
        target.unlink(missing_ok=True)
        # ditto keeps the bundle's symlinks, permissions and signature, as Finder's Compress does.
        subprocess.run(
            ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(APP), str(target)],
            check=True,
        )
        shutil.rmtree(DIST / NAME)  # the folder build that BUNDLE copied into the .app
    elif tag == "windows":
        target = DIST / f"{release}.zip"
        exe = DIST / f"{NAME}.exe"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.write(exe, f"{NAME}/{NAME}.exe")
            archive.write(PACKAGING / "README.txt", f"{NAME}/README.txt")
            archive.write(ROOT / "LICENSE", f"{NAME}/LICENSE.txt")
            for text in sorted(licenses.iterdir()):
                archive.write(text, f"{NAME}/licenses/{text.name}")
        exe.unlink()
    else:
        target = DIST / f"{release}.tar.gz"
        with tarfile.open(target, "w:gz") as tar:
            # tar keeps the executable bit; README, licences and icon sit next to the binary.
            tar.add(DIST / NAME, arcname=f"{NAME}/{NAME}")
            tar.add(PACKAGING / "README.txt", arcname=f"{NAME}/README.txt")
            tar.add(ROOT / "LICENSE", arcname=f"{NAME}/LICENSE.txt")
            tar.add(licenses, arcname=f"{NAME}/licenses")
            tar.add(icon, arcname=f"{NAME}/app-icon.png")
        (DIST / NAME).unlink()
    print(f"\nBuilt {target}")


if __name__ == "__main__":
    main()
