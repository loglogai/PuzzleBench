"""Game registry: games/<slug>/game.txt + game.toml (+ certificate.json written by `pb screen`)."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from . import GAMES_DIR
from .source import GameSource, parse_source


@dataclass
class Game:
    slug: str
    path: Path
    title: str
    author: str
    tier: str
    url: str
    meta: dict

    @cached_property
    def source_text(self) -> str:
        return (self.path / "game.txt").read_text(encoding="utf-8")

    @cached_property
    def source(self) -> GameSource:
        return parse_source(self.source_text)

    @property
    def certificate_path(self) -> Path:
        return self.path / "certificate.json"

    def certificate(self) -> dict | None:
        if self.certificate_path.exists():
            return json.loads(self.certificate_path.read_text())
        return None

    def reference_solution(self, level: int) -> list[str] | None:
        cert = self.certificate()
        if not cert:
            return None
        for lv in cert["levels"]:
            if lv["level"] == level and lv.get("solved"):
                return lv["solution"]
        return None


def load_game(slug: str, games_dir: Path = GAMES_DIR) -> Game:
    path = games_dir / slug
    if not path.exists():  # archived (saturated) games keep their data under games/archive/
        for sub in ("archive", "candidates"):
            if (games_dir / sub / slug / "game.toml").exists():
                path = games_dir / sub / slug
                break
    meta = tomllib.loads((path / "game.toml").read_text())
    return Game(
        slug=meta.get("slug", slug),
        path=path,
        title=meta.get("title", slug),
        author=meta.get("author", ""),
        tier=meta.get("tier", "?"),
        url=meta.get("url", ""),
        meta=meta,
    )


def load_games(slugs: list[str] | None = None, tiers: list[str] | None = None, games_dir: Path = GAMES_DIR) -> list[Game]:
    if slugs:
        games = [load_game(s, games_dir) for s in slugs]
    else:
        games = [load_game(p.name, games_dir) for p in sorted(games_dir.iterdir())
                 if (p / "game.toml").exists() and p.name not in ("archive", "candidates")]
    if tiers:
        games = [g for g in games if g.tier in tiers]
    return games
