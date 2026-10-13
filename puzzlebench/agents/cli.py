"""Agents backed by the Claude Code and Codex CLIs.

Both run one CLI invocation per turn and keep one conversation per level (Claude Code: --session-id/--resume;
Codex: `codex exec resume <thread>`). Tools are disabled for Claude Code (`--tools ""`); Codex keeps its read-only
sandbox, so command executions are counted and reported instead.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from loguru import logger

from .base import Agent, Reply

RESET_RE = re.compile(r"resets?\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)\s*\((UTC)\)", re.I)
MAX_RATE_LIMIT_WAIT = float(os.environ.get("PB_MAX_RATE_LIMIT_WAIT", 4 * 3600))
CLI_TIMEOUT = float(os.environ.get("PB_CLI_TIMEOUT", 900))
CLI_IDLE_TIMEOUT = float(os.environ.get("PB_CLI_IDLE", 180))


def _env(**extra: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    env.update(extra)
    return env


def rate_limit_wait(text: str) -> float | None:
    """Seconds to wait if `text` reports an HTTP 429 / provider throttle, else None."""
    low = text.lower()
    if '"api_error_status":429' not in low and "rate_limit" not in low and "rate limit" not in low:
        return None
    m = RESET_RE.search(text)
    if m:
        from datetime import datetime, timedelta, timezone

        hour = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
        minute = int(m.group(2) or 0)
        now = datetime.now(timezone.utc)
        reset = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if reset <= now:
            reset += timedelta(days=1)
        return (reset - now).total_seconds() + 90
    return 300.0


def _run(cmd_factory, env: dict, cwd: str, timeout: float, attempts: int = 3, tool: str = "cli") -> subprocess.CompletedProcess:
    last: Exception | None = None
    i = 0
    waited = 0.0
    while i < attempts:
        cmd = cmd_factory()
        try:
            proc = subprocess.run(cmd, env=env, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  timeout=timeout)
        except subprocess.TimeoutExpired as e:
            last = e
            i += 1
            logger.warning("{} timed out after {}s (attempt {})", tool, timeout, i)
            continue
        if proc.returncode == 0 and proc.stdout.strip() and rate_limit_wait(proc.stdout) is None:
            return proc
        wait = rate_limit_wait(proc.stdout + proc.stderr)
        if wait is not None and waited + wait <= MAX_RATE_LIMIT_WAIT:
            logger.warning("{} throttled: pausing {:.0f}s", tool, wait)
            time.sleep(wait)
            waited += wait
            continue
        last = RuntimeError(f"{tool} exit {proc.returncode}: {proc.stderr[-800:]} {proc.stdout[-400:]}")
        i += 1
        logger.warning("{} failed (attempt {}): {}", tool, i, str(last)[:300])
        time.sleep(5 * i)
    raise RuntimeError(f"{tool} failed after {attempts} attempts: {last}")


def parse_codex_events(stdout: str) -> dict:
    """Parse `codex exec --json` JSONL events into text, usage, tool calls, thread id. Raises on turn.failed/error."""
    out: dict = {"text": "", "usage": {}, "tool_calls": 0, "commands": [], "thread_id": None}
    soft_errors: list[str] = []
    completed = False
    for line in stdout.splitlines():
        if not line.startswith("{"):
            continue
        ev = json.loads(line)
        t = ev.get("type")
        if t == "thread.started":
            out["thread_id"] = ev.get("thread_id")
        elif t == "item.completed":
            item = ev.get("item", {})
            if item.get("type") == "agent_message":
                out["text"] = item.get("text", "")
            elif item.get("type") == "command_execution":
                out["tool_calls"] += 1
                out["commands"].append(str(item.get("command", ""))[:200])
        elif t == "turn.completed":
            completed = True
            u = ev.get("usage", {})
            out["usage"] = {
                "input_tokens": u.get("input_tokens", 0) - u.get("cached_input_tokens", 0),
                "output_tokens": u.get("output_tokens", 0),
                "cache_read_input_tokens": u.get("cached_input_tokens", 0),
                "cache_creation_input_tokens": u.get("cache_write_input_tokens", 0),
                "thinking_tokens": u.get("reasoning_output_tokens", 0),
            }
        elif t == "turn.failed":
            raise RuntimeError(f"codex turn.failed: {json.dumps(ev)[:400]}")
        elif t == "error":
            soft_errors.append(str(ev.get("message", ev))[:300])
    if not completed:
        raise RuntimeError("codex error: " + (soft_errors[-1] if soft_errors else "no turn.completed in output"))
    return out


def parse_claude_json(stdout: str, fallback_model: str) -> tuple[str, dict, str | None, str]:
    """Parse `claude -p --output-format json` output into (text, usage, stop_reason, model). Raises on is_error."""
    d = json.loads(stdout)
    if d.get("is_error"):
        raise RuntimeError(f"claude error: {d.get('api_error_status')} {str(d.get('result'))[:300]}")
    u = d.get("usage", {})
    model_used = next((v.get("canonicalModel", k) for k, v in d.get("modelUsage", {}).items()
                       if not k.startswith("claude-haiku")), fallback_model)
    usage = {
        "input_tokens": u.get("input_tokens", 0),
        "output_tokens": u.get("output_tokens", 0),
        "cache_read_input_tokens": u.get("cache_read_input_tokens", 0),
        "cache_creation_input_tokens": u.get("cache_creation_input_tokens", 0),
        "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens", 0),
        "cost_usd": d.get("total_cost_usd", 0.0),
    }
    return d.get("result", ""), usage, d.get("stop_reason"), model_used


class StalledCall(RuntimeError):
    pass


def run_claude_stream(cmd: list[str], env: dict, cwd: str, idle_timeout: float, total_timeout: float) -> dict:
    """Run `claude -p ... --output-format stream-json` and return the final result event."""
    import selectors

    with tempfile.NamedTemporaryFile(prefix="pb-claude-err-", suffix=".log", delete=False) as errf:
        err_path = errf.name
    proc = subprocess.Popen(cmd, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=open(err_path, "w"), text=True, encoding="utf-8")
    sel = selectors.DefaultSelector()
    sel.register(proc.stdout, selectors.EVENT_READ)
    start = time.time()
    last_progress = start
    result: dict | None = None
    events = 0
    recent: list[str] = []
    try:
        while True:
            if proc.poll() is not None and not sel.select(0):
                break
            now = time.time()
            if now - start > total_timeout:
                proc.kill()
                raise subprocess.TimeoutExpired(cmd, total_timeout)
            if now - last_progress > idle_timeout:
                proc.kill()
                raise StalledCall(f"no progress for {idle_timeout:.0f}s after {events} events ({now - start:.0f}s in); last events: {recent[-5:]}")
            ready = sel.select(timeout=5)
            if not ready:
                continue
            line = proc.stdout.readline()
            if not line:
                break
            events += 1
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind = f'{ev.get("type")}/{ev.get("subtype", "") or (ev.get("event") or {}).get("type", "")}'
            recent.append(kind)
            if ev.get("type") in ("stream_event", "assistant", "result") or ev.get("subtype") == "thinking_tokens":
                last_progress = time.time()
            if ev.get("type") == "result":
                result = ev
    finally:
        sel.close()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    err_tail = Path(err_path).read_text(errors="replace")[-800:]
    Path(err_path).unlink(missing_ok=True)
    if result is None:
        raise RuntimeError(f"claude exit {proc.returncode} without a result event: {err_tail}")
    return result


class ClaudeCodeAgent(Agent):
    name = "claude-code"

    def __init__(self, model: str = "claude-opus-5", effort: str = "high", timeout: float | None = None):
        self.model = model
        self.effort = effort
        self.timeout = timeout or CLI_TIMEOUT
        self.workdir = tempfile.mkdtemp(prefix="pb-claude-")
        self.session_id: str | None = None
        self.first_turn = True

    def start_level(self, game_slug: str, level: int, n_levels: int, reference_solution: list[str] | None) -> None:
        self.session_id = str(uuid.uuid4())
        self.first_turn = True

    def act(self, system: str, user: str, available_actions: list[str], turn: int) -> Reply:
        assert self.session_id
        base = ["claude", "-p", user, "--output-format", "stream-json", "--verbose", "--include-partial-messages",
                "--max-turns", "1", "--tools", "", "--system-prompt", system, "--model", self.model, "--effort", self.effort]
        env = _env()
        t0 = time.time()
        attempts = 0
        stalls = 0
        waited = 0.0
        last_err: Exception | None = None
        while attempts < 3:
            if self.first_turn and attempts > 0:
                self.session_id = str(uuid.uuid4())
            cmd = base + (["--session-id", self.session_id] if self.first_turn else ["--resume", self.session_id])
            try:
                result = run_claude_stream(cmd, env, self.workdir, CLI_IDLE_TIMEOUT, self.timeout)
            except StalledCall as e:
                stalls += 1
                logger.warning("claude stalled ({}), retrying: {}", stalls, e)
                if stalls >= 6:
                    raise RuntimeError(f"claude stalled {stalls} times: {e}")
                continue
            except subprocess.TimeoutExpired:
                attempts += 1
                last_err = RuntimeError(f"claude timed out after {self.timeout:.0f}s")
                logger.warning("claude timed out after {}s (attempt {})", self.timeout, attempts)
                continue
            except RuntimeError as e:
                attempts += 1
                last_err = e
                logger.warning("claude failed (attempt {}): {}", attempts, str(e)[:300])
                time.sleep(5 * attempts)
                continue
            raw = json.dumps(result)
            wait = rate_limit_wait(raw) if result.get("is_error") else None
            if wait is not None and waited + wait <= MAX_RATE_LIMIT_WAIT:
                logger.warning("claude throttled: pausing {:.0f}s", wait)
                time.sleep(wait)
                waited += wait
                continue
            text, usage, stop_reason, model_used = parse_claude_json(raw, self.model)
            self.first_turn = False
            return Reply(text=text, usage=usage, stop_reason=stop_reason, model=model_used,
                         meta={"seconds": round(time.time() - t0, 1), "tool_calls": 0, "session_id": self.session_id,
                               "stalls": stalls})
        raise RuntimeError(f"claude failed after {attempts} attempts: {last_err}")

    def __del__(self):
        shutil.rmtree(self.workdir, ignore_errors=True)


class CodexAgent(Agent):
    name = "codex"

    def __init__(self, model: str | None = None, effort: str = "high", timeout: float | None = None):
        self.effort = effort
        self.timeout = timeout or CLI_TIMEOUT
        self.model = model or "gpt-6-astra"
        self.explicit_model = model
        self.workdir = tempfile.mkdtemp(prefix="pb-codex-")
        self.thread_id: str | None = None

    def start_level(self, game_slug: str, level: int, n_levels: int, reference_solution: list[str] | None) -> None:
        self.thread_id = None

    def act(self, system: str, user: str, available_actions: list[str], turn: int) -> Reply:
        common = ["--json", "-c", f'model_reasoning_effort="{self.effort}"', "--skip-git-repo-check"]
        if self.thread_id is None:
            prompt = f"{system}\n\nDo not run commands or write code; answer directly.\n\n{user}"
            cmd = ["codex", "exec", *common, "-s", "read-only", "-C", self.workdir]
            if self.explicit_model:
                cmd += ["-m", self.explicit_model]
            cmd.append(prompt)
        else:
            cmd = ["codex", "exec", "resume", self.thread_id, *common, user]
        t0 = time.time()
        proc = _run(lambda: cmd, _env(), self.workdir, self.timeout, tool="codex")
        parsed = parse_codex_events(proc.stdout)
        text, usage, tool_calls, commands = parsed["text"], parsed["usage"], parsed["tool_calls"], parsed["commands"]
        self.thread_id = parsed["thread_id"] or self.thread_id
        if self.thread_id is None:
            raise RuntimeError("codex: no thread id in output: " + proc.stdout[:400])
        if tool_calls:
            logger.warning("codex ran {} command(s) on turn {}: {}", tool_calls, turn, commands[:3])
        return Reply(text=text, usage=usage, stop_reason="end_turn", model=self.model,
                     meta={"seconds": round(time.time() - t0, 1), "tool_calls": tool_calls, "commands": commands,
                           "thread_id": self.thread_id})

    def __del__(self):
        shutil.rmtree(self.workdir, ignore_errors=True)
