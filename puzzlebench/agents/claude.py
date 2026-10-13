"""Claude agent: one multi-turn conversation per level, adaptive thinking, prompt caching on the prefix."""

from __future__ import annotations

import os

import anthropic
from loguru import logger

from .. import REPO_ROOT

from .base import Agent, Reply


class ClaudeAgent(Agent):
    name = "claude"

    def __init__(self, model: str = "claude-opus-5", effort: str = "high", max_tokens: int = 16000):
        # No server-side fallbacks on purpose: a benchmark result must be attributable to one model.
        # A refusal is recorded as such and the level counts as unsolved.
        api_key = None
        if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("ANTHROPIC_AUTH_TOKEN"):
            if key_file.exists():
                api_key = key_file.read_text().strip()
                logger.info("using API key from {}", key_file)
        self.client = anthropic.Anthropic(api_key=api_key, timeout=900.0, max_retries=3)
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self.messages: list[dict] = []

    def start_level(self, game_slug: str, level: int, n_levels: int, reference_solution: list[str] | None) -> None:
        self.messages = []

    def act(self, system: str, user: str, available_actions: list[str], turn: int) -> Reply:
        self.messages.append({"role": "user", "content": user})
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=self.messages,
            thinking={"type": "adaptive"},
            output_config={"effort": self.effort},
            cache_control={"type": "ephemeral"},
        )
        # Keep the full content (thinking blocks included) so the conversation replays faithfully.
        self.messages.append({"role": "assistant", "content": response.content})
        text = "".join(block.text for block in response.content if block.type == "text")
        if response.stop_reason == "refusal":
            logger.warning("refusal on turn {}: {}", turn, getattr(response, "stop_details", None))
        u = response.usage
        usage = {
            "input_tokens": u.input_tokens,
            "output_tokens": u.output_tokens,
            "cache_read_input_tokens": getattr(u, "cache_read_input_tokens", 0) or 0,
            "cache_creation_input_tokens": getattr(u, "cache_creation_input_tokens", 0) or 0,
        }
        return Reply(text=text, usage=usage, stop_reason=response.stop_reason, model=response.model)
