"""Public-facing leaderboard page (Vending-Bench 2 layout) from `pb report` bundles.

    uv run python scripts/leaderboard_page.py docs/reports/<hard>/report.json --prior docs/reports/<easy>/report.json \
        --out docs/reports/<hard>/leaderboard.html

Head-to-head = games every run finished with no harness error, so a partial or errored run is compared like for like.
Games every run solved completely are dropped from the main bundle (--keep-saturated keeps them).
"""

from __future__ import annotations

import argparse
import html
import json
import statistics as st
from datetime import datetime
from pathlib import Path

from loguru import logger

from puzzlebench.prompts import system_prompt
from puzzlebench.score import parse_levels_arg


def level_cap(bundle: dict) -> int:
    """Number of levels in range (e.g. "0-11" -> 12); the BFS reference is scored over the same range."""
    rng = parse_levels_arg(bundle["runs"][0]["meta"].get("levels"))
    return max(rng) + 1 if rng else 10**6


def provider(model: str) -> tuple[str, str]:
    if model.startswith("claude"):
        return "Anthropic", "A"
    if model.startswith("gpt") or model.startswith("o"):
        return "OpenAI", "O"
    return "Other", "?"


def weighted(solved: list[bool | None], counted: list[int]) -> float | None:
    w = sum(l + 1 for l in counted)
    return sum(l + 1 for l in counted if solved[l]) / w if w else None


def mean_se(xs: list[float]) -> tuple[float | None, float | None]:
    xs = [x for x in xs if x is not None]
    if not xs:
        return None, None
    return st.mean(xs), (st.stdev(xs) / len(xs) ** 0.5 if len(xs) > 1 else 0.0)


def finished(cells: list[dict | None], n_levels: int, stop_after: int, cap: int) -> bool:
    """A game is over when its last level in range was played or it stopped on consecutive unsolved levels; a game
    still running (or interrupted and recovered from its log) is neither, and its unplayed levels would score 0."""
    played = [i for i, c in enumerate(cells) if c]
    if not played:
        return False
    if played[-1] >= min(n_levels, cap) - 1:
        return True
    tail = [cells[i] for i in played[-stop_after:]]
    return len(tail) == stop_after and not any(c["solved"] or c["error"] for c in tail)


def runs_games(bundle: dict) -> dict[str, set[str]]:
    """Per run label: games it finished with no harness error."""
    stop_after = bundle["runs"][0]["meta"]["budget"]["stop_after_consecutive_fails"]
    cap = level_cap(bundle)
    out: dict[str, set[str]] = {r["label"]: set() for r in bundle["runs"]}
    for row in bundle["matrix"]:
        for label, cells in row["runs"].items():
            got = [c for c in cells if c]
            if finished(cells, row["n_levels"], stop_after, cap) and not any(c["error"] for c in got):
                out[label].add(row["game"])
    return out


def saturated(bundle: dict) -> list[str]:
    """Games every run finished with every level in range solved: they no longer separate the models."""
    cap = level_cap(bundle)
    out = []
    for row in bundle["matrix"]:
        n = min(row["n_levels"], cap)
        if row["runs"] and all(len(cs) >= n and all(c and c["solved"] and not c["error"] for c in cs[:n]) for cs in row["runs"].values()):
            out.append(row["game"])
    return out


def drop_games(bundle: dict, games: list[str]) -> dict:
    drop = set(games)
    keep = lambda name: name.split(" L")[0] not in drop  # "game L3" / "game L3 (15-move solution exists)"
    return {**bundle, "matrix": [r for r in bundle["matrix"] if r["game"] not in drop],
            "failures": [f for f in bundle["failures"] if f["game"] not in drop],
            "findings": [{k: [x for x in v if keep(x)] if isinstance(v, list) else v for k, v in f.items()} for f in bundle["findings"]]}


def level_stats(bundle: dict, label: str) -> dict:
    """Per-run totals over the games left in the bundle (non-error levels only)."""
    cells = [c for row in bundle["matrix"] for c in row["runs"].get(label, []) if c and not c["error"]]
    won = [c for c in cells if c["solved"]]
    eff = [c["efficiency"] for c in won if c["efficiency"] is not None]
    turns = sum(c["turns"] for c in cells)
    secs = [c.get("seconds") for c in cells]
    toks = [c.get("output_tokens") for c in won]
    bfs = {(row["game"], i): b for row in bundle["matrix"] for i, b in enumerate(row["bfs"])}
    return {
        "solved": len(won), "played": len(cells), "turns": turns,
        "efficiency": round(st.mean(eff), 3) if eff else None,
        "turn_s": round(sum(secs) / turns, 1) if turns and None not in secs else None,
        "median_turns": st.median(c["turns"] for c in won) if won else None,
        "tok_solved": round(st.mean(toks)) if won and None not in toks else None,
        "beyond": sum(1 for row in bundle["matrix"] for i, c in enumerate(row["runs"].get(label, []))
                      if c and c["solved"] and bfs.get((row["game"], i)) is False),
    }


def leaderboard(bundle: dict, games_total: int | None = None) -> dict:
    labels = [r["label"] for r in bundle["runs"]]
    clean = runs_games(bundle)
    h2h = sorted(set.intersection(*(clean.get(l, set()) for l in labels))) if labels else []
    matrix = {row["game"]: row for row in bundle["matrix"]}
    meta = {r["label"]: r["meta"] for r in bundle["runs"]}
    rows = []
    for lab in labels:
        all_scores = [matrix[g]["scores"][lab]["range"] for g in sorted(clean[lab])]
        h2h_scores = [matrix[g]["scores"][lab]["range"] for g in h2h]
        s_all, se_all = mean_se(all_scores)
        s_h, se_h = mean_se(h2h_scores)
        ls = level_stats(bundle, lab)
        played_games = len(all_scores)
        prov, mark = provider(meta[lab].get("model", lab))
        rows.append({
            "label": lab, "model": meta[lab].get("model", lab), "effort": meta[lab].get("effort"), "agent": meta[lab].get("agent"),
            "provider": prov, "mark": mark, "h2h": s_h, "h2h_se": se_h, "all": s_all, "all_se": se_all,
            "games": played_games, "partial": games_total is not None and played_games < games_total,
            "errors": sum(1 for row in bundle["matrix"] for c in row["runs"].get(lab, []) if c and c["error"]),
            **ls,
        })
    # BFS reference over the head-to-head games, same index weighting and level range
    bfs = [weighted(matrix[g]["bfs"], list(range(min(matrix[g]["n_levels"], level_cap(bundle))))) for g in h2h]
    b, b_se = mean_se(bfs)
    return {"rows": rows, "h2h_games": h2h, "bfs": b, "bfs_se": b_se}


def curves(bundle: dict, games: list[str], max_turns: int) -> dict[str, list[float]]:
    """Share of played (non-error) levels solved within t turns, t = 1..max_turns."""
    out = {}
    matrix = {row["game"]: row for row in bundle["matrix"]}
    for r in bundle["runs"]:
        cells = [c for g in games for c in matrix[g]["runs"].get(r["label"], []) if c and not c["error"]]
        n = len(cells) or 1
        out[r["label"]] = [round(sum(1 for c in cells if c["solved"] and c["turns"] <= t) / n, 4) for t in range(1, max_turns + 1)]
    return out


def tiers(bundle: dict, games: list[str]) -> dict:
    matrix = {row["game"]: row for row in bundle["matrix"]}
    out = {}
    for t in sorted({matrix[g]["tier"] for g in games}):
        gs = [g for g in games if matrix[g]["tier"] == t]
        out[t] = {"n": len(gs), "scores": {r["label"]: round(st.mean(matrix[g]["scores"][r["label"]]["range"] for g in gs), 3) for r in bundle["runs"]},
                  "bfs": round(st.mean(weighted(matrix[g]["bfs"], list(range(min(matrix[g]["n_levels"], level_cap(bundle))))) for g in gs), 3)}
    return out


def level_grid(bundle: dict) -> list[dict]:
    clean = runs_games(bundle)
    out = []
    for row in bundle["matrix"]:
        n = min(row["n_levels"], level_cap(bundle))
        cells = {}
        for lab, cs in row["runs"].items():
            cells[lab] = ["." if c is None else ("E" if c["error"] else ("S" if c["solved"] else ("g" if c["gave_up"] else "x"))) for c in cs[:n]]
        out.append({"game": row["game"], "title": bundle["games"].get(row["game"], {}).get("title") or row["game"],
                    "tier": row["tier"], "n": row["n_levels"], "bfs": ["S" if b else "x" for b in row["bfs"][:n]],
                    "ref": row["reference"][:n], "cells": cells,
                    "scores": {lab: s.get("range") for lab, s in (row.get("scores") or {}).items()},
                    "counted": [lab for lab in row["runs"] if row["game"] in clean[lab]]})
    return out


def clip(failure: dict) -> dict:
    """Excerpts are the reply's last N chars; start a cut excerpt at a line boundary instead of mid-word."""
    text = failure["excerpt"]
    if len(text) >= 650 and "\n" in text:
        text = "… " + text.split("\n", 1)[1].lstrip()
    return {**failure, "excerpt": text}


def build(bundle_path: Path, prior_path: Path | None, keep_saturated: bool = False) -> dict:
    bundle = json.loads(bundle_path.read_text())
    dropped = [] if keep_saturated else saturated(bundle)
    bundle = drop_games(bundle, dropped)
    games_total = len(set(bundle["runs"][0]["meta"].get("games") or []) - set(dropped)) or None
    lb = leaderboard(bundle, games_total)
    budget = bundle["runs"][0]["meta"]["budget"]
    finds = {f["model"]: f for f in bundle["findings"]}
    stats = {r["label"]: r for r in lb["rows"]}
    unsolved_by_all = []
    for row in bundle["matrix"]:
        for i in range(min(row["n_levels"], level_cap(bundle))):
            outcomes = [cs[i] for cs in row["runs"].values() if i < len(cs) and cs[i] and not cs[i]["error"]]
            if outcomes and not any(c["solved"] for c in outcomes) and not row["bfs"][i]:
                unsolved_by_all.append(f'{row["game"]} L{i + 1}')
    data = {
        "title": bundle["title"], "generated": bundle["generated"], "budget": budget,
        "levels": bundle["runs"][0]["meta"].get("levels"), "games_total": games_total,
        "labels": [r["label"] for r in bundle["runs"]], "leaderboard": lb,
        "curves": curves(bundle, lb["h2h_games"], budget["max_turns"]), "tiers": tiers(bundle, lb["h2h_games"]),
        "grid": level_grid(bundle), "beyond": {lab: r["beyond"] for lab, r in stats.items()},
        "dropped": [{"game": g, "title": bundle["games"].get(g, {}).get("title") or g} for g in dropped],
        "false_giveups": {lab: f["false_giveups"] for lab, f in finds.items()},
        "giveups": {lab: len(f["giveups"]) for lab, f in finds.items()},
        "budget_fails": {lab: len(f["budget_fails"]) for lab, f in finds.items()},
        "median_turns": {lab: r["median_turns"] for lab, r in stats.items()},
        "tok_solved": {lab: r["tok_solved"] for lab, r in stats.items()},
        "unsolved_by_all": unsolved_by_all,
        "failures": [clip(next(f for f in bundle["failures"] if f["model"] == lab)) for lab in finds
                     if any(f["model"] == lab for f in bundle["failures"])],
        "system_prompt": system_prompt(bundle["runs"][0]["meta"].get("mode", "discovery"), budget["max_actions_per_turn"]),
    }
    if prior_path:
        prior = json.loads(prior_path.read_text())
        data["prior"] = {"generated": prior["generated"], "levels": prior["runs"][0]["meta"].get("levels"),
                         "leaderboard": leaderboard(prior, len(prior["runs"][0]["meta"].get("games") or []) or None)}
    return data


def render(data: dict) -> str:
    tpl = (Path(__file__).with_name("leaderboard_page.html")).read_text(encoding="utf-8")
    gen = datetime.fromisoformat(data["generated"])
    return (tpl.replace("{{TITLE}}", html.escape(data["title"]))
               .replace("{{DATE}}", gen.strftime("%-d %B %Y"))
               .replace("{{DATA}}", json.dumps(data, separators=(",", ":")).replace("</", "<\\/")))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bundle", type=Path, help="report.json from `pb report`")
    ap.add_argument("--prior", type=Path, help="an earlier report.json shown as the previous set")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--keep-saturated", action="store_true", help="keep games every run solved completely")
    args = ap.parse_args()
    data = build(args.bundle, args.prior, args.keep_saturated)
    args.out.write_text(render(data), encoding="utf-8")
    logger.info("wrote {} ({} head-to-head games; dropped as saturated: {})", args.out, len(data["leaderboard"]["h2h_games"]),
                ", ".join(d["game"] for d in data["dropped"]) or "none")


if __name__ == "__main__":
    main()
