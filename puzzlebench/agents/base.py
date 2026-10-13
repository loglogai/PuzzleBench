from __future__ import annotations

import re
from dataclasses import dataclass, field

ACTION_WORDS = {"up", "down", "left", "right", "action", "undo", "restart"}
GIVE_UP = "giveup"


@dataclass
class Reply:
    text: str
    usage: dict = field(default_factory=dict)  # input_tokens, output_tokens, cache_read_input_tokens, ...
    stop_reason: str | None = None
    model: str | None = None
    meta: dict = field(default_factory=dict)  # seconds, tool_calls, session ids ...


class Agent:
    """Base class. `start_level` is called once per level, `act` once per turn with the full user prompt."""

    name = "agent"

    def start_level(self, game_slug: str, level: int, n_levels: int, reference_solution: list[str] | None) -> None:  # noqa: ARG002
        return None

    def act(self, system: str, user: str, available_actions: list[str], turn: int) -> Reply:  # noqa: ARG002
        raise NotImplementedError

    def end_level(self, solved: bool) -> None:  # noqa: ARG002
        return None


def parse_reply(text: str, available: list[str], max_actions: int) -> tuple[list[str], bool, str | None]:
    """Return (actions, gave_up, notes). Uses the last ACTIONS: line; NOTES: captures text up to the ACTIONS line."""
    notes = None
    m_notes = re.search(r"NOTES:\s*(.*?)(?=\n\s*ACTIONS:|\Z)", text, flags=re.S | re.I)
    if m_notes:
        notes = m_notes.group(1).strip() or None
    lines = re.findall(r"ACTIONS?\s*:\s*(.*)", text, flags=re.I)
    if not lines:
        return [], False, notes
    raw = lines[-1].strip().strip("`").strip()
    tokens = [t.strip().strip(",.;`*").lower() for t in raw.replace(",", " ").split()]
    if any(t in ("giveup", "give_up", "give-up") for t in tokens):
        return [], True, notes
    actions = [t for t in tokens if t in ACTION_WORDS and t in available]
    return actions[:max_actions], False, notes
