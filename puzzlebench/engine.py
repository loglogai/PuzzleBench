"""Client for the PuzzleScript daemon (engine/psd.js): one Node process per Engine instance."""

from __future__ import annotations

import json
import subprocess
from typing import Any

from loguru import logger

from . import ENGINE_PATH

ACTIONS = ("up", "down", "left", "right", "action", "undo", "restart")
SEED = 0  # fixed engine RNG seed: games that use `random` rules are deterministic for a given seed


class EngineError(RuntimeError):
    pass


class Engine:
    def __init__(self, psd_path=None):
        self.psd_path = str(psd_path or ENGINE_PATH)
        self._proc = subprocess.Popen(
            ["node", self.psd_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self._next_id = 0
        self.call("ping")

    # -- protocol -------------------------------------------------------------------------
    def call(self, op: str, **params: Any) -> dict:
        if self._proc.poll() is not None:
            raise EngineError(f"daemon exited with code {self._proc.returncode}: {self._proc.stderr.read()[-2000:]}")
        self._next_id += 1
        req = {"id": self._next_id, "op": op, **params}
        assert self._proc.stdin and self._proc.stdout
        self._proc.stdin.write(json.dumps(req) + "\n")
        self._proc.stdin.flush()
        line = self._proc.stdout.readline()
        if not line:
            err = self._proc.stderr.read()[-2000:] if self._proc.stderr else ""
            raise EngineError(f"daemon closed the connection during {op}: {err}")
        res = json.loads(line)
        if not res.get("ok"):
            raise EngineError(f"{op}: {res.get('error')}")
        return res

    # -- convenience ----------------------------------------------------------------------
    def load(self, source: str, level: int = 0, seed: int | None = None) -> dict:
        return self.call("load", source=source, level=level, seed=seed)

    def set_level(self, level: int, seed: int | None = SEED) -> dict:
        return self.call("set_level", level=level, seed=seed)

    def observe(self) -> dict:
        return self.call("observe")

    def step(self, actions: list[str]) -> dict:
        return self.call("step", actions=list(actions))

    def bfs(self, max_expansions: int = 200_000, max_seconds: float = 60.0) -> dict:
        return self.call("bfs", max_expansions=max_expansions, max_seconds=max_seconds)

    def close(self) -> None:
        if self._proc.poll() is None:
            try:
                self.call("quit")
            except Exception:  # noqa: BLE001 - best effort shutdown
                pass
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                logger.warning("daemon did not exit, killing it")
                self._proc.kill()

    def __enter__(self) -> "Engine":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
