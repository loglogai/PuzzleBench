import json

from puzzlebench.agents import OracleAgent, RandomAgent
from puzzlebench.games import load_game
from puzzlebench.runner import Budget, run_game
from puzzlebench.score import game_scores, level_rows


def test_oracle_solves_with_certificate(tmp_path):
    g = load_game("sokoban_basic")
    if not g.certificate_path.exists():
        # build a throwaway certificate for level 0 only
        from puzzlebench.screen import screen_game
        cert = screen_game(g, max_expansions=50_000, max_seconds=10, levels=[0])
        g.certificate_path.write_text(json.dumps(cert))
    summary = run_game(OracleAgent(chunk=10), g, tmp_path, levels=[0], budget=Budget(max_turns=10, max_actions=100))
    r = summary["results"][0]
    assert r["solved"] and r["actions"] == 33 and r["turns"] == 4
    lines = (tmp_path / "sokoban_basic.jsonl").read_text().splitlines()
    assert len(lines) == 4 and json.loads(lines[-1])["won"] is True
    levels = level_rows(tmp_path)
    assert levels["efficiency"][0] == 1.0
    assert game_scores(levels)["weighted_score"][0] == round(1 / 3, 3)  # level 0 of 2, weights 1 and 2


def test_random_agent_runs(tmp_path):
    g = load_game("sokoban_basic")
    summary = run_game(RandomAgent(seed=1), g, tmp_path, levels=[0], budget=Budget(max_turns=3, max_actions=40))
    r = summary["results"][0]
    assert r["turns"] <= 3 and r["actions"] <= 40
