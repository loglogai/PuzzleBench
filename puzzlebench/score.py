"""Scores: per-level solve + efficiency, index-weighted per game (ARC-AGI-3 shape), mean over games."""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl

# USD per million tokens (input, output, cache read, cache write) - Anthropic first-party rates, mid-2026.
PRICES = {
    "claude-fable-5-1": (10.0, 50.0, 1.0, 12.5),
    "claude-opus-5": (5.0, 25.0, 0.5, 6.25),
    "claude-sonnet-5": (2.0, 10.0, 0.2, 2.5),
    "claude-haiku-4-5": (1.0, 5.0, 0.1, 1.25),
}


def cost_usd(model: str | None, usage: dict) -> float | None:
    if not model:
        return None
    key = next((k for k in PRICES if model.startswith(k)), None)
    if key is None:
        return None
    pi, po, pr, pw = PRICES[key]
    return (usage.get("input_tokens", 0) * pi + usage.get("output_tokens", 0) * po
            + usage.get("cache_read_input_tokens", 0) * pr + usage.get("cache_creation_input_tokens", 0) * pw) / 1e6


def efficiency(solved: bool, actions: int, reference: int | None) -> float | None:
    if not solved or not reference or actions <= 0:
        return None
    return min(1.15, (reference / actions) ** 2)


def level_rows(run_dir: Path) -> pl.DataFrame:
    rows = []
    for f in sorted(run_dir.glob("*.summary.json")):
        s = json.loads(f.read_text())
        n = s["n_levels"]
        for r in s["results"]:
            rows.append({
                "game": s["game"], "tier": s["tier"], "agent": s["agent"], "model": s["model"], "mode": s["mode"],
                "n_levels": n, "level": r["level"], "solved": r["solved"], "turns": r["turns"], "actions": r["actions"],
                "reference": r["reference_length"], "efficiency": efficiency(r["solved"], r["actions"], r["reference_length"]),
                "gave_up": r["gave_up"], "seconds": r["seconds"],
                "input_tokens": r["usage"].get("input_tokens", 0) + r["usage"].get("cache_read_input_tokens", 0)
                + r["usage"].get("cache_creation_input_tokens", 0),
                "output_tokens": r["usage"].get("output_tokens", 0),
                "cost_usd": cost_usd(s["model"], r["usage"]),
                "error": r.get("error"),
            })
    return pl.DataFrame(rows) if rows else pl.DataFrame()


def game_scores(levels: pl.DataFrame, level_range: list[int] | None = None) -> pl.DataFrame:
    """Index-weighted solve score per game: sum(w_l * solved_l) / sum(w_l), w_l = l + 1.

    `weighted_score` normalises over all n levels of the game; `score_range` normalises over the levels the run was
    asked to play (e.g. 0-7), so a capped run is not penalised for levels it never attempted."""
    if levels.is_empty():
        return levels
    rows = []
    for (game,), df in levels.group_by("game", maintain_order=True):
        n = int(df["n_levels"][0])
        total_w = n * (n + 1) / 2
        got = sum((int(l) + 1) for l, s in zip(df["level"], df["solved"]) if s)
        rng = [l for l in (level_range if level_range is not None else range(n)) if l < n]
        # Levels that ended in a harness error are neutral (excluded from the denominator), and so are levels never
        # reached because the game stopped on consecutive errors; levels never reached after genuine failures count 0.
        by_level = {int(l): (bool(s), e) for l, s, e in zip(df["level"], df["solved"], df["error"])}
        counted = []
        last_attempt_error = False
        for l in rng:
            if l in by_level:
                solved, err = by_level[l]
                last_attempt_error = bool(err)
                if not err:
                    counted.append(l)
            elif not last_attempt_error:
                counted.append(l)
        range_w = sum(l + 1 for l in counted)
        eff = [e for e in df["efficiency"].to_list() if e is not None]
        rows.append({
            "game": game, "tier": df["tier"][0], "levels_played": df.height, "n_levels": n,
            "solved": int(df["solved"].sum()), "solve_rate_played": round(df["solved"].mean(), 3),
            "score_range": round(got / range_w, 3) if range_w else None, "weighted_score": round(got / total_w, 3),
            "errored_levels": int(df["error"].is_not_null().sum()), "counted_levels": len(counted),
            "mean_efficiency": round(sum(eff) / len(eff), 3) if eff else None,
            "actions": int(df["actions"].sum()), "cost_usd": round(float(df["cost_usd"].fill_null(0).sum()), 3),
        })
    return pl.DataFrame(rows)


def parse_levels_arg(spec: str | None) -> list[int] | None:
    if not spec:
        return None
    out: list[int] = []
    for part in str(spec).split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def run_level_range(run_dir: Path) -> list[int] | None:
    meta = run_dir / "run.json"
    if meta.exists():
        return parse_levels_arg(json.loads(meta.read_text()).get("levels"))
    return None


def report(run_dir: Path) -> str:
    levels = level_rows(run_dir)
    if levels.is_empty():
        return f"no summaries in {run_dir}"
    games = game_scores(levels, run_level_range(run_dir))
    levels.write_csv(run_dir / "levels.csv")
    games.write_csv(run_dir / "games.csv")
    bench = games["weighted_score"].mean()
    by_tier = games.group_by("tier", maintain_order=True).agg(pl.col("score_range").mean().round(3), pl.col("weighted_score").mean().round(3), pl.len().alias("games"))
    with pl.Config(tbl_rows=200, tbl_cols=20, tbl_width_chars=160, fmt_str_lengths=40):
        return (f"run: {run_dir}\n\nper game:\n{games}\n\nby tier:\n{by_tier}\n\n"
                f"benchmark score (mean weighted solve score over games): {bench:.3f}; over the played level range: {games['score_range'].mean():.3f}\n"
                f"total cost: ${float(games['cost_usd'].sum()):.2f}\n")
