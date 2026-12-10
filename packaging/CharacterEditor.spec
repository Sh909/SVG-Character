# PyInstaller spec for the standalone app; run through packaging/build.py, which renders the
# icon into build/ first and passes --distpath / --workpath.
# ruff: noqa
import sys
from pathlib import Path

from importlib.metadata import version

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).parent
WORK = ROOT / "build"
VERSION = version("chareditor")
MACOS = sys.platform == "darwin"
ICON = WORK / {"win32": "app-icon.ico", "darwin": "app-icon.icns"}.get(sys.platform, "app-icon.png")

# On Linux, never ship the build machine's own libraries (X11, xcb, fontconfig, glib, libstdc++,
# ...): every desktop has them, and copies from a recent distro need its recent glibc, so the
# build would not start on older ones. Python (uv-managed) and the wheels bring the rest.
# The GTK platform theme is dropped too: it drags in GTK, and the app draws its own themes.
# libpython always stays: without it the binary cannot start (a distro's Python keeps it in
# /usr/lib; build.py warns about that Python, see its docstring).
LINUX_HOST_DIRS = ("/usr/lib", "/lib", "/usr/local/lib")
LINUX_DROPPED_PLUGINS = ("platformthemes/libqgtk3.so",)


def keep(entry: tuple) -> bool:
    dest, source, _kind = entry
    if not sys.platform.startswith("linux"):
        return True
    if any(dest.replace("\\", "/").endswith(p) for p in LINUX_DROPPED_PLUGINS):
        return False
    if Path(dest).name.startswith("libpython"):
        return True
    return not str(source).startswith(LINUX_HOST_DIRS)


a = Analysis(
    [str(ROOT / "src" / "chareditor" / "__main__.py")],
    # build.py gathers the licences into build/licenses (Qt is LGPL: its licence goes along).
    datas=collect_data_files("chareditor") + [(str(WORK / "licenses"), "licenses")],
)
a.binaries = [entry for entry in a.binaries if keep(entry)]
pyz = PYZ(a.pure)
if MACOS:
    # An .app bundle is a folder anyway: PyInstaller's one-file mode inside a bundle is
    # deprecated and would unpack everything at every start, so the bundle holds a folder build.
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="CharacterEditor",
        console=False,
        upx=False,
        icon=str(ICON),
    )
    coll = COLLECT(exe, a.binaries, a.datas, name="CharacterEditor", upx=False)
    app = BUNDLE(
        coll,
        name="Character Editor.app",
        icon=str(ICON),
        bundle_identifier="chareditor.CharacterEditor",
        version=VERSION,
        info_plist={
            "CFBundleDisplayName": "Character Editor",
            "CFBundleShortVersionString": VERSION,
            "NSHighResolutionCapable": True,
            "NSRequiresAquaSystemAppearance": False,  # follow the system light / dark mode
            "LSMinimumSystemVersion": "14.0",  # what PySide6 6.12's wheels need
        },
    )
else:
    # One file: the bootloader unpacks Python, Qt and the data into a temporary folder at start.
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="CharacterEditor",
        console=False,
        upx=False,
        icon=str(ICON),
    )
