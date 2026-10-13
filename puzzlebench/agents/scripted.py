from __future__ import annotations

import random

from .base import Agent, Reply


class RandomAgent(Agent):
    """Uniform random actions (no undo/restart): the floor every model must beat."""

    name = "random"

    def __init__(self, seed: int = 0, actions_per_turn: int = 20):
        self.rng = random.Random(seed)
        self.actions_per_turn = actions_per_turn

    def act(self, system: str, user: str, available_actions: list[str], turn: int) -> Reply:
        moves = [a for a in available_actions if a not in ("undo", "restart")]
        acts = [self.rng.choice(moves) for _ in range(self.actions_per_turn)]
        return Reply(text="ACTIONS: " + " ".join(acts), model="random")


class OracleAgent(Agent):
    """Replays the BFS reference solution from the certificate; validates the runner and scoring."""

    name = "oracle"

    def __init__(self, chunk: int = 20):
        self.chunk = chunk
        self.solution: list[str] | None = None
        self.pos = 0

    def start_level(self, game_slug: str, level: int, n_levels: int, reference_solution: list[str] | None) -> None:
        self.solution = reference_solution
        self.pos = 0

    def act(self, system: str, user: str, available_actions: list[str], turn: int) -> Reply:
        if not self.solution:
            return Reply(text="No reference solution.\nACTIONS: giveup", model="oracle")
        acts = self.solution[self.pos : self.pos + self.chunk]
        self.pos += len(acts)
        return Reply(text="ACTIONS: " + " ".join(acts), model="oracle")
