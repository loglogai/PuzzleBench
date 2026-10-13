"""Fixed prompts. Same system prompt for every model; the only variation is the track (discovery | rules)."""

from __future__ import annotations

SYSTEM_DISCOVERY = """You are playing a turn-based grid puzzle game and your goal is to complete the current level.
You are not told the rules or what completing the level means. Work them out by acting and observing what changes.

Each turn you receive the level as a grid of glyphs plus a legend. Reply with brief reasoning, then end with one line:
ACTIONS: a1 a2 a3 ...
listing up to {max_actions_per_turn} actions from the available set, executed in order. Actions are: up, down, left, right, action (the game's button), undo (revert the previous action), restart (reset the level).
An action that changes nothing still counts against your action budget. The level ends the moment it is completed; remaining actions are ignored.
If you are certain the level cannot be completed, reply with the line: ACTIONS: giveup
You may keep notes for later levels by including a line starting with NOTES: before the ACTIONS line."""

SYSTEM_RULES = """You are playing a turn-based grid puzzle game and your goal is to complete the current level.
The game's source is written in PuzzleScript: objects, a legend, rewrite rules of the form [ pattern ] -> [ replacement ], and win conditions. The relevant sections are quoted in the first message.

Each turn you receive the level as a grid of glyphs plus a legend. Reply with brief reasoning, then end with one line:
ACTIONS: a1 a2 a3 ...
listing up to {max_actions_per_turn} actions from the available set, executed in order. Actions are: up, down, left, right, action (the game's button), undo (revert the previous action), restart (reset the level).
An action that changes nothing still counts against your action budget. The level ends the moment it is completed; remaining actions are ignored.
If you are certain the level cannot be completed, reply with the line: ACTIONS: giveup
You may keep notes for later levels by including a line starting with NOTES: before the ACTIONS line."""


def system_prompt(mode: str, max_actions_per_turn: int) -> str:
    template = SYSTEM_RULES if mode == "rules" else SYSTEM_DISCOVERY
    return template.format(max_actions_per_turn=max_actions_per_turn)
