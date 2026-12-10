"""Tool interface.

Tools are state machines driven by ``PointerEvent``/``KeyEvent`` in document
coordinates. They never touch widgets: they edit the document through commands
on the session and describe their on-canvas feedback as ``Overlay`` items that
the canvas draws. This keeps them testable without a window.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum, auto

from chareditor.core.commands.base import Command
from chareditor.core.geometry.path import PathData
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.session import Session
from chareditor.core.style import Color
from chareditor.render import geometry


class MouseButton(Enum):
    NONE = auto()
    LEFT = auto()
    MIDDLE = auto()
    RIGHT = auto()


@dataclass(frozen=True, slots=True)
class Modifiers:
    shift: bool = False
    ctrl: bool = False
    alt: bool = False


NO_MODIFIERS = Modifiers()


@dataclass(frozen=True, slots=True)
class PointerEvent:
    pos: Point
    button: MouseButton = MouseButton.LEFT
    modifiers: Modifiers = NO_MODIFIERS
    # Document units per screen pixel (1 / zoom); lets tools use pixel tolerances.
    pixel_size: float = 1.0
    # True for the second press of a double click.
    double_click: bool = False


@dataclass(frozen=True, slots=True)
class KeyEvent:
    # Qt-independent key name: "Enter", "Escape", "Delete", "Backspace", "Shift", "A", ...
    key: str
    modifiers: Modifiers = NO_MODIFIERS
    # Text the key types ("" for keys that type nothing), for the text tool.
    text: str = ""


# --- overlays ------------------------------------------------------------------


class HandleKind(Enum):
    SCALE = auto()
    ROTATE = auto()
    CENTER = auto()
    NODE = auto()
    # Bézier control point (handle end).
    CONTROL = auto()
    # Four-way arrow: drag to move (a root bone's origin in the pose tool).
    MOVE = auto()


@dataclass(frozen=True, slots=True)
class OverlayHandle:
    pos: Point
    kind: HandleKind
    # Direction used to orient the handle glyph (degrees), e.g. for rotate arrows.
    angle: float = 0.0
    hot: bool = False


@dataclass(frozen=True, slots=True)
class OverlayBox:
    box: BBox
    dashed: bool = True


@dataclass(frozen=True, slots=True)
class OverlayRubberBand:
    box: BBox


@dataclass(frozen=True, slots=True)
class OverlayPath:
    """Outline drawn with a thin screen-space pen (document coordinates)."""

    data: PathData
    dashed: bool = False


class RegionKind(Enum):
    FRAGMENT = auto()  # shape builder piece
    ADD = auto()  # piece being united (green)
    DELETE = auto()  # piece being removed (red)
    BUILT = auto()  # result of a union, waiting for Enter
    ERASER = auto()  # eraser stroke


@dataclass(frozen=True, slots=True)
class OverlayRegion:
    """Translucent filled area with an outline (document coordinates)."""

    data: PathData
    kind: RegionKind = RegionKind.FRAGMENT


class NodeShape(Enum):
    DIAMOND = auto()  # corner
    SQUARE = auto()  # smooth / symmetric
    CIRCLE = auto()  # auto


@dataclass(frozen=True, slots=True)
class OverlayNode:
    """Path node in the node editor."""

    pos: Point
    shape: NodeShape = NodeShape.DIAMOND
    selected: bool = False
    hot: bool = False
    # Filled with this instead of white (gradient stops show their colour).
    color: Color | None = None


@dataclass(frozen=True, slots=True)
class OverlaySnap:
    """Snap indicator: where a dragged point snapped and to what."""

    pos: Point
    label: str


@dataclass(frozen=True, slots=True)
class OverlayLine:
    """Thin line, e.g. from a node to its Bézier handle."""

    p0: Point
    p1: Point


@dataclass(frozen=True, slots=True)
class OverlayLabel:
    """Text tag centered on a document point (measure tool)."""

    pos: Point
    text: str
    secondary: bool = False


@dataclass(frozen=True, slots=True)
class OverlayTick:
    """Small cross marking a point, e.g. where the measure line crosses a path."""

    pos: Point


@dataclass(frozen=True, slots=True)
class OverlayBone:
    """Bone drawn as the usual diamond from its origin to its tip."""

    origin: Point
    tip: Point
    color: Color
    selected: bool = False
    hot: bool = False


@dataclass(frozen=True, slots=True)
class OverlayBoneLink:
    """Dashed line from a bone that does not start at its parent's tip to
    that tip (Blender's relationship line)."""

    origin: Point  # the child's origin
    parent_tip: Point


type Overlay = (
    OverlayBone
    | OverlayBoneLink
    | OverlayHandle
    | OverlayLabel
    | OverlayTick
    | OverlayBox
    | OverlayRubberBand
    | OverlayPath
    | OverlayRegion
    | OverlayLine
    | OverlayNode
    | OverlaySnap
)


# --- context -------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class MenuItem:
    """Entry of a pop-up menu a tool asks for (``ToolContext.show_menu``);
    an empty label is a separator, ``children`` make a submenu."""

    label: str
    action: Callable[[], None] | None = None
    enabled: bool = True
    checked: bool | None = None  # None: not checkable
    children: tuple[MenuItem, ...] = ()


SEPARATOR = MenuItem("")


@dataclass
class ToolContext:
    session: Session
    request_redraw: Callable[[], None] = lambda: None
    set_status: Callable[[str], None] = lambda _text: None
    activate_tool: Callable[[str], None] = field(default=lambda _name: None)
    # View requests (zoom tool): zoom by a factor keeping a document point fixed,
    # and fit a document rectangle in the view.
    zoom_at: Callable[[Point, float], None] = field(default=lambda _pos, _factor: None)
    zoom_to: Callable[[BBox], None] = field(default=lambda _box: None)
    # Pop-up menu at the pointer (tools cannot use QtWidgets).
    show_menu: Callable[[list[MenuItem]], None] = field(default=lambda _items: None)
    # The menu of the selected objects (Group, Ungroup, Copy, ...), built by the window.
    show_object_menu: Callable[[], None] = field(default=lambda: None)
    # Ask for a line of text: (title, label, default) -> text, or None if cancelled.
    ask_text: Callable[[str, str, str], str | None] = field(default=lambda _t, _l, _d: None)
    # Ask for a colour: (current) -> chosen, or None if cancelled.
    ask_color: Callable[[Color], Color | None] = field(default=lambda _color: None)
    # Document units per screen pixel at the current zoom.
    pixel_size: Callable[[], float] = field(default=lambda: 1.0)

    def execute(self, cmd: Command) -> None:
        self.session.execute(cmd)


DRAG_TOLERANCE_PX = 3.0
HANDLE_RADIUS_PX = 7.0


class Tool:
    name: str = "tool"
    label: str = "Tool"
    shortcut: str = ""
    cursor: str = "arrow"  # "arrow", "cross", "move", "rotate", "size_*", ...

    def __init__(self, ctx: ToolContext) -> None:
        self.ctx = ctx

    @property
    def session(self) -> Session:
        return self.ctx.session

    def activate(self) -> None:
        pass

    def deactivate(self) -> None:
        self.cancel()

    def cancel(self) -> None:
        """Abort any interaction in progress."""

    def press(self, event: PointerEvent) -> None:
        pass

    def move(self, event: PointerEvent) -> None:
        """Pointer moved; ``event.button`` is NONE when hovering."""

    def release(self, event: PointerEvent) -> None:
        pass

    def context_click(self, event: PointerEvent) -> None:
        """Right button pressed: as in Inkscape, what is under the pointer is selected, unless
        it is already part of the selection, and the objects' menu opens. Some tools do
        something else (the zoom tool zooms out)."""
        session = self.session
        tolerance = DRAG_TOLERANCE_PX * event.pixel_size
        hit = geometry.hit_test(
            session.document, event.pos, tolerance, session.rig.display(session.document)
        )
        if hit is not None:
            target = geometry.selectable_ancestor(hit).id
            if target not in session.selection:
                session.selection.set([target])
        self.ctx.request_redraw()
        self.ctx.show_object_menu()

    def key_press(self, event: KeyEvent) -> bool:
        """Return True if the key was handled."""
        return False

    def wants_key(self, event: KeyEvent) -> bool:
        """True if the tool handles this key now, overriding menu shortcuts
        (e.g. Backspace removes the pen's last node instead of deleting objects)."""
        return False

    def cursor_at(self, pos: Point, pixel_size: float) -> str:
        return self.cursor

    def overlays(self, pixel_size: float) -> list[Overlay]:
        return []

    def hot_bone(self) -> str | None:
        """Bone under the pointer to highlight (bone and pose tools)."""
        return None
