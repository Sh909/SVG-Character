#!/usr/bin/env bash
# Build the Linux release, from Windows through WSL or on a Linux machine:
#   wsl.exe -d Ubuntu -- bash "/mnt/c/<repo>/packaging/build-linux-wsl.sh"
#   bash packaging/build-linux-wsl.sh
# Copies the repo into the Linux file system (fast, and keeps the Windows .venv apart), builds
# with a uv-managed Python (self-contained, so the result does not depend on the distro's
# Python and glibc) and copies the .tar.gz back into the repo's dist/ folder.
# Needs rsync and curl.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$HOME/chareditor-build"
export PATH="$HOME/.local/bin:$PATH"
# A uv-managed Python for every uv call (sync and run), never the distro's; the version comes
# from .python-version, as on Windows and macOS.
export UV_PYTHON_PREFERENCE=only-managed

command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
mkdir -p "$WORK"
rsync -a --delete --exclude .venv --exclude dist --exclude build --exclude reference \
    --exclude .git --exclude __pycache__ --exclude .pytest_cache --exclude .ruff_cache \
    "$REPO/" "$WORK/"
cd "$WORK"
uv sync -q
QT_QPA_PLATFORM=offscreen uv run python packaging/build.py
mkdir -p "$REPO/dist"
cp dist/*-linux.tar.gz "$REPO/dist/"
echo "Copied to $REPO/dist/"
