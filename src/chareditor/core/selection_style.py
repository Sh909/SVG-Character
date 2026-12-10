"""Style edits on the current selection (used by panels, the palette and tools)."""

from __future__ import annotations

from dataclasses import replace

from chareditor.core.commands.animation_cmds import key_properties
from chareditor.core.commands.base import Command, CompoundCommand
from chareditor.core.commands.document_cmds import SetProperties
from chareditor.core.document import Group
from chareditor.core.elements import Element
from chareditor.core.session import Session
from chareditor.core.style import Color, LinearGradient, RadialGradient, Style


def selected_elements(session: Session) -> list[Element]:
    """Drawable elements in the selection, including those inside selected groups."""
    result: list[Element] = []
    for node in session.selection.nodes():
        result += [n for n in node.walk() if isinstance(n, Element)]
    return result


def shown_style(session: Session) -> Style:
    """Style of the first selected element as shown (animated values in pose
    mode, without its groups' opacity), or the default style for new objects."""
    elements = selected_elements(session)
    if not elements:
        return session.settings.default_style
    return session.rig.display(session.document).style(elements[0], inherited=False)


def set_selection_style(
    session: Session, merge_key: str | None = None, label: str = "Change style", **changes: object
) -> None:
    """Change style fields of the selected elements and of the default style for new ones.

    In pose mode with an active animation, opacity and flat fill / stroke
    colours are keyed at the current frame instead (the art is not changed;
    opacity of a selected group keys the group, a multiplier)."""
    if _recolor_selected_stop(session, merge_key, changes):
        return
    animated = _key_animated(session, merge_key, changes)
    changes = {k: v for k, v in changes.items() if k not in animated}
    if not changes:
        return
    settings = session.settings
    settings.default_style = replace(settings.default_style, **changes)  # type: ignore[arg-type]
    elements = selected_elements(session)
    if not elements:
        return
    cmds: list[Command] = [
        SetProperties(e.id, {"style": replace(e.style, **changes)}, label, merge_key)  # type: ignore[arg-type]
        for e in elements
    ]
    session.execute(CompoundCommand(cmds, label, merge_key))


def _recolor_selected_stop(
    session: Session, merge_key: str | None, changes: dict[str, object]
) -> bool:
    """A flat fill goes to the selected gradient stop, if there is one (as in Inkscape)."""
    color = changes.get("fill")
    if session.selected_stop is None or not isinstance(color, Color) or len(changes) != 1:
        return False
    element_id, index = session.selected_stop
    element = session.document.find(element_id)
    fill = element.style.fill if isinstance(element, Element) else None
    if not isinstance(fill, LinearGradient | RadialGradient) or index >= len(fill.stops):
        return False
    stops = list(fill.stops)
    stops[index] = replace(stops[index], color=color)
    style = replace(element.style, fill=fill.with_stops(tuple(stops)))
    session.execute(SetProperties(element_id, {"style": style}, "Change stop color", merge_key))
    return True


def _key_animated(session: Session, merge_key: str | None, changes: dict[str, object]) -> set[str]:
    """Key the animatable ``changes`` when animating; returns the keyed names."""
    doc, rig = session.document, session.rig
    animation = rig.animation(doc) if rig.pose_mode else None
    if animation is None:
        return set()
    values: dict[str, dict[str, float | Color]] = {}
    opacity = changes.get("opacity")
    if isinstance(opacity, int | float):
        nodes = [n for n in session.selection.nodes() if isinstance(n, Element | Group)]
        values["opacity"] = {n.id: float(opacity) for n in nodes}
    elements = selected_elements(session)
    for kind in ("fill", "stroke"):
        color = changes.get(kind)
        if isinstance(color, Color):  # gradients and "no paint" edit the art
            values[kind] = {e.id: color for e in elements}
    values = {k: v for k, v in values.items() if v}
    if values:
        session.execute(
            key_properties(doc, animation.id, values, rig.frame, merge_key, rig.keyframe_locks)
        )
    return set(values)
