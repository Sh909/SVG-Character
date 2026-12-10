"""Lip-sync files: when each mouth shape (phoneme) starts.

Read formats:

- Papagayo ``.pgo`` ("lipsync version 1"): sound path, fps, then voices >
  phrases > words > phonemes, each phoneme with the frame it starts at. As
  in Synfig, the mouth rests at the end of every word and before the first
  phoneme.
- Rhubarb Lip Sync (``.tsv``, ``.xml``, ``.json``): mouth cues A to H and X
  (rest) with their start time in seconds; Rhubarb makes them from audio.

The cues drive a switch group (``commands/switch_cmds.import_lipsync``):
each phoneme shows the child mapped to it. Sound is not played.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

from chareditor.core.i18n import tr

REST = "rest"
# Names that mean "mouth at rest" (Papagayo, Rhubarb, common art names).
REST_ALIASES = frozenset({"rest", "x", "closed"})


class LipSyncError(ValueError):
    """Unreadable lip-sync file (message for the user)."""


@dataclass(frozen=True, slots=True)
class Cue:
    seconds: float
    phoneme: str


@dataclass(frozen=True)
class LipSync:
    cues: tuple[Cue, ...]  # sorted by time
    sound: str = ""
    warnings: tuple[str, ...] = field(default=())

    def phonemes(self) -> list[str]:
        """Distinct phonemes in order of first use."""
        return list(dict.fromkeys(c.phoneme for c in self.cues))


def _sorted(cues: dict[float, str]) -> tuple[Cue, ...]:
    return tuple(Cue(t, p) for t, p in sorted(cues.items()))


def parse_pgo(text: str) -> LipSync:
    """Papagayo project: line based, indentation ignored."""
    lines = [line.strip() for line in text.splitlines()]
    if not lines or lines[0].split()[:2] != ["lipsync", "version"]:
        raise LipSyncError(tr("Not a Papagayo lip-sync file"))
    warnings: list[str] = []
    if lines[0].split()[2:] != ["1"]:
        warnings.append(f"Unknown Papagayo version: {lines[0]!r}")
    pos = 1

    def take() -> str:
        nonlocal pos
        if pos >= len(lines):
            raise LipSyncError(tr("The Papagayo file ends too early"))
        pos += 1
        return lines[pos - 1]

    def number(line: str) -> float:
        try:
            return float(line.split()[0])
        except (ValueError, IndexError):
            raise LipSyncError(f"Expected a number, found {line!r}") from None

    sound = take()
    fps = number(take())
    if fps <= 0:
        raise LipSyncError(tr("The Papagayo frame rate is not valid"))
    take()  # sound length in frames
    cues: dict[float, str] = {}
    first_frame: float | None = None
    for _voice in range(int(number(take()))):
        take()  # voice name
        take()  # voice text
        for _phrase in range(int(number(take()))):
            take()  # phrase text
            take()  # start frame
            take()  # end frame
            for _word in range(int(number(take()))):
                parts = take().split()
                if len(parts) < 4:
                    raise LipSyncError(f"Bad Papagayo word line: {' '.join(parts)!r}")
                end_frame, count = float(parts[-2]), int(parts[-1])
                for _phoneme in range(count):
                    line = take()
                    frame = number(line)
                    first_frame = frame if first_frame is None else min(first_frame, frame)
                    cues[frame / fps] = line.split()[1] if len(line.split()) > 1 else REST
                cues[end_frame / fps] = REST
    if first_frame is not None and first_frame > 0:
        cues.setdefault(0.0, REST)
    return LipSync(_sorted(cues), sound, tuple(warnings))


def parse_rhubarb_tsv(text: str) -> LipSync:
    cues: dict[float, str] = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        start, _, shape = line.partition("\t")
        try:
            cues[float(start)] = shape.strip() or "X"
        except ValueError:
            raise LipSyncError(
                tr("Line {0}: expected '<seconds><TAB><shape>'").format(number)
            ) from None
    if not cues:
        raise LipSyncError(tr("The file has no mouth cues"))
    return LipSync(_sorted(cues))


def parse_rhubarb_xml(text: str) -> LipSync:
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as exc:
        raise LipSyncError(tr("Not valid XML: {0}").format(exc)) from None
    if root.tag != "rhubarbResult":
        raise LipSyncError(tr("Only Rhubarb Lip Sync XML files are supported"))
    sound = root.findtext("metadata/soundFile", "") or ""
    cues: dict[float, str] = {}
    for cue in root.iter("mouthCue"):
        try:
            cues[float(cue.get("start", ""))] = (cue.text or "").strip() or "X"
        except ValueError:
            raise LipSyncError(tr("A mouth cue has no valid 'start'")) from None
    return LipSync(_sorted(cues), sound)


def parse_rhubarb_json(text: str) -> LipSync:
    try:
        data = json.loads(text)
        sound = str(data.get("metadata", {}).get("soundFile", ""))
        cues = {float(c["start"]): str(c.get("value") or "X") for c in data["mouthCues"]}
    except (ValueError, KeyError, TypeError, AttributeError):
        raise LipSyncError(tr("Not a Rhubarb Lip Sync JSON file")) from None
    return LipSync(_sorted(cues), sound)


PARSERS = {
    ".pgo": parse_pgo,
    ".tsv": parse_rhubarb_tsv,
    ".txt": parse_rhubarb_tsv,
    ".xml": parse_rhubarb_xml,
    ".json": parse_rhubarb_json,
}
FILE_FILTER = "Lip-sync (*.pgo *.tsv *.txt *.xml *.json)"


def read_lipsync(path: str | Path) -> LipSync:
    path = Path(path)
    parser = PARSERS.get(path.suffix.lower())
    if parser is None:
        raise LipSyncError(tr("Unknown lip-sync file type: {0}").format(path.suffix))
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        raise LipSyncError(str(exc)) from None
    return parser(text)


def default_mapping(phonemes: list[str], children: dict[str, str]) -> dict[str, str | None]:
    """Phoneme -> child id by name (case-insensitive; rest, X and closed are
    the same shape). ``children`` maps child id -> name. None keeps the
    previous mouth."""
    by_name = {name.strip().lower(): child_id for child_id, name in children.items()}
    rest_child = next((by_name[n] for n in REST_ALIASES if n in by_name), None)
    mapping: dict[str, str | None] = {}
    for phoneme in phonemes:
        key = phoneme.strip().lower()
        mapping[phoneme] = by_name.get(key) or (rest_child if key in REST_ALIASES else None)
    return mapping
