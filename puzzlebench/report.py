"""Cross-run report: compares agents (runs) on the same games. Produces Markdown plus a JSON bundle for the HTML page."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import polars as pl

from . import GAMES_DIR, RUNS_DIR
from .score import game_scores, level_rows, run_level_range


def load_run(run_dir: Path) -> dict:
    meta = json.loads((run_dir / "run.json").read_text()) if (run_dir / "run.json").exists() else {"run_id": run_dir.name}
    levels = level_rows(run_dir)
    level_range = run_level_range(run_dir)
    games = game_scores(levels, level_range) if not levels.is_empty() else pl.DataFrame()
    turns = []
    for f in sorted(run_dir.glob("*.jsonl")):
        per_level: dict[tuple, list] = {}
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                t = json.loads(line)
                key = (t["game"], t["level"])
                if t.get("turn") == 1:
                    per_level[key] = []  # a re-run of this level starts over: keep only the last attempt
                per_level.setdefault(key, []).append(t)
        for key in sorted(per_level):
            turns.extend(per_level[key])
    label = meta.get("model") or (levels["model"][0] if not levels.is_empty() else meta.get("agent", run_dir.name))
    return {"run_id": run_dir.name, "meta": meta, "levels": levels, "games": games, "turns": turns, "label": str(label),
            "level_range": level_range}


def certificates() -> dict[str, dict]:
    out = {}
    for p in sorted(list(GAMES_DIR.iterdir()) + list((GAMES_DIR / "archive").glob("*")) + list((GAMES_DIR / "candidates").glob("*"))):
        c = p / "certificate.json"
        if c.exists():
            out[p.name] = json.loads(c.read_text())
    return out


def headline(runs: list[dict]) -> pl.DataFrame:
    rows = []
    for r in runs:
        lv, g = r["levels"], r["games"]
        if lv.is_empty():
            continue
        turns = r["turns"]
        secs = [t.get("seconds", 0) for t in turns]
        tool_calls = sum(int((t.get("meta") or {}).get("tool_calls", 0)) for t in turns)
        errored_games = set(lv.filter(pl.col("error").is_not_null())["game"].to_list())
        clean = g.filter(~pl.col("game").is_in(list(errored_games))) if errored_games else g
        rows.append({
            "run": r["run_id"], "model": r["label"], "games": g.height,
            "clean_games": clean.height,
            "score_range": round(float(g["score_range"].drop_nulls().mean()), 3),
            "score_clean": round(float(clean["score_range"].drop_nulls().mean()), 3) if clean.height else None,
            "benchmark_score": round(float(g["weighted_score"].mean()), 3),
            "levels_solved": int(lv["solved"].sum()), "levels_played": lv.height,
            "solve_rate": round(float(lv["solved"].mean()), 3),
            "mean_efficiency": round(float(lv["efficiency"].drop_nulls().mean()), 3) if lv["efficiency"].drop_nulls().len() else None,
            "turns": len(turns), "mean_turn_s": round(sum(secs) / max(len(secs), 1), 1),
            "output_tokens": int(lv["output_tokens"].sum()), "input_tokens": int(lv["input_tokens"].sum()),
            "tool_calls": tool_calls,
            "est_cost_usd": round(float(lv["cost_usd"].fill_null(0).sum()), 2),
        })
    return pl.DataFrame(rows)


def tier_table(runs: list[dict]) -> pl.DataFrame:
    frames = []
    for r in runs:
        if r["games"].is_empty():
            continue
        g = r["games"].filter(pl.col("score_range").is_not_null())
        if g.is_empty():
            continue
        t = g.group_by("tier").agg(pl.col("score_range").mean().round(3).alias("score"),
                                            pl.col("weighted_score").mean().round(3).alias("score_full"),
                                            pl.col("solved").sum().alias("solved"), pl.col("levels_played").sum().alias("played"))
        frames.append(t.with_columns(pl.lit(r["label"]).alias("model")))
    if not frames:
        return pl.DataFrame()
    return pl.concat(frames).sort(["tier", "model"])


def level_matrix(runs: list[dict], certs: dict[str, dict]) -> list[dict]:
    """One row per game: per-level outcome per run, plus BFS certificate outcome."""
    games = sorted({g for r in runs for g in r["levels"]["game"].to_list()} if runs else [])
    out = []
    for game in games:
        cert = certs.get(game, {})
        n = cert.get("n_levels") or max((int(r["levels"].filter(pl.col("game") == game)["n_levels"][0]) for r in runs if not r["levels"].is_empty()), default=0)
        bfs = {lv["level"]: lv["solved"] for lv in cert.get("levels", [])}
        ref = {lv["level"]: lv["solution_length"] for lv in cert.get("levels", [])}
        row = {"game": game, "tier": next((r["levels"].filter(pl.col("game") == game)["tier"][0] for r in runs if r["levels"].filter(pl.col("game") == game).height), "?"),
               "n_levels": n, "bfs": [bfs.get(i) for i in range(n)], "reference": [ref.get(i) for i in range(n)], "runs": {}}
        for r in runs:
            df = r["levels"].filter(pl.col("game") == game)
            cells = [None] * n
            for rec in df.iter_rows(named=True):
                cells[rec["level"]] = {"solved": rec["solved"], "actions": rec["actions"], "turns": rec["turns"],
                                       "efficiency": rec["efficiency"], "gave_up": rec["gave_up"], "error": rec["error"],
                                       "seconds": rec["seconds"], "output_tokens": rec["output_tokens"]}
            row["runs"][r["label"]] = cells
            gs = r["games"].filter(pl.col("game") == game) if not r["games"].is_empty() else None
            sr = gs["score_range"][0] if gs is not None and gs.height else None
            row.setdefault("scores", {})[r["label"]] = {"range": float(sr) if sr is not None else None,
                                                        "full": float(gs["weighted_score"][0]) if gs is not None and gs.height else None}
        out.append(row)
    return out


def failure_examples(runs: list[dict], per_run: int = 3, chars: int = 700) -> list[dict]:
    out = []
    for r in runs:
        seen = 0
        by_level: dict[tuple, list] = {}
        for t in r["turns"]:
            by_level.setdefault((t["game"], t["level"]), []).append(t)
        for (game, level), ts in by_level.items():
            if ts[-1]["won"] or seen >= per_run:
                continue
            last = ts[-1]
            out.append({"model": r["label"], "game": game, "level": level, "turns": len(ts),
                        "actions": last["actions_used"], "gave_up": last["gave_up"],
                        "excerpt": last["reply"][-chars:].strip()})
            seen += 1
    return out


def findings(runs: list[dict], certs: dict[str, dict]) -> list[dict]:
    """Data-driven per-run findings: failure types, false give-ups, levels beyond search, cost of a solved level."""
    import statistics as st

    out = []
    for r in runs:
        bfs = {(g, lv["level"]): lv for g, c in certs.items() for lv in c.get("levels", [])}
        budget_fails, giveups, false_giveups, beyond, errors = [], [], [], [], []
        turns_s, toks_s = [], []
        for rec in r["levels"].iter_rows(named=True):
            key = (rec["game"], rec["level"])
            ref = bfs.get(key, {})
            name = f'{rec["game"]} L{rec["level"] + 1}'
            if rec["error"]:
                errors.append(name)
            elif rec["solved"]:
                turns_s.append(rec["turns"])
                toks_s.append(rec["output_tokens"])
                if ref and not ref.get("solved"):
                    beyond.append(name)
            elif rec["gave_up"]:
                giveups.append(name)
                if ref.get("solved"):
                    false_giveups.append(f'{name} ({ref["solution_length"]}-move solution exists)')
            else:
                budget_fails.append(name)
        secs = [t.get("seconds", 0) for t in r["turns"]]
        out.append({
            "model": r["label"], "budget_fails": budget_fails, "giveups": giveups, "false_giveups": false_giveups,
            "beyond_search": beyond, "errors": errors,
            "median_turns_solved": st.median(turns_s) if turns_s else None,
            "mean_output_tokens_solved": round(st.mean(toks_s)) if toks_s else None,
            "mean_turn_seconds": round(st.mean(secs), 1) if secs else None,
        })
    return out


def findings_lines(f: dict) -> list[str]:
    n_fail = len(f["budget_fails"]) + len(f["giveups"])
    lines = [f'**{f["model"]}**: {n_fail} genuine failure(s): {len(f["budget_fails"])} ran out of budget'
             + (f' ({", ".join(f["budget_fails"])})' if f["budget_fails"] else "")
             + f', {len(f["giveups"])} gave up' + (f' ({", ".join(f["giveups"])})' if f["giveups"] else "") + "."]
    if f["false_giveups"]:
        lines.append(f'  - False impossibility claims: {len(f["false_giveups"])} give-up(s) on levels with a known solution: {"; ".join(f["false_giveups"])}.')
    lines.append(f'  - Solved {len(f["beyond_search"])} level(s) that a 200k-expansion search could not.')
    lines.append(f'  - A solved level took a median of {f["median_turns_solved"]} turn(s) and about {f["mean_output_tokens_solved"]:,} output tokens (thinking included); a turn averaged {f["mean_turn_seconds"]} s.')
    if f["errors"]:
        lines.append(f'  - {len(f["errors"])} level(s) ended in a harness/CLI error and are not counted as model failures: {", ".join(f["errors"])}.')
    return lines


def md_table(df: pl.DataFrame) -> str:
    if df.is_empty():
        return "_(empty)_"
    cols = df.columns
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in df.iter_rows():
        lines.append("| " + " | ".join("" if v is None else str(v) for v in row) + " |")
    return "\n".join(lines)


def build_report(run_ids: list[str], out_dir: Path, title: str = "PuzzleBench report") -> Path:
    runs = [load_run(RUNS_DIR / rid) for rid in run_ids]
    # two runs of the same model (e.g. different effort) need distinct labels
    from collections import Counter

    dup = {m for m, c in Counter(r["label"] for r in runs).items() if c > 1}
    for r in runs:
        if r["label"] in dup:
            r["label"] = f'{r["label"]} @{r["meta"].get("effort", "?")}'
    certs = certificates()
    head = headline(runs)
    tiers = tier_table(runs)
    matrix = level_matrix(runs, certs)
    failures = failure_examples(runs)
    finds = findings(runs, certs)
    out_dir.mkdir(parents=True, exist_ok=True)

    # ---- markdown
    md = [f"# {title}", "", f"_Generated {datetime.now(timezone.utc).isoformat(timespec='minutes')}. Runs: {', '.join(run_ids)}._", ""]
    if runs and runs[0]["meta"].get("budget"):
        b = runs[0]["meta"]["budget"]
        md += [f"Protocol: discovery track (no rules shown), levels {runs[0]['meta'].get('levels') or 'all'}, "
               f"budget {b.get('max_turns')} turns / {b.get('max_actions')} actions per level, up to {b.get('max_actions_per_turn')} actions per turn, "
               f"game stops after {b.get('stop_after_consecutive_fails')} consecutive unsolved levels. Effort: {runs[0]['meta'].get('effort')}.", ""]
    md += ["## Headline", "", md_table(head), "",
           "score_range = mean over games of the index-weighted solve score over the levels in range (later levels weigh more); levels that ended in a harness/CLI error, "
           "and levels never reached because of such errors, are excluded from the denominator, so they are neutral rather than counted as failures. "
           "score_clean = the same over games with no harness error at all. "
           "benchmark_score = the same weighting over every level of each game (a run capped at 8 levels cannot reach 1 on a 22-level game). "
           "Efficiency = min(1.15, (BFS-optimal / agent actions)^2) on solved levels with a BFS reference. "
           ""]
    md += ["## Findings", ""]
    for f in finds:
        md += ["- " + findings_lines(f)[0]] + findings_lines(f)[1:]
    md += ["", "## By tier", "", md_table(tiers), ""]
    md += ["## Per game", ""]
    per_game_rows = []
    for row in matrix:
        rec = {"game": row["game"], "tier": row["tier"], "levels": row["n_levels"],
               "BFS solved": sum(1 for b in row["bfs"] if b)}
        for label, cells in row["runs"].items():
            played = [c for c in cells if c]
            rec[f"{label} solved/played"] = f"{sum(1 for c in played if c['solved'])}/{len(played)}"
            sc = (row.get("scores") or {}).get(label) or {}
            rec[f"{label} score"] = sc.get("range")
        per_game_rows.append(rec)
    md += [md_table(pl.DataFrame(per_game_rows)) if per_game_rows else "_(none)_", ""]
    md += ["## Level matrix", "", "Cell: `S` solved, `x` unsolved, `g` gave up, `E` error, `.` not played. BFS row: `S` solved within the certificate budget.", ""]
    for row in matrix:
        md.append(f"**{row['game']}** (tier {row['tier']}, {row['n_levels']} levels)")
        md.append("")
        md.append("| | " + " | ".join(str(i + 1) for i in range(row["n_levels"])) + " |")
        md.append("|---|" + "|".join("---" for _ in range(row["n_levels"])) + "|")
        md.append("| BFS | " + " | ".join("S" if b else ("x" if b is False else ".") for b in row["bfs"]) + " |")
        for label, cells in row["runs"].items():
            md.append(f"| {label} | " + " | ".join(
                "." if c is None else ("E" if c["error"] else ("S" if c["solved"] else ("g" if c["gave_up"] else "x"))) for c in cells) + " |")
        md.append("")
    md += ["## Where the models beat search, and where search beats them", ""]
    for r in runs:
        beat, lost = [], []
        for row in matrix:
            cells = row["runs"].get(r["label"], [])
            for i, c in enumerate(cells):
                if c is None:
                    continue
                if c["solved"] and row["bfs"][i] is False:
                    beat.append(f"{row['game']} L{i + 1}")
                if not c["solved"] and row["bfs"][i]:
                    lost.append(f"{row['game']} L{i + 1}")
        md.append(f"- **{r['label']}** solved {len(beat)} level(s) that BFS could not: {', '.join(beat) or 'none'}. "
                  f"Failed {len(lost)} level(s) that BFS solves: {', '.join(lost[:12])}{' ...' if len(lost) > 12 else ''}.")
    md += ["", "## Failure examples (last reply on an unsolved level)", ""]
    for f in failures:
        md += [f"**{f['model']} on {f['game']} level {f['level'] + 1}** ({f['turns']} turns, {f['actions']} actions{', gave up' if f['gave_up'] else ''}):", "",
               "> " + f["excerpt"].replace("\n", "\n> "), ""]
    md_path = out_dir / "report.md"
    md_path.write_text("\n".join(md), encoding="utf-8")

    bundle = {
        "title": title, "generated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "runs": [
            {"run_id": r["run_id"], "label": r["label"], "meta": r["meta"]} for r in runs],
        "headline": head.to_dicts(), "tiers": tiers.to_dicts() if not tiers.is_empty() else [],
        "matrix": matrix, "failures": failures, "findings": finds,
        "games": {g: {"title": c.get("title"), "n_levels": c.get("n_levels")} for g, c in certs.items()},
    }
    (out_dir / "report.json").write_text(json.dumps(bundle, indent=1), encoding="utf-8")
    return md_path
