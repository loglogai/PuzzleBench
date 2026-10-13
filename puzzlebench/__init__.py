"""PuzzleBench: benchmark frontier models on the hardest PuzzleScript games."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_PATH = REPO_ROOT / "engine" / "psd.js"
GAMES_DIR = REPO_ROOT / "games"
RUNS_DIR = REPO_ROOT / "runs"
