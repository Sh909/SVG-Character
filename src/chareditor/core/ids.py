"""Stable node ids.

Ids are short random strings with a readable prefix (``rect-3f9a1c2e``). They are
stored in the project file and must never change once assigned, because skeleton
bindings, animations and future MCP clients refer to nodes by id.
"""

from __future__ import annotations

import re
import uuid

_ID_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")


def new_id(prefix: str = "node") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def is_valid_id(value: str) -> bool:
    """True if the id is usable as an XML/SVG id."""
    return bool(_ID_RE.match(value))
