"""Qt rendering of the core model.

Importing the package installs Qt's glyph outliner for ``Text`` (``core``
cannot import Qt itself, see ``core/text.py``).
"""

from chareditor.core.text import set_text_outliner
from chareditor.render.qt_text import qt_text_outline

set_text_outliner(qt_text_outline)
