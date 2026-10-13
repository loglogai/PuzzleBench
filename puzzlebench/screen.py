"""Difficulty certificate: breadth-first search on the real engine for every level of every game."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from loguru import logger

from .engine import SEED, Engine
from .games import Game


def screen_game(game: Game, max_expansions: int, max_seconds: float, levels: list[int] | None = None) -> dict:
    t0 = time.time()
    with Engine() as eng:
        info = eng.load(game.source_text, level=0, seed=SEED)
        n = info["n_levels"]
        targets = levels if levels is not None else list(range(n))
        results = []
        for lv in targets:
            obs = eng.set_level(lv)
            r = eng.bfs(max_expansions=max_expansions, max_seconds=max_seconds)
            rec = {"level": lv, "width": obs["width"], "height": obs["height"], **{k: r[k] for k in (
                "solved", "solution", "solution_length", "expansions", "unique_states", "seconds", "exhausted", "budget_hit")}}
            results.append(rec)
            logger.info("{} L{}: {} len={} exp={} uniq={} {:.1f}s", game.slug, lv,
                        "solved" if r["solved"] else ("exhausted" if r["exhausted"] else "budget"),
                        r["solution_length"], r["expansions"], r["unique_states"], r["seconds"])
    cert = {
        "slug": game.slug,
        "title": info["metadata"]["title"],
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "params": {"max_expansions": max_expansions, "max_seconds": max_seconds, "algorithm": "bfs"},
        "n_levels": n,
        "metadata": info["metadata"],
        "levels": results,
        "wall_seconds": round(time.time() - t0, 1),
    }
    if levels is None:
        game.certificate_path.write_text(json.dumps(cert, indent=1))
    return cert


def screen_games(games: list[Game], max_expansions: int, max_seconds: float, workers: int = 4) -> list[dict]:
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda g: screen_game(g, max_expansions, max_seconds), games))


def summarize(certs: list[dict]) -> str:
    lines = [f"{'game':24} {'lvls':>4} {'solved':>6} {'unsolved':>8} {'max_len':>7} {'max_exp':>9}"]
    for c in certs:
        lv = c["levels"]
        solved = sum(1 for x in lv if x["solved"])
        max_len = max((x["solution_length"] or 0) for x in lv) if lv else 0
        max_exp = max(x["expansions"] for x in lv) if lv else 0
        lines.append(f"{c['slug']:24} {len(lv):4} {solved:6} {len(lv) - solved:8} {max_len:7} {max_exp:9}")
    return "\n".join(lines)
