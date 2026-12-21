# PuzzleBench

[![Blog](https://img.shields.io/badge/blog-PuzzleBench-1f6feb)](https://loglog.ai/blog/puzzlebench)

PuzzleBench evaluates whether LLM agents can infer unfamiliar puzzle mechanics purely through interaction, running 31
hard [PuzzleScript](https://www.puzzlescript.net/) games on the unmodified upstream engine in discovery mode (mirroring
ARC-AGI-3). The model receives only the game title, level index, symbol legend, ASCII board, and input vocabulary
(`up`, `down`, `left`, `right`, `action`, `undo`, `restart`) — no rules, no win condition, and no code execution.

This repository includes the vendored MIT PuzzleScript engine wrapped in a JSON-lines daemon (`engine/psd.js`), the
Python runner and scorer (`pb`), BFS shortest-path certificates, all 31 game manifests, and the published evaluation
dataset.

## What it measures

- **Unmodified engine.** `engine/psd.js` wraps upstream PuzzleScript directly and is verified by replaying all 770
  upstream recorded play sessions (`node engine/fidelity_test.js`).
- **Two tracks (`puzzlebench/prompts.py`).** `discovery` (primary: title, legend, ASCII grid, actions only) and `rules`
  (ablation: appends the game's `LEGEND`, `RULES`, and `WINCONDITIONS` verbatim).
- **31-game hard set (286 playable levels across levels 0–11):** 3 familiar Tier A baselines (`microban`, `slidings`,
  `sokoban_basic`), 6 multi-level Tier B packs, and 22 unfamiliar-mechanic Tier C games.
- **Execution protocol (`eval2`).** Models run with zero tools inside an empty working directory. Each turn returns
  reasoning plus `ACTIONS: ...` (up to 20 actions/turn). Levels 0–11 are played in order with a per-level budget of 20
  turns / 200 actions (CLI default: 30 turns / 300 actions), stopping a game after three consecutive misses.

## Results

### 31-game hard set (`max` effort, discovery mode, 286 levels)

Compared against a brute-force breadth-first search solver running directly on the engine (capped at 200,000 state
expansions or 60 seconds per level).

| Agent | Solved / 286 (Wilson 95% CI) | Attempted | Weighted | Tier A | Tier B | Tier C | L10–12 (95% CI) | Eff. | Mean turn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GPT-6 Astra (`max`) | 244 (85.3%; 80.7–88.9%) | 244/276 (88.4%) | 0.806 | 0.924 | 0.873 | 0.771 | 72.3% (34/47; 58.2–83.1%) | 0.557 | 76.9 s |
| Claude Opus 5 (`max`) | 207 (72.4%; 66.9–77.2%) | 207/270 (76.7%) | 0.641 | 0.965 | 0.736 | 0.567 | 42.6% (20/47; 29.5–56.7%) | 0.580 | 348.5 s |
| Brute-force BFS (with engine) | 134 (46.9%; 41.1–52.6%) | 134/286 (46.9%) | — | — | — | — | 21.3% (10/47; 12.0–34.9%) | 1.000 | — |

On the 152 levels where 200k-node BFS timed out or hit its expansion limit, GPT-6 Astra solved 76% (116/152) and Claude
Opus 5 solved 58% (88/152), including games where BFS solved zero levels (`bouncers`, `fall_leaves`, `watch_your_step`,
`sokoban_cubed`). Early levels barely separated the models (`L1–3`, `n = 86`: 94.2% [87.1–97.5%] vs. 89.5% [81.3–94.4%]),
while deeper levels opened a wide margin (`L4–6`, `n = 80`: 92.5% vs. 83.8%; `L7–9`, `n = 73`: 75.3% vs. 58.9%; `L10–12`,
`n = 47`: non-overlapping CIs 72.3% [58.2–83.1%] vs. 42.6% [29.5–56.7%]; full table in `artifacts/depth-cis.json`). Seven Opus 5 levels across four games
(`mazezam`, `dollyban`, `lightdown`, `sokoban_cubed`) hit Claude's 64,000-token single-turn output cap; excluding those
four games leaves Opus's weighted score virtually unchanged (`0.640` vs. `0.641`).

### Effort scaling (14-game discovery suite)

| Run | Effort | Weighted | Solved / played | Eff. | Turns | Mean turn |
|---|---|---:|---:|---:|---:|---:|
| GPT-6 Astra | `max` | 0.976 | 94/96 (97.9%) | 0.656 | 502 | 39.1 s |
| Claude Opus 5 | default | 0.948 | 92/96 (95.8%) | 0.641 | 563 | 75.1 s |
| GPT-6 Astra | `xhigh` | 0.865 | 84/92 (91.3%) | 0.635 | 568 | 29.3 s |
| Claude Fable 5.1 | default | 0.863 | 84/96 (87.5%) | 0.558 | 562 | 90.8 s |
| GPT-6 Astra | default | 0.823 | 81/92 (88.0%) | 0.601 | 618 | 18.2 s |

## Scoring

Implemented in `puzzlebench/score.py`:

- **Index-weighted game score.** Level `l` (0-indexed) receives weight `l + 1`, emphasizing deeper levels within each
  game. Because evaluation caps packs at levels `0–11`, played-range weighted score is the primary metric (full-catalog
  scores understate 20–30 level packs).
- **Action efficiency.** On BFS-certified levels, efficiency is `min(1.15, (reference_actions / actions)^2)` against
  the shortest-path length stored in `games/<slug>/certificate.json`.
- **Harness errors.** Levels terminated by a harness error are marked `error` in the run summary and can be retried in
  place with `pb rerun <run_id>`.

## Running

Requires Node 20+ and [uv](https://docs.astral.sh/uv/) (both provided by `flake.nix`).

```bash
uv sync --group dev
uv run pytest                      # engine round-trip, parser, runner, scoring
node engine/fidelity_test.js       # replays all 770 upstream recorded play sessions

# Fetch the 24 third-party community PuzzleScript gists (7 MIT demo games are vendored directly)
uv run python scripts/fetch_games.py

# Inspect, play, and verify BFS certificates
uv run pb games
uv run pb show heroes_of_sokoban --level 3
uv run pb play zen_puzzle_garden
uv run pb screen --max-expansions 200000

# Baselines and model runs
uv run pb run --agent oracle                                                          # replays BFS solutions
uv run pb run --agent random --games sokoban_basic                                    # floor baseline
uv run pb run --agent claude-code --model claude-opus-5 --effort high --workers 7
uv run pb run --agent codex --model gpt-6-astra --effort high --workers 7
uv run pb run --agent claude --model claude-opus-5 --mode discovery --tiers A B
uv run pb score <run_id>
uv run pb rerun <run_id>
uv run pb report <run_id_1> <run_id_2>
```

| Agent | Backend | Auth |
|---|---|---|
| `claude-code` | `claude -p --output-format stream-json`, `--tools ""`, one session per level | `ANTHROPIC_API_KEY` |
| `codex` | `codex exec` / `codex exec resume`, read-only sandbox | `OPENAI_API_KEY` |
| `claude` | Anthropic Messages SDK, adaptive thinking, prompt caching | `ANTHROPIC_API_KEY` |
| `random`, `oracle` | Local baselines | — |

At `--effort max`, Opus turns can take 20–30 minutes and emit >64k tokens; raise `PB_CLI_TIMEOUT` (default `900` s) as
needed and rely on the idle watchdog (`PB_CLI_IDLE`, default `180` s) for stalls. To add a new PuzzleScript gist, run
`uv run pb add-gist <gist-id-or-url> <slug> --tier C` followed by `uv run pb screen --games <slug>` (games using
`realtime_interval`, `random`, or mouse input are excluded).

## Layout

```
engine/                             Vendored MIT PuzzleScript engine, psd.js JSON-lines daemon, fidelity_test.js
puzzlebench/
    cli.py, runner.py               pb CLI and multi-worker evaluation loop
    engine.py, observe.py           Daemon client and ASCII state renderer
    prompts.py, score.py, screen.py Discovery/rules prompts, weighted/efficiency scoring, BFS certifier
    agents/                         Claude Code, Codex, Anthropic SDK, oracle, and random agents
    report.py, report_html.py       Cross-run Markdown, JSON, and HTML report generators
games/<slug>/                       31 active games: game.toml + certificate.json (+ game.txt for 7 MIT demos)
scripts/                            fetch_games.py (24 community gists), candidate screening & ranking utilities
artifacts/
    eval2-31games.json              31-game hard-set and 14-game effort-scaling dataset
    depth-cis.json                  Wilson 95% confidence intervals overall and by level depth (L1–3 to L10–12)
docs/                               Benchmark design plan (plan.md) and per-run report snapshots (docs/reports/)
tests/                              Unit and engine integration tests
```
