"""Fetch PuzzleScript games from gists into games/candidates/<slug>/ without the GitHub API (direct fetch).

usage: uv run python scripts/fetch_candidates.py games/candidates.txt
Each line: <slug> <gist id>. Resolves the gist owner from the gist.github.com redirect, fetches the raw script,
compile-checks it on the engine, and writes game.txt + game.toml (tier "?" until screened). Flags realtime/random.
"""
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import certifi

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from puzzlebench import GAMES_DIR  # noqa: E402
from puzzlebench.engine import Engine, EngineError  # noqa: E402
from puzzlebench.source import parse_source  # noqa: E402

CTX = ssl.create_default_context(cafile=certifi.where())
UA = {"User-Agent": "Mozilla/5.0 (puzzlebench candidate fetch)"}


def get(url: str, timeout: int = 30) -> tuple[int, str, str]:
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.status, r.geturl(), r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""


def fetch_gist(gist_id: str) -> str | None:
    status, final, _ = get(f"https://gist.github.com/{gist_id}")
    m = re.search(r"gist\.github\.com/([^/]+)/" + gist_id, final)
    owner = m.group(1) if m else "anonymous"
    for name in ("script.txt", ""):
        url = f"https://gist.githubusercontent.com/{owner}/{gist_id}/raw/{name}"
        status, _, body = get(url)
        if status == 200 and body.strip():
            return body
    return None


def main(listfile: str) -> None:
    out_dir = GAMES_DIR / "candidates"
    out_dir.mkdir(exist_ok=True)
    q = lambda v: " ".join(str(v).split())[:200].replace("\\", "/").replace('"', "'")  # noqa: E731
    eng = Engine()
    for line in Path(listfile).read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        slug, gist_id = line.split()
        dest = out_dir / slug
        if (dest / "game.txt").exists():
            print(f"{slug:28} already fetched")
            continue
        src = fetch_gist(gist_id)
        if src is None:
            print(f"{slug:28} FETCH FAILED ({gist_id})")
            continue
        try:
            info = eng.load(src, level=0)
        except EngineError as e:
            print(f"{slug:28} COMPILE FAILED: {str(e)[:100]}")
            try:
                eng.close()
            except Exception:  # noqa: BLE001
                pass
            eng = Engine()
            continue
        meta = parse_source(src)
        flags = info["metadata"]
        warn = []
        if flags.get("realtime_interval") is not None:
            warn.append("realtime")
        if re.search(r"\brandom\b", meta.rules_text, re.I):
            warn.append("random")
        dest.mkdir(exist_ok=True)
        (dest / "game.txt").write_text(src, encoding="utf-8")
        (dest / "game.toml").write_text(
            f'slug = "{slug}"\ntitle = "{q(meta.title)}"\nauthor = "{q(meta.author)}"\nhomepage = "{q(meta.prelude.get("homepage", ""))}"\n'
            f'tier = "?"\nsource = "gist {gist_id}"\nurl = "https://www.puzzlescript.net/play.html?p={gist_id}"\n'
            f'flags = "{",".join(warn)}"\n')
        print(f"{slug:28} ok: {meta.title!r} by {meta.author!r}, {info['n_levels']} levels{' [' + ','.join(warn) + ']' if warn else ''}")
        time.sleep(0.5)
    eng.close()


if __name__ == "__main__":
    main(sys.argv[1])
