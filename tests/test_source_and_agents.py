from puzzlebench.agents.base import parse_reply
from puzzlebench.games import load_game
from puzzlebench.observe import diff_maps, format_grid
from puzzlebench.source import parse_source, strip_comments


def test_parse_source_sections():
    g = load_game("sokoban_basic")
    src = g.source
    assert src.title == "Simple Block Pushing Game"
    assert "[ > Player | Crate ] -> [ > Player | > Crate ]" in src.rules_text
    assert "all target on crate" in src.winconditions_text.lower()
    assert "P = Player" in src.legend_text
    assert "levels" in src.sections


def test_strip_nested_comments():
    assert strip_comments("a (b (c) d) e\n(x)\nf") == "a  e\n\nf"


def test_parse_reply():
    avail = ["up", "down", "left", "right", "action", "undo", "restart"]
    acts, gave_up, notes = parse_reply("I think.\nNOTES: crates push\nACTIONS: up, Right right jump undo", avail, 20)
    assert acts == ["up", "right", "right", "undo"] and not gave_up and notes == "crates push"
    assert parse_reply("ACTIONS: giveup", avail, 20)[1] is True
    assert parse_reply("no line here", avail, 20)[0] == []
    assert parse_reply("ACTIONS: up up up up", avail, 2)[0] == ["up", "up"]
    assert parse_reply("ACTIONS: action", ["up", "down", "left", "right"], 5)[0] == []


def test_diff_and_grid():
    changes, total = diff_maps(["ab", "cd"], ["ab", "ce"])
    assert total == 1 and changes == ["(row 1, col 1): d -> e"]
    grid = format_grid(["#p#", "..."])
    assert grid.splitlines()[0].endswith("012") and grid.splitlines()[1].strip().startswith("0")
