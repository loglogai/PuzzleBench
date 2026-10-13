"""Agents: anything that maps an observation prompt to a reply containing an `ACTIONS:` line."""

from .base import Agent, Reply
from .scripted import OracleAgent, RandomAgent


def make_agent(name: str, **kwargs) -> Agent:
    if name == "random":
        return RandomAgent(**{k: v for k, v in kwargs.items() if k in ("seed", "actions_per_turn")})
    if name == "oracle":
        return OracleAgent(**{k: v for k, v in kwargs.items() if k in ("chunk",)})
    if name == "claude":
        from .claude import ClaudeAgent

        return ClaudeAgent(**{k: v for k, v in kwargs.items() if k in ("model", "effort", "max_tokens") and v is not None})
    if name == "claude-code":
        from .cli import ClaudeCodeAgent

        return ClaudeCodeAgent(**{k: v for k, v in kwargs.items() if k in ("model", "effort") and v is not None})
    if name == "codex":
        from .cli import CodexAgent

        return CodexAgent(**{k: v for k, v in kwargs.items() if k in ("model", "effort")})
    raise ValueError(f"unknown agent {name!r} (random, oracle, claude, claude-code, codex)")


__all__ = ["Agent", "Reply", "RandomAgent", "OracleAgent", "make_agent"]
