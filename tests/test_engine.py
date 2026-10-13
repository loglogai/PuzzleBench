from puzzlebench.engine import Engine, EngineError
from puzzlebench.games import load_game


def test_sokoban_round_trip():
    g = load_game("sokoban_basic")
    with Engine() as eng:
        info = eng.load(g.source_text, level=0)
        assert info["n_levels"] == 2
        assert info["map"] == ["####..", "#.o#..", "#..###", "#@p..#", "#..*.#", "#..###", "####.."]
        assert set(info["actions"]) == {"up", "down", "left", "right", "action", "undo", "restart"}
        h0 = info["hash"]
        step = eng.step(["right", "up"])
        assert [r["changed"] for r in step["results"]] == [True, False]  # wall above
        assert step["hash"] != h0
        assert eng.step(["undo"])["hash"] == h0
        bfs = eng.bfs(max_expansions=50_000, max_seconds=10)
        assert bfs["solved"] and bfs["solution_length"] == 33
        replay = eng.step(bfs["solution"])
        assert replay["won"] and replay["executed"] == 33
        assert eng.step(["restart"])["hash"] == h0
        assert eng.set_level(1)["level"] == 1


def test_message_levels_are_skipped_and_reported():
    g = load_game("atlas_shrank")
    with Engine() as eng:
        info = eng.load(g.source_text, level=0)
        assert info["n_levels"] == 12 and info["raw_levels"] == 21
        assert info["messages_before"] == ["Demoted again"]
        assert info["metadata"]["flickscreen"] == [18, 11]


def test_compile_error_is_reported():
    with Engine() as eng:
        try:
            eng.load("title broken\n=====\nOBJECTS\n=====\n")
        except EngineError as e:
            assert "compile errors" in str(e)
        else:
            raise AssertionError("expected EngineError")
