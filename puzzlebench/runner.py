"""Episode loop: sequential levels of one game, per-level budgets, JSONL logs, per-level results."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger

from .agents.base import Agent, parse_reply
from .engine import SEED, Engine
from .games import Game
from .observe import diff_maps, format_observation, glyphs_in
from .prompts import system_prompt


@dataclass
class Budget:
    max_turns: int = 30
    max_actions: int = 300
    max_actions_per_turn: int = 20
    stop_after_consecutive_fails: int = 3


@dataclass
class LevelResult:
    game: str
    level: int
    solved: bool
    turns: int
    actions: int
    gave_up: bool
    empty_turns: int
    reference_length: int | None
    seconds: float
    usage: dict
    stop_reason: str | None = None
    error: str | None = None


def _first_prompt(game: Game, level: int, n_levels: int, mode: str, obs: dict, notes: str | None, legend_glyphs: set[str]) -> str:
    parts = [f"Game: {game.title}" + (f" (by {game.author})" if game.author else ""), f"Level {level + 1} of {n_levels}."]
    if obs.get("messages_before"):
        parts.append("Message shown before this level:\n" + "\n".join(obs["messages_before"]))
    if mode == "rules":
        src = game.source
        parts.append("=== LEGEND ===\n" + src.legend_text)
        parts.append("=== RULES ===\n" + src.rules_text)
        parts.append("=== WINCONDITIONS ===\n" + src.winconditions_text)
    if notes:
        parts.append("Your notes from earlier levels:\n" + notes)
    parts.append("Available actions: " + " ".join(obs["actions"]))
    parts.append(format_observation(obs, legend_glyphs))
    return "\n\n".join(parts)


def _turn_prompt(results: list[dict], before: list[str], obs: dict, legend_glyphs: set[str], new_glyphs: set[str],
                 actions_left: int, turns_left: int) -> str:
    parts = []
    if results:
        desc = ", ".join(f"{r['action']}{'' if r['changed'] else ' (no change)'}" for r in results)
        parts.append(f"Executed: {desc}.")
        msgs = [r["message"] for r in results if r.get("message")]
        if msgs:
            parts.append("Game message: " + " | ".join(msgs))
        changes, total = diff_maps(before, obs["map"])
        if total == 0:
            parts.append("Nothing on the map changed.")
        elif total > 0:
            shown = "\n".join(changes)
            more = f"\n... and {total - len(changes)} more" if total > len(changes) else ""
            parts.append(f"Cells changed ({total}):\n{shown}{more}")
    else:
        parts.append("No valid actions were found in your reply. End your reply with a line like: ACTIONS: up right action")
    if new_glyphs:
        legend = [e for e in obs["legend"] if e["glyph"] in new_glyphs]
        parts.append("New legend entries:\n" + "\n".join(f"  {e['glyph']} = " + (" + ".join(e["objects"]) or "empty") for e in legend))
    parts.append(f"Budget left: {actions_left} actions, {turns_left} turns.")
    parts.append(format_observation(obs, legend_glyphs))
    return "\n\n".join(parts)


def run_level(agent: Agent, game: Game, level: int, eng: Engine, mode: str, budget: Budget, log, notes: str | None,
              system: str) -> tuple[LevelResult, str | None]:
    t0 = time.time()
    obs = eng.set_level(level)
    n_levels = obs["n_levels"]
    ref = game.reference_solution(level)
    agent.start_level(game.slug, level, n_levels, ref)
    legend_glyphs = glyphs_in(obs["map"])
    prompt = _first_prompt(game, level, n_levels, mode, obs, notes, legend_glyphs)
    available = obs["actions"]
    turns = actions_used = empty_turns = 0
    solved = gave_up = False
    usage_tot: dict[str, int] = {}
    stop_reason = None
    error = None
    while turns < budget.max_turns and actions_used < budget.max_actions:
        turns += 1
        t_turn = time.time()
        try:
            reply = agent.act(system, prompt, available, turns)
        except Exception as e:  # noqa: BLE001 - record and stop the level, keep the run going
            logger.exception("agent error on {} L{} turn {}", game.slug, level, turns)
            error = f"{type(e).__name__}: {e}"
            break
        for k, v in reply.usage.items():
            usage_tot[k] = usage_tot.get(k, 0) + (float(v) if k.startswith("cost") else int(v))
        usage_tot["tool_calls"] = usage_tot.get("tool_calls", 0) + int(reply.meta.get("tool_calls", 0))
        cap = min(budget.max_actions_per_turn, budget.max_actions - actions_used)
        actions, gave_up, new_notes = parse_reply(reply.text, available, cap)
        if new_notes:
            notes = new_notes
        before = obs["map"]
        results = []
        if actions:
            step = eng.step(actions)
            results = step["results"]
            obs = {**obs, **{k: step[k] for k in ("map", "legend", "hash", "won", "width", "height")}}
            actions_used += step["executed"]
            solved = bool(step["won"])
        else:
            empty_turns += 1
        log.write(json.dumps({
            "game": game.slug, "level": level, "turn": turns, "prompt": prompt, "reply": reply.text,
            "model": reply.model, "stop_reason": reply.stop_reason, "usage": reply.usage, "actions": actions,
            "results": results, "hash": obs["hash"], "won": solved, "actions_used": actions_used, "gave_up": gave_up,
            "map": obs["map"], "meta": reply.meta, "seconds": round(time.time() - t_turn, 1),
        }) + "\n")
        log.flush()
        if reply.stop_reason == "refusal":
            stop_reason = "refusal"
            break
        if solved or gave_up:
            break
        current = glyphs_in(obs["map"])
        new_glyphs = current - legend_glyphs
        legend_glyphs |= current
        prompt = _turn_prompt(results, before, obs, legend_glyphs, new_glyphs, budget.max_actions - actions_used,
                              budget.max_turns - turns)
    agent.end_level(solved)
    res = LevelResult(game=game.slug, level=level, solved=solved, turns=turns, actions=actions_used, gave_up=gave_up,
                      empty_turns=empty_turns, reference_length=len(ref) if ref else None,
                      seconds=round(time.time() - t0, 1), usage=usage_tot, stop_reason=stop_reason, error=error)
    logger.info("{} L{}: {} in {} turns / {} actions ({:.0f}s)", game.slug, level, "SOLVED" if solved else "failed",
                turns, actions_used, res.seconds)
    return res, notes


def run_game(agent: Agent, game: Game, run_dir: Path, mode: str = "discovery", budget: Budget | None = None,
             levels: list[int] | None = None, merge: bool = False) -> dict:
    """Play `levels` (default: all) in order. With merge=True, results replace same-level entries in an existing
    summary instead of overwriting it (used to re-run levels that ended in an agent error)."""
    budget = budget or Budget()
    run_dir.mkdir(parents=True, exist_ok=True)
    system = system_prompt(mode, budget.max_actions_per_turn)
    results: list[LevelResult] = []
    notes: str | None = None
    fails = 0
    with Engine() as eng, open(run_dir / f"{game.slug}.jsonl", "a", encoding="utf-8") as log:
        info = eng.load(game.source_text, level=0, seed=SEED)
        n = info["n_levels"]
        targets = [lv for lv in (levels if levels is not None else range(n)) if 0 <= lv < n]
        if not targets:
            raise ValueError(f"{game.slug}: no valid levels in {levels} (game has {n})")
        for lv in targets:
            res, notes = run_level(agent, game, lv, eng, mode, budget, log, notes, system)
            results.append(res)
            fails = 0 if res.solved else fails + 1
            if fails >= budget.stop_after_consecutive_fails and lv != targets[-1]:
                logger.info("{}: stopping after {} consecutive unsolved levels", game.slug, fails)
                break
    result_dicts = [asdict(r) for r in results]
    summary_path = run_dir / f"{game.slug}.summary.json"
    if merge and summary_path.exists():
        old = json.loads(summary_path.read_text())
        by_level = {r["level"]: r for r in old["results"]}
        for r in result_dicts:
            by_level[r["level"]] = r
        result_dicts = [by_level[k] for k in sorted(by_level)]
    summary = {
        "game": game.slug, "title": game.title, "tier": game.tier, "agent": agent.name,
        "model": getattr(agent, "model", agent.name), "mode": mode, "budget": asdict(budget), "n_levels": n,
        "levels_attempted": [r["level"] for r in result_dicts], "results": result_dicts,
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    summary_path.write_text(json.dumps(summary, indent=1))
    return summary
