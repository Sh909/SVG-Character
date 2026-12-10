Character Editor
================

Editor for game-ready SVG characters, props and UI elements, animated with 2D bones.

Windows: unzip CharacterEditor-<version>-windows.zip and run CharacterEditor\CharacterEditor.exe
(one file; no installation needed). 64-bit Windows 10 or 11; on Windows on ARM it runs through
the system's x64 emulation.

Linux: extract with "tar xzf CharacterEditor-<version>-linux.tar.gz" and run
./CharacterEditor/CharacterEditor (64-bit, glibc 2.34 or newer: Ubuntu 22.04, Debian 12,
Fedora 35, SteamOS 3; X11 or Wayland with XWayland). Most desktops already have what Qt needs;
if it does not start, install these packages and try again:

  Debian / Ubuntu:  sudo apt install libxcb-cursor0 libxkbcommon-x11-0 libxcb-icccm4
                    libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0
  Fedora:           sudo dnf install xcb-util-cursor xcb-util-wm xcb-util-image
                    xcb-util-keysyms xcb-util-renderutil libxkbcommon-x11
  Arch:             sudo pacman -S xcb-util-cursor xcb-util-wm xcb-util-image
                    xcb-util-keysyms xcb-util-renderutil libxkbcommon-x11

macOS: macOS 14 (Sonoma) or newer. Unzip CharacterEditor-<version>-macos-<arch>.zip
(arm64 = Apple silicon, x86_64 = Intel) and drag "Character Editor.app" to Applications. The app
is not notarized by Apple: the first time, right-click it and choose Open (or open it, then allow
it in System Settings > Privacy & Security).

Help > Documentation inside the app explains every tool.

Licence: Character Editor is MIT licensed (LICENSE.txt). It includes Qt and PySide6 under the
GNU LGPL v3 and other open-source components; see licenses/THIRD-PARTY-NOTICES.txt (on macOS:
Character Editor.app/Contents/Resources/licenses).

These builds contain the editor only; the command line tool (chareditor-cli) and the MCP server
for AI assistants (chareditor-mcp) run from the source code: see the project's README.
