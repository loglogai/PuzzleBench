import json

import pytest

from puzzlebench.agents.cli import parse_claude_json, parse_codex_events


def test_parse_codex_events():
    out = "\n".join([
        "Reading additional input from stdin...",
        json.dumps({"type": "thread.started", "thread_id": "t-1"}),
        json.dumps({"type": "turn.started"}),
        json.dumps({"type": "item.completed", "item": {"type": "command_execution", "command": "ls"}}),
        json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "ACTIONS: up"}}),
        json.dumps({"type": "turn.completed", "usage": {"input_tokens": 100, "cached_input_tokens": 60, "output_tokens": 7, "reasoning_output_tokens": 5}}),
    ])
    p = parse_codex_events(out)
    assert p["thread_id"] == "t-1" and p["text"] == "ACTIONS: up" and p["tool_calls"] == 1 and p["commands"] == ["ls"]
    assert p["usage"] == {"input_tokens": 40, "output_tokens": 7, "cache_read_input_tokens": 60, "cache_creation_input_tokens": 0, "thinking_tokens": 5}
    with pytest.raises(RuntimeError):
        parse_codex_events(json.dumps({"type": "turn.failed", "error": "boom"}))
    # a transient reconnect notice followed by a completed turn is not an error
    ok = "\n".join([
        json.dumps({"type": "thread.started", "thread_id": "t-2"}),
        json.dumps({"type": "error", "message": "Reconnecting... 2/5 (unexpected status 503)"}),
        json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "ACTIONS: down"}}),
        json.dumps({"type": "turn.completed", "usage": {"input_tokens": 10, "cached_input_tokens": 0, "output_tokens": 3}}),
    ])
    assert parse_codex_events(ok)["text"] == "ACTIONS: down"
    with pytest.raises(RuntimeError):  # an error with no completed turn is fatal
        parse_codex_events(json.dumps({"type": "error", "message": "stream disconnected"}))


def test_parse_claude_json():
    d = {"result": "ACTIONS: left", "stop_reason": "end_turn", "total_cost_usd": 0.01, "is_error": False,
         "usage": {"input_tokens": 2, "output_tokens": 9, "cache_read_input_tokens": 500, "cache_creation_input_tokens": 0, "output_tokens_details": {"thinking_tokens": 4}},
         "modelUsage": {"claude-haiku-4-5-20251001": {}, "claude-opus-5[1m]": {"canonicalModel": "claude-opus-5"}}}
    text, usage, stop, model = parse_claude_json(json.dumps(d), "x")
    assert text == "ACTIONS: left" and stop == "end_turn" and model == "claude-opus-5"
    assert usage["cache_read_input_tokens"] == 500 and usage["thinking_tokens"] == 4 and usage["cost_usd"] == 0.01
    with pytest.raises(RuntimeError):
        parse_claude_json(json.dumps({**d, "is_error": True, "api_error_status": 429}), "x")

