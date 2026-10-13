"""Download missing third-party PuzzleScript gist sources declared in games/*/game.toml."""
import re
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

import certifi

GAMES_DIR = Path(__file__).resolve().parent.parent / "games"
CTX = ssl.create_default_context(cafile=certifi.where())
UA = {"User-Agent": "Mozilla/5.0 (puzzlebench fetch_games)"}


def http_get(url: str) -> tuple[int, str, str]:
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30, context=CTX) as resp:
            return resp.status, resp.geturl(), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, url, ""


def fetch_gist_source(gist_id: str) -> str | None:
    _, final_url, _ = http_get(f"https://gist.github.com/{gist_id}")
    match = re.search(r"gist\.github\.com/([^/]+)/" + re.escape(gist_id), final_url)
    owner = match.group(1) if match else "anonymous"
    for suffix in ("script.txt", ""):
        status, _, body = http_get(f"https://gist.githubusercontent.com/{owner}/{gist_id}/raw/{suffix}")
        if status == 200 and body.strip():
            return body
    return None


def main() -> int:
    fetched = 0
    failed = 0
    for game_dir in sorted(GAMES_DIR.iterdir()):
        toml_path = game_dir / "game.toml"
        txt_path = game_dir / "game.txt"
        if not toml_path.is_file() or txt_path.is_file():
            continue
        toml_text = toml_path.read_text(encoding="utf-8")
        match = re.search(r'^source\s*=\s*"gist\s+([a-f0-9]+)"', toml_text, re.M)
        if not match:
            continue
        gist_id = match.group(1)
        body = fetch_gist_source(gist_id)
        if body is None:
            print(f"FAILED {game_dir.name} (gist {gist_id})", file=sys.stderr)
            failed += 1
        else:
            txt_path.write_text(body, encoding="utf-8")
            print(f"OK     {game_dir.name} (gist {gist_id}, {len(body)} bytes)")
            fetched += 1
    print(f"Done: fetched {fetched}, failed {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
