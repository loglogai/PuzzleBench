"""pb: PuzzleBench command line."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from loguru import logger

from . import RUNS_DIR
from .agents import make_agent
from .engine import Engine
from .games import load_games
from .observe import format_observation, glyphs_in
from .runner import Budget, run_game
from .score import report
from .screen import screen_games, summarize


def _levels_arg(s: str | None) -> list[int] | None:
    if not s:
        return None
    out: list[int] = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def cmd_games(args):
    for g in load_games(args.games or None, args.tiers or None):
        cert = g.certificate()
        c = ""
        if cert:
            lv = cert["levels"]
            c = f"  certificate: {sum(1 for x in lv if x['solved'])}/{len(lv)} levels BFS-solved"
        print(f"{g.slug:24} tier {g.tier}  {g.title} - {g.author}{c}")


def cmd_show(args):
    g = load_games([args.game])[0]
    with Engine() as eng:
        eng.load(g.source_text, level=0, seed=0)
        obs = eng.set_level(args.level)
        if obs["messages_before"]:
            print("Messages before level:\n  " + "\n  ".join(obs["messages_before"]) + "\n")
        print("Available actions:", " ".join(obs["actions"]))
        print(format_observation(obs, glyphs_in(obs["map"]), header=f"{g.title}: level {args.level + 1} of {obs['n_levels']}"))


def cmd_play(args):
    g = load_games([args.game])[0]
    with Engine() as eng:
        eng.load(g.source_text, level=0, seed=0)
        obs = eng.set_level(args.level)
        print(format_observation(obs, glyphs_in(obs["map"])))
        print("type actions separated by spaces (up/down/left/right/action/undo/restart, or w/a/s/d/x/z/r), q to quit")
        keymap = {"w": "up", "a": "left", "s": "down", "d": "right", "x": "action", "z": "undo", "r": "restart"}
        n = 0
        while True:
            try:
                line = input("> ").strip().lower()
            except EOFError:
                break
            if line in ("q", "quit"):
                break
            acts = [keymap.get(t, t) for t in line.split()]
            step = eng.step(acts)
            n += step["executed"]
            print(format_observation(step, glyphs_in(step["map"])))
            print(f"actions so far: {n}")
            if step["won"]:
                print("LEVEL COMPLETE")
                break


def cmd_screen(args):
    games = load_games(args.games or None, args.tiers or None)
    certs = screen_games(games, args.max_expansions, args.max_seconds, workers=args.workers)
    print(summarize(certs))


def cmd_run(args):
    games = load_games(args.games or None, args.tiers or None)
    run_id = args.run_id or f"{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{args.agent}-{args.mode}"
    run_dir = RUNS_DIR / run_id
    budget = Budget(max_turns=args.max_turns, max_actions=args.max_actions, max_actions_per_turn=args.actions_per_turn,
                    stop_after_consecutive_fails=args.stop_after)
    logger.info("run {} -> {} ({} games, {} workers)", run_id, run_dir, len(games), args.workers)
    run_dir.mkdir(parents=True, exist_ok=True)
    meta_path = run_dir / "run.json"
    prev_games = json.loads(meta_path.read_text()).get("games", []) if meta_path.exists() else []
    meta_path.write_text(json.dumps({"run_id": run_id, "agent": args.agent, "model": args.model,
        "effort": args.effort, "mode": args.mode, "budget": budget.__dict__, "levels": args.levels,
        "games": sorted(set(prev_games) | {g.slug for g in games}),  # adding games to an existing run keeps the old list
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=1))

    def one(g):
        agent = make_agent(args.agent, model=args.model, effort=args.effort, seed=args.seed)
        try:
            return run_game(agent, g, run_dir, mode=args.mode, budget=budget, levels=_levels_arg(args.levels))
        except Exception:  # noqa: BLE001 - one game must not kill the run
            logger.exception("game {} failed", g.slug)
            return None

    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(one, games))
    print(report(run_dir))


def cmd_rerun(args):
    """Re-run the levels of a run that ended in a harness error, plus games never started."""
    from concurrent.futures import ThreadPoolExecutor

    from .score import parse_levels_arg

    run_dir = RUNS_DIR / args.run_id
    meta = json.loads((run_dir / "run.json").read_text())
    b = meta["budget"]
    budget = Budget(max_turns=b["max_turns"], max_actions=b["max_actions"], max_actions_per_turn=b["max_actions_per_turn"],
                    stop_after_consecutive_fails=b["stop_after_consecutive_fails"])
    wanted = parse_levels_arg(meta.get("levels"))
    jobs = []
    for g in load_games(meta["games"]):
        sp = run_dir / f"{g.slug}.summary.json"
        if not sp.exists():
            jobs.append((g, wanted, False))
            continue
        summary = json.loads(sp.read_text())
        results = summary["results"]
        attempted = {r["level"] for r in results}
        errored = [r["level"] for r in results if r.get("error")]
        # levels never attempted count only when the game stopped because of errors (not after genuine failures)
        with Engine() as eng:
            n = eng.load(g.source_text, level=0)["n_levels"]
        last = max(attempted) if attempted else -1
        stopped_on_error = bool(results) and any(r["level"] == last and r.get("error") for r in results)
        interrupted = summary.get("finished_at") is None  # summary rebuilt by `pb recover` from an interrupted run
        missing = ([lv for lv in (wanted if wanted is not None else range(n)) if lv < n and lv not in attempted]
                   if (stopped_on_error or interrupted) else [])
        todo = sorted(set(errored) | set(missing))
        if todo:
            jobs.append((g, todo, True))
    jobs.sort(key=lambda j: (j[0].tier, len(j[1]), j[0].slug))
    logger.info("rerun {}: {} job(s): {}", args.run_id, len(jobs), [(g.slug, lv) for g, lv, _ in jobs])

    def one(job):
        g, lv, merge = job
        agent = make_agent(meta["agent"], model=meta.get("model"), effort=meta.get("effort"))
        try:
            return run_game(agent, g, run_dir, mode=meta["mode"], budget=budget, levels=lv, merge=merge)
        except Exception:  # noqa: BLE001
            logger.exception("rerun of {} failed", g.slug)
            return None

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(one, jobs))
    print(report(run_dir))


def cmd_recover(args):
    """Merge completed levels found only in the JSONL turn logs (a rerun interrupted before its game finished) into
    the summaries. A level counts as completed when its last attempt was won, gave up, or exhausted a budget."""
    run_dir = RUNS_DIR / args.run_id
    meta = json.loads((run_dir / "run.json").read_text())
    b = meta["budget"]
    merged = 0
    for jl in sorted(run_dir.glob("*.jsonl")):
        slug = jl.name[:-6]
        sp = run_dir / f"{slug}.summary.json"
        if sp.exists():
            summary = json.loads(sp.read_text())
        else:  # a game interrupted before its summary was written: build one from the terminal attempts in the log
            g = load_games([slug])[0]
            with Engine() as eng:
                n_levels = eng.load(g.source_text, level=0, seed=0)["n_levels"]
            summary = {"game": slug, "title": g.title, "tier": g.tier, "agent": meta["agent"], "model": meta.get("model") or meta["agent"],
                       "mode": meta["mode"], "budget": b, "n_levels": n_levels, "levels_attempted": [], "results": [],
                       "finished_at": None, "recovered_from_log": True}
        by_level = {r["level"]: r for r in summary["results"]}
        attempts: dict[int, list] = {}
        for line in jl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            t = json.loads(line)
            if t["turn"] == 1:
                attempts[t["level"]] = []
            attempts.setdefault(t["level"], []).append(t)
        for level, ts in attempts.items():
            last = ts[-1]
            terminal = last["won"] or last["gave_up"] or len(ts) >= b["max_turns"] or last["actions_used"] >= b["max_actions"] \
                or last.get("stop_reason") == "refusal"
            existing = by_level.get(level)
            if not terminal or (existing and not existing.get("error")):
                continue
            usage: dict = {}
            for t in ts:
                for k, v in (t.get("usage") or {}).items():
                    usage[k] = usage.get(k, 0) + (float(v) if k.startswith("cost") else int(v))
            ref = None
            cert = next((g for g in load_games([slug])), None)
            if cert is not None:
                sol = cert.reference_solution(level)
                ref = len(sol) if sol else None
            by_level[level] = {
                "game": slug, "level": level, "solved": bool(last["won"]), "turns": len(ts), "actions": last["actions_used"],
                "gave_up": bool(last["gave_up"]), "empty_turns": sum(1 for t in ts if not t["actions"]), "reference_length": ref,
                "seconds": round(sum(t.get("seconds", 0) for t in ts), 1), "usage": usage,
                "stop_reason": last.get("stop_reason"), "error": None, "recovered_from_log": True,
            }
            merged += 1
            logger.info("{} L{}: recovered from log ({})", slug, level, "solved" if last["won"] else "unsolved")
        summary["results"] = [by_level[k] for k in sorted(by_level)]
        summary["levels_attempted"] = sorted(by_level)
        sp.write_text(json.dumps(summary, indent=1))
    print(f"recovered {merged} level result(s)")


def cmd_score(args):
    print(report(RUNS_DIR / args.run_id))


def cmd_report(args):
    from pathlib import Path

    from .report import build_report
    from .report_html import write_html

    out = Path(args.out) if args.out else RUNS_DIR / "reports" / "-".join(args.run_ids)
    path = build_report(args.run_ids, out, title=args.title)
    html_path = write_html(path.with_suffix(".json"), path.with_suffix(".html"))
    print(path.read_text(encoding="utf-8"))
    print(f"\nwritten: {path}, {path.with_suffix('.json')}, {html_path}")


def cmd_add_gist(args):
    """Fetch a game from its gist (play.html?p=<id>) into games/<slug>/ and compile-check it."""
    import re
    import urllib.request

    from . import GAMES_DIR
    from .source import parse_source

    gist_id = re.sub(r".*[?&]p=", "", args.gist)
    ctx = None
    try:  # uv-managed Pythons may lack a system CA bundle; certifi ships with the SDK's HTTP stack
        import ssl

        import certifi

        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    with urllib.request.urlopen(f"https://api.github.com/gists/{gist_id}", timeout=30, context=ctx) as r:
        meta = json.load(r)
    files = meta.get("files", {})
    entry = files.get("script.txt") or next((f for f in files.values() if f["filename"].endswith(".txt")), None)
    if entry is None:
        raise SystemExit(f"no script.txt in gist {gist_id}: {list(files)}")
    with urllib.request.urlopen(entry["raw_url"], timeout=30, context=ctx) as r:
        source = r.read().decode("utf-8")
    with Engine() as eng:
        info = eng.load(source, level=0)
    src = parse_source(source)
    flags = info["metadata"]
    warn = [k for k in ("realtime_interval",) if flags.get(k)] + (["random"] if re.search(r"\brandom\b", src.rules_text, re.I) else [])
    path = GAMES_DIR / args.slug
    path.mkdir(parents=True, exist_ok=True)
    (path / "game.txt").write_text(source, encoding="utf-8")
    q = lambda v: " ".join(str(v).split())[:200].replace("\\", "/").replace('"', "'")  # noqa: E731 - one-line TOML strings
    (path / "game.toml").write_text(
        f'slug = "{args.slug}"\ntitle = "{q(src.title)}"\nauthor = "{q(src.author)}"\nhomepage = "{q(src.prelude.get("homepage", ""))}"\n'
        f'tier = "{args.tier}"\nsource = "gist {gist_id}"\nurl = "https://www.puzzlescript.net/play.html?p={gist_id}"\n')
    print(f"added {args.slug}: {src.title!r} by {src.author!r}, {info['n_levels']} map levels, flags={flags}")
    if warn:
        print(f"WARNING: uses {warn}; out of scope for v1 (non-deterministic or realtime)")


def main(argv=None):
    p = argparse.ArgumentParser(prog="pb", description="PuzzleBench")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_game_filters(sp):
        sp.add_argument("--games", nargs="*", help="game slugs (default: all)")
        sp.add_argument("--tiers", nargs="*", help="A B C")

    sp = sub.add_parser("games", help="list games"); add_game_filters(sp); sp.set_defaults(fn=cmd_games)
    sp = sub.add_parser("show", help="print a level as the model sees it"); sp.add_argument("game"); sp.add_argument("--level", type=int, default=0); sp.set_defaults(fn=cmd_show)
    sp = sub.add_parser("play", help="play a level in the terminal"); sp.add_argument("game"); sp.add_argument("--level", type=int, default=0); sp.set_defaults(fn=cmd_play)
    sp = sub.add_parser("screen", help="BFS difficulty certificate for every level"); add_game_filters(sp)
    sp.add_argument("--max-expansions", type=int, default=200_000); sp.add_argument("--max-seconds", type=float, default=60.0)
    sp.add_argument("--workers", type=int, default=4); sp.set_defaults(fn=cmd_screen)
    sp = sub.add_parser("run", help="run an agent over games"); add_game_filters(sp)
    sp.add_argument("--agent", default="claude-code", choices=["random", "oracle", "claude", "claude-code", "codex"])
    sp.add_argument("--model", default=None, help="claude*: model id (default claude-opus-5); codex: model id")
    sp.add_argument("--effort", default="high")
    sp.add_argument("--workers", type=int, default=1, help="games run in parallel")
    sp.add_argument("--mode", default="discovery", choices=["discovery", "rules"])
    sp.add_argument("--levels", help="e.g. 0-2,5"); sp.add_argument("--max-turns", type=int, default=30)
    sp.add_argument("--max-actions", type=int, default=300); sp.add_argument("--actions-per-turn", type=int, default=20)
    sp.add_argument("--stop-after", type=int, default=3, help="stop a game after N consecutive unsolved levels")
    sp.add_argument("--seed", type=int, default=0); sp.add_argument("--run-id"); sp.set_defaults(fn=cmd_run)
    sp = sub.add_parser("score", help="score a run directory"); sp.add_argument("run_id"); sp.set_defaults(fn=cmd_score)
    sp = sub.add_parser("recover", help="merge completed levels from interrupted reruns (JSONL) into summaries"); sp.add_argument("run_id"); sp.set_defaults(fn=cmd_recover)
    sp = sub.add_parser("rerun", help="re-run errored levels (and unstarted games) of a run"); sp.add_argument("run_id")
    sp.add_argument("--workers", type=int, default=4); sp.set_defaults(fn=cmd_rerun)
    sp = sub.add_parser("report", help="compare runs: markdown + json report"); sp.add_argument("run_ids", nargs="+")
    sp.add_argument("--out", help="output directory (default runs/reports/<ids>)"); sp.add_argument("--title", default="PuzzleBench report"); sp.set_defaults(fn=cmd_report)
    sp = sub.add_parser("add-gist", help="fetch a game from its gist id or play.html URL into games/<slug>")
    sp.add_argument("gist"); sp.add_argument("slug"); sp.add_argument("--tier", default="C"); sp.set_defaults(fn=cmd_add_gist)

    args = p.parse_args(argv)
    logger.remove()
    logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> <level>{level: <7}</level> {message}")
    args.fn(args)


if __name__ == "__main__":
    main()
