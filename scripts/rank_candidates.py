"""Rank screened candidate games by search hardness and print a promotion table.

usage: uv run python scripts/rank_candidates.py [--promote slug:TIER ...]
Hardness = share of levels BFS could not solve within the certificate budget; ties broken by longest solution.
--promote moves games/candidates/<slug> to games/<slug> with the given tier (A/B/C).
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from puzzlebench import GAMES_DIR  # noqa: E402

try:
    import tomllib
except ImportError:  # pragma: no cover
    tomllib = None


def main(argv: list[str]) -> None:
    cand = GAMES_DIR / "candidates"
    rows = []
    for p in sorted(cand.iterdir()):
        toml = p / "game.toml"
        cert = p / "certificate.json"
        if not toml.exists():
            continue
        meta = tomllib.loads(toml.read_text()) if tomllib else {}
        flags = meta.get("flags", "")
        if not cert.exists():
            rows.append((p.name, meta.get("title", ""), flags, None, None, None, None, None))
            continue
        c = json.loads(cert.read_text())
        lv = c["levels"]
        n = len(lv)
        unsolved = sum(1 for x in lv if not x["solved"])
        maxlen = max((x["solution_length"] or 0) for x in lv) if lv else 0
        first_unsolved = next((x["level"] + 1 for x in lv if not x["solved"]), None)
        rows.append((p.name, meta.get("title", ""), flags, n, unsolved, round(unsolved / n, 2) if n else None, maxlen, first_unsolved))
    rows.sort(key=lambda r: (-(r[5] or 0), -(r[6] or 0)))
    print(f"{'slug':26} {'levels':>6} {'unsolved':>8} {'share':>5} {'maxlen':>6} {'1st_uns':>7}  flags  title")
    for r in rows:
        slug, title, flags, n, uns, share, maxlen, fu = r
        if n is None:
            print(f"{slug:26} {'-':>6} {'-':>8} {'-':>5} {'-':>6} {'-':>7}  {flags:6} {title} (not screened)")
        else:
            print(f"{slug:26} {n:6} {uns:8} {share:5} {maxlen:6} {str(fu or '-'):>7}  {flags:6} {title}")
    promote = [a.split(":") for a in argv if ":" in a]
    for slug, tier in promote:
        src, dst = cand / slug, GAMES_DIR / slug
        if not src.exists():
            print(f"promote: {slug} not found"); continue
        toml = src / "game.toml"
        text = toml.read_text().replace('tier = "?"', f'tier = "{tier}"')
        toml.write_text(text)
        shutil.move(str(src), str(dst))
        print(f"promoted {slug} -> games/{slug} (tier {tier})")


if __name__ == "__main__":
    main(sys.argv[1:])
