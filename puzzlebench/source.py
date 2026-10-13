"""Light parser for PuzzleScript source files: prelude and section text (no semantics)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

SECTIONS = ("objects", "legend", "sounds", "collisionlayers", "rules", "winconditions", "levels")


def strip_comments(text: str) -> str:
    """Remove (possibly nested) parenthesised comments, keeping newlines so line structure survives."""
    out = []
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
            continue
        if ch == ")" and depth > 0:
            depth -= 1
            continue
        if depth == 0 or ch == "\n":
            out.append(ch)
    return "".join(out)


@dataclass
class GameSource:
    text: str
    prelude: dict[str, str] = field(default_factory=dict)
    sections: dict[str, str] = field(default_factory=dict)

    @property
    def title(self) -> str:
        return self.prelude.get("title", "")

    @property
    def author(self) -> str:
        return self.prelude.get("author", "")

    def section(self, name: str) -> str:
        return self.sections.get(name.lower(), "").strip("\n")

    @property
    def rules_text(self) -> str:
        return self.section("rules")

    @property
    def winconditions_text(self) -> str:
        return self.section("winconditions")

    @property
    def legend_text(self) -> str:
        return self.section("legend")


def parse_source(text: str) -> GameSource:
    clean = strip_comments(text)
    prelude: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for raw in clean.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if current is None or True:
            key = stripped.lower()
            if key in SECTIONS:
                current = key
                sections.setdefault(current, [])
                continue
        if re.fullmatch(r"=+", stripped):
            continue
        if current is None:
            if not stripped:
                continue
            parts = stripped.split(None, 1)
            prelude[parts[0].lower()] = parts[1].strip() if len(parts) > 1 else ""
        else:
            sections[current].append(line)
    return GameSource(text=text, prelude=prelude, sections={k: "\n".join(v) for k, v in sections.items()})
