"""Help ▸ Documentation: a window of its own with how to use the program.

The pages are Markdown files in ``resources/docs``, listed in ``TOPICS``. Their links to each
other are ordinary relative links, which ``QTextBrowser`` follows with a history. The tests check
that every tool, menu entry and panel of the app is documented, so that a new one cannot be
forgotten.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QCloseEvent, QColor, QKeySequence, QTextCursor, QTextDocument
from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QMainWindow,
    QSplitter,
    QTextBrowser,
    QTextEdit,
    QToolBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from chareditor.core.i18n import DEFAULT_LANGUAGE, N_, current_language, tr

DOCS_DIR = Path(__file__).parent / "resources" / "docs"
FIRST_PAGE = "getting-started"
MATCH_COLOR = QColor(255, 214, 0)
MATCH_TEXT = QColor(0, 0, 0)

type Topic = tuple[str, str] | tuple[str, tuple[tuple[str, str], ...]]
TOPICS: tuple[Topic, ...] = (
    (N_("Getting Started"), "getting-started"),
    (N_("The Interface"), "interface"),
    (N_("Menus"), "menus"),
    (
        N_("Tools"),
        (
            (N_("Selector"), "tool-select"),
            (N_("Node"), "tool-node"),
            (N_("Shape Builder"), "tool-shape-builder"),
            (N_("Rectangle, Ellipse, Star, Spiral"), "tool-shapes"),
            (N_("Pen and Pencil"), "tool-pen-pencil"),
            (N_("Text"), "tool-text"),
            (N_("Gradient, Dropper, Paint Bucket"), "tool-color"),
            (N_("Eraser"), "tool-eraser"),
            (N_("Measure and Zoom"), "tool-measure-zoom"),
            (N_("Bone"), "tool-bone"),
            (N_("Pose"), "tool-pose"),
            (N_("Mesh Deform and Contour Mesh"), "tool-mesh"),
        ),
    ),
    (
        N_("Panels"),
        (
            (N_("Fill and Stroke"), "panel-fill-stroke"),
            (N_("Layers and Objects"), "panel-layers"),
            (N_("Align and Distribute"), "panel-align"),
            (N_("Transform"), "panel-transform"),
            (N_("Document Properties"), "panel-document"),
            (N_("Text and Font"), "panel-text"),
            (N_("Bones"), "panel-bones"),
            (N_("Timeline"), "panel-timeline"),
            (N_("Export"), "panel-export"),
            (N_("Preferences"), "panel-preferences"),
        ),
    ),
    (
        N_("Guides"),
        (
            (N_("Paths and Booleans"), "guide-paths"),
            (N_("Clip and Mask"), "guide-clip-mask"),
            (N_("Skeletons and Binding"), "guide-skeleton"),
            (N_("Animation"), "guide-animation"),
            (N_("Sprite Swaps and Lip-sync"), "guide-swaps"),
            (N_("Generating Motion"), "guide-motion"),
            (N_("SVG Files"), "guide-svg"),
        ),
    ),
    (
        N_("Reference"),
        (
            (N_("Keyboard Shortcuts"), "shortcuts"),
            (N_("AI and Command Line"), "ai-and-cli"),
            (N_("Known Limitations"), "limitations"),
        ),
    ),
)


def page_slugs() -> list[str]:
    """Every page in ``TOPICS``, in order."""
    slugs: list[str] = []
    for _title, content in TOPICS:
        if isinstance(content, str):
            slugs.append(content)
        else:
            slugs += [slug for _name, slug in content]
    return slugs


def docs_folder(language: str | None = None) -> Path:
    """Where the pages of a language are; English is the fallback for one that has none."""
    code = current_language() if language is None else language
    folder = DOCS_DIR / code
    return folder if code != DEFAULT_LANGUAGE and folder.is_dir() else DOCS_DIR


def page_text(slug: str, language: str | None = None) -> str:
    return (docs_folder(language) / f"{slug}.md").read_text(encoding="utf-8")


class DocumentationWindow(QMainWindow):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Character Editor Documentation"))
        self.resize(1000, 720)
        self._pages = {slug: page_text(slug) for slug in page_slugs()}
        self._items: dict[str, QTreeWidgetItem] = {}

        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search the documentation"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._on_search)
        self.search.returnPressed.connect(self.next_match)
        self.result = QLabel()
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self._fill_tree()
        self.tree.currentItemChanged.connect(self._on_item)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setSearchPaths([str(docs_folder())])
        self.browser.sourceChanged.connect(self._on_source)

        left = QWidget()
        column = QVBoxLayout(left)
        column.setContentsMargins(6, 6, 0, 6)
        column.addWidget(self.search)
        column.addWidget(self.result)
        column.addWidget(self.tree, 1)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(self.browser)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([270, 730])
        self.setCentralWidget(splitter)

        bar = QToolBar()
        bar.setMovable(False)
        self.back = QAction(tr("◀ Back"), self)
        self.back.setShortcut(QKeySequence.StandardKey.Back)
        self.back.setEnabled(False)
        self.back.triggered.connect(self.browser.backward)
        self.forward = QAction(tr("Forward ▶"), self)
        self.forward.setShortcut(QKeySequence.StandardKey.Forward)
        self.forward.setEnabled(False)
        self.forward.triggered.connect(self.browser.forward)
        bar.addActions([self.back, self.forward])
        self.addToolBar(bar)
        self.browser.backwardAvailable.connect(self.back.setEnabled)
        self.browser.forwardAvailable.connect(self.forward.setEnabled)
        find = QAction(self)
        find.setShortcut(QKeySequence.StandardKey.Find)
        find.triggered.connect(self.search.setFocus)
        self.addAction(find)
        self.show_page(FIRST_PAGE)

    def _fill_tree(self) -> None:
        def leaf(parent: QTreeWidget | QTreeWidgetItem, title: str, slug: str) -> None:
            item = QTreeWidgetItem(parent, [tr(title)])
            item.setData(0, Qt.ItemDataRole.UserRole, slug)
            self._items[slug] = item

        for title, content in TOPICS:
            if isinstance(content, str):
                leaf(self.tree, title, content)
                continue
            group = QTreeWidgetItem(self.tree, [tr(title)])
            group.setFlags(group.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            for name, slug in content:
                leaf(group, name, slug)
            group.setExpanded(True)

    # --- pages ------------------------------------------------------------------------

    def current_page(self) -> str:
        return Path(self.browser.source().toLocalFile()).stem

    def show_page(self, slug: str) -> None:
        url = QUrl.fromLocalFile(str(docs_folder() / f"{slug}.md"))
        self.browser.setSource(url, QTextDocument.ResourceType.MarkdownResource)

    def _on_item(self, item: QTreeWidgetItem | None) -> None:
        slug = item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None
        if slug and slug != self.current_page():
            self.show_page(slug)

    def _on_source(self, url: QUrl) -> None:
        """Keep the list on the page shown, also when a link or Back got there."""
        item = self._items.get(Path(url.toLocalFile()).stem)
        if item is not None and self.tree.currentItem() is not item:
            self.tree.blockSignals(True)
            self.tree.setCurrentItem(item)
            self.tree.blockSignals(False)
        self._mark_matches()

    # --- search -----------------------------------------------------------------------

    def _on_search(self, text: str) -> None:
        """List only the pages with the words, and go to the first if this page has none."""
        words = text.split()
        found = 0
        first: str | None = None
        for slug, item in self._items.items():
            has = all(word.lower() in self._pages[slug].lower() for word in words)
            item.setHidden(not has)
            if has:
                found += 1
                first = first or slug
        for i in range(self.tree.topLevelItemCount()):
            group = self.tree.topLevelItem(i)
            if group.childCount():
                children = (group.child(k) for k in range(group.childCount()))
                group.setHidden(all(child.isHidden() for child in children))
        if not words:
            self.result.clear()
        elif found:
            self.result.setText(tr("Pages: {0}").format(found))
        else:
            self.result.setText(tr("Nothing found"))
        current = self._items.get(self.current_page())
        if first is not None and current is not None and current.isHidden():
            self.show_page(first)
        self._mark_matches()

    def _mark_matches(self) -> None:
        marks = []
        for word in self.search.text().split():
            document = self.browser.document()
            cursor = document.find(word)
            while not cursor.isNull():
                mark = QTextEdit.ExtraSelection()
                mark.cursor = cursor
                mark.format.setBackground(MATCH_COLOR)
                mark.format.setForeground(MATCH_TEXT)
                marks.append(mark)
                cursor = document.find(word, cursor)
        self.browser.setExtraSelections(marks)
        if marks:
            self.browser.setTextCursor(QTextCursor(self.browser.document()))
            self.browser.find(self.search.text().split()[0])

    def next_match(self) -> None:
        """Enter goes through the matches on the page, and on to the next page with the words."""
        words = self.search.text().split()
        if not words or self.browser.find(words[0]):
            return
        shown = [slug for slug, item in self._items.items() if not item.isHidden()]
        if shown:
            current = self.current_page()
            at = shown.index(current) if current in shown else -1
            self.show_page(shown[(at + 1) % len(shown)])

    def closeEvent(self, event: QCloseEvent) -> None:
        self.search.clear()
        super().closeEvent(event)
