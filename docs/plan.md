# PuzzleBench: testing frontier models on the hardest PuzzleScript games

*Research + plan, 2026-09-11. Everything marked **verified** was run on this machine today; scripts are in `spikes/`.*

## TL;DR

1. **Simulator:** run the unmodified PuzzleScript engine (MIT, ~11k lines of JS) headlessly in Node. **Verified:** the upstream test-suite passes under Node (770/770 in 18 s), a level steps in 0.4–0.9 ms, and a naive BFS over engine states does 3k–50k expansions/s. No reimplementation (PuzzleJAX, Rust, Python) is needed or wanted: fidelity to the real engine is the whole point.
2. **Harness:** a tiny Node daemon (`load / step / undo / restart / observe / hash`, JSON lines over stdio) driven by a Python orchestrator (`uv`). Observation is an ASCII map plus a legend derived from the game's own `LEGEND`. Actions are `up/down/left/right/action/undo/restart`, several per turn.
3. **Games:** curate 20–30 games into three tiers from community "hardest" lists, then *certify* hardness mechanically: BFS with a 1M-node / 60 s cap per level on the real engine, plus author/community star ratings. Hold out mutated and unpublished levels for contamination control.
4. **Protocol:** ARC-AGI-3-style *discovery mode* by default (no rules given, learn by playing, same short system prompt for every model), with a *rules-given* condition as a second track. Score per level: solved-under-budget, then action efficiency vs. the best known solution, aggregated with later levels weighted more.
5. **Prior result to beat:** PuzzleJAX (2025) got 0% from every model it tried on Atlas Shrank, Zen Puzzle Garden, Notsnake, Blocks and Multi-word Dictionary; unpublished runs in its repo with o1 and Gemini 2.5 Pro are still 0% on Atlas Shrank, Zen Puzzle Garden and Lime Rick. ARC-AGI-3 reports frontier models below 1% at launch (Mar 2026). We expect the Tier C set below to be far from saturated.

Four weeks of work for one person to a first leaderboard; details in §7.

---

## 1. What PuzzleScript is (the 60-second version)

- An open-source HTML5 engine by Stephen "increpare" Lavelle (2013). A game is one text file with sections `OBJECTS` (5×5 pixel sprites), `LEGEND` (glyph → objects), `SOUNDS`, `COLLISIONLAYERS`, `RULES`, `WINCONDITIONS`, `LEVELS` (ASCII maps, plus `message` lines).
- Rules are local pattern-rewrites, e.g. `[ > Player | Crate ] -> [ > Player | > Crate ]`, with modifiers (`late`, `random`, `rigid`, `again`, direction prefixes, `...` wildcards) and a documented but subtle execution order. Everything else (movement resolution, undo, restart, win check, level flow) is the engine.
- Input: four directions, `action` (X), `undo` (Z), `restart` (R). Turn-based and deterministic unless the game uses `random` or `realtime_interval`. Prelude flags that matter to us: `flickscreen`/`zoomscreen` (big maps with a camera), `noundo`, `norestart`, `run_rules_on_level_start`, `realtime_interval`.
- Distribution: games are saved as GitHub gists; `play.html?p=<id>` ⇒ `api.github.com/gists/<id>` ⇒ `script.txt` (**verified**, e.g. Atlas Shrank = gist 6994394; Draknek's site links the gist via the "hack" link). Many also ship as exported standalone HTML on itch.io.
- Scale: official gallery lists 135 games; PuzzleJAX scraped **952** sources; itch.io lists 1000+ "made with PuzzleScript" (158 tagged *difficult*). Forks: PuzzleScript Plus (mouse, tweens, level solver), Dario Zubovic's fork. A few well-known games need a fork; v1 excludes them.

## 2. Why it is a good testbed

- **Human-designed insight puzzles with a new mechanic per game.** The hard levels are hard for search *and* for people; the community explicitly rates "★★★ = consider running away screaming".
- **Text-native.** State is a small grid; rules are a compact program. We can withhold or reveal the rules, which turns one corpus into two benchmarks (discovery vs. program-reading). No vision bottleneck, no perception excuse.
- **Exact, fast, deterministic.** Win check is engine-level; undo/restart are natural actions; thousands of games and ~8k levels exist.
- **Complements existing work.** ARC-AGI-3 is private, rule-less and small-scale; lmgame-Bench/PuzzleJAX Sokoban tracks test one mechanic. PuzzleScript adds breadth of mechanics with a public, growing long tail.

## 3. Prior art (what to reuse, what to avoid)

| Work | What it did | Take-away for us |
|---|---|---|
| **PuzzleJAX** (Earle et al., arXiv 2508.16821, repo `smearle/script-doctor`, MIT) | Reimplemented the engine in JAX; scraped 952 games; validated 414 fully; BFS-solved 2,680 of 7,957 levels; LLM eval on 12 games (ASCII state + rules + action ids, 100 steps, 10 runs, no history). | Reuse the **scraped corpus** and their ASCII/legend formatter idea. Do **not** reuse the JAX engine as ground truth: it diverges on edge cases, skips `rigid` (99 games) and all `random` games. Their `puzzlescript_nodejs/` wrapper is a 2024 engine snapshot; we vendor upstream instead. |
| PuzzleJAX results | o3-mini: Slidings 100%, Sokoban basic 50%, Take Heart Lass 23%; **0% for every model** on Atlas Shrank, Zen Puzzle Garden, Notsnake, Blocks, Multi-word. Repo (Aug 2026) also holds o1 and Gemini 2.5 Pro runs: Atlas Shrank 0/24 and 0/12, Zen 0/10 and 0/10, Lime Rick 1/20 and 0/20, Kettle 1/22 and 5/11. | Small-sample, single-step prompting with no memory. Our harness must add multi-action turns, history/scratchpad, undo, and larger budgets before results are meaningful. |
| **ScriptDoctor** (arXiv 2506.06524) | LLMs *generate* PuzzleScript games; BFS to 1M nodes certifies playability. | Same BFS certificate we propose for difficulty screening. |
| **lmgame-Bench** (2025) | Sokoban with a perception/memory/reasoning harness; most models 0 without it; o3 best. | Harness choices dominate results ⇒ fix one harness, publish it, report no-harness numbers too. |
| **ARC-AGI-3** (ARC Prize, Mar 2026) | Interactive, rule-less environments; RHAE score = per-level (human_actions / agent_actions)² capped at 1.15, levels weighted by index, environment cap by levels completed; public vs. semi-private vs. private sets; official leaderboard uses one fixed system prompt and no tools. Frontier < 1% at launch. | Borrow the scoring shape and the "same prompt, no harness" discipline. Their finding that a hand-built harness flips Opus 4.6 from 0% to 97% on one game and 0% on another is the strongest argument for a fixed protocol. |
| Solvers: PuzzleScript Plus solver, `vexorian/puzzlescript-bfs`, PuzzleJAX BFS/A*/MCTS, `HParker/puzzleengine` (C) | Existing search code. | Our 60-line BFS over `backupLevel()/restoreLevel()` already matches; write A* with win-condition heuristics later if screening needs it. |

## 4. Engine and harness

### 4.1 Options considered

| Option | Verdict |
|---|---|
| **A. Vanilla engine in Node (chosen)** | Authoritative by definition. Upstream now ships `src/tests/run_tests_node.js` with browser shims; loading the 17 engine files with those shims gives `compile()`, `processInput()`, `DoUndo()`, `DoRestart()`, `backupLevel()`, `restoreLevel()`, `convertLevelToString()`. **Verified** on Sokoban, Atlas Shrank, Zen Puzzle Garden, Heroes III, Cratopia. |
| B. PuzzleJAX | Batched GPU speed matters for RL, not for LLM evals where the model call dominates. Known divergences. Skip. |
| C. PuzzleScript Plus | Only needed for mouse/tween games (Jack Lance's *Gating*, *Mechanic Overload*). Defer to v2. |
| D. Rewrite (Rust/Python) | Rule execution order, `rigid`, `again`, `late`, `random` are subtle; a rewrite is a fidelity liability with no benefit. No. |

### 4.2 Architecture

```
puzzlebench/
  engine/            vendored increpare/PuzzleScript (git submodule pinned to a commit) + psd.js
  puzzlebench/       python (uv): corpus, screen, agent loop, scoring, report
  games/             curated sources (or gist ids + sha256) + metadata.yaml per game
  runs/              one JSONL per episode: every prompt, reply, action, state hash
  spikes/            the two verified scripts (keep as regression evidence)
```

`psd.js` (PuzzleScript daemon) — one process per episode, JSON lines on stdin/stdout:

| call | returns |
|---|---|
| `load {source, level}` | `{title, author, width, height, legend, map, n_levels, flags}` (map-level index skips `message` levels) |
| `step {actions:[...]}` | after each action: `{map, changed, won, message}`; `again` chains are resolved inside one action, as in the engine |
| `undo` / `restart` | same shape; both count as actions |
| `hash` | hash of `level.objects` (for loop detection and BFS) |
| `render` (v2) | PNG rasterised from the 5×5 sprites for a vision track |

Fidelity test: replay upstream `tests/resources/testdata.js` (770 recorded sessions) through `psd.js` and diff the final `convertLevelToString()` — free regression test that we are not drifting from the browser.

### 4.3 Observation

- ASCII grid, one glyph per cell, row and column indices printed in the margin. Glyphs come from the game's `LEGEND` when a cell holds exactly that combo; other combos get an auto-assigned glyph. A legend block lists `glyph: object names`. Object *names* stay visible (humans see sprites; names are the textual equivalent). An ablation with neutral names (`obj1..n`) measures how much semantics leaks.
- `flickscreen`/`zoomscreen` games: v1 shows the whole map (more than a human sees; documented deviation). Sizes are fine: Sokoboros is 52×52 (2.7k chars), Skipping Stones 76×70.
- History: last N turns as diffs, plus a model-maintained scratchpad that is echoed back verbatim (PuzzleJAX's "human-like" prompt already does this; we make it the default).

### 4.4 Conditions (tracks)

1. **Discovery (primary).** Title, author, level number, legend, map, action list, one fixed system prompt. No rules, no win condition text. Mirrors ARC-AGI-3.
2. **Rules given.** Adds the `RULES` and `WINCONDITIONS` sections verbatim. Tests reading a small DSL program and planning against it.
3. **Tools allowed (separate leaderboard).** The model may write code against a provided simulator. Expected to saturate on search-solvable levels; kept apart so it does not contaminate 1 and 2.

### 4.5 Budgets and progression

- Per level: **T turns** (model calls, e.g. 40) and **A actions** (e.g. 300, or 4× the reference solution when known); undo/restart cost 1 action; each turn may send up to 20 actions. Token/cost per level is logged and reported, not capped.
- Levels are played **sequentially within a game** (mechanics learned early are needed late), context carried via scratchpad + compressed history; a level that exhausts its budget is skipped with score 0 and the next level starts fresh. Stop a game after three consecutive skips.

### 4.6 Scoring

- **Solve rate** per level (binary). Game score = index-weighted mean over levels (ARC shape); benchmark = mean over games; always reported per tier.
- **Efficiency** = min(1.15, (reference / agent_actions)²) with reference = min(BFS-optimal, best human) where known.
- **pass@k** over k = 3 seeds for Tier B/C; cost per solved level.
- **Baselines:** random agent; BFS at 1M nodes (reported as the *difficulty certificate*, not as a competitor, since it uses the simulator); humans: 3–5 playthroughs per Tier B/C level recorded via the editor's input log (Ctrl+J export), upper-median action count as reference.

## 5. Picking the hardest games

"Hardest" is not well defined, so we operationalise it three ways and require two of three: (a) author/community rating, (b) BFS certificate (≥ 30% of levels unsolved at 1M nodes / 60 s on the real engine, or optimal length ≥ 40), (c) our own playtest.

### 5.1 Sources of "hard" signal (collected today)

- CHz's list with an explicit scale (★★★ = "consider running away screaming"): *Cratopia* ★–★★★, *The Sorcerer's Detritus* ★★–★★★, *Punt mazes* ★★–★★★, *Chiaroscuro* ★★, plus the Thinky Collective collaborations (*Blast One Standing*, *Conveyor Con-fusion*, *Indiana Hat…*, *One Too Many*, *What Gophers Go For*, all ★–★★★).
- Alan Hazelden (Draknek): *Skipping Stones to Lonely Homes* is "the hardest game he's made"; also *Cyber-Lasso*, *Spikes 'n' Stuff*, *Boxes Love Boxing Gloves*, *Mirror Isles*, *You're Pulleying My Leg*.
- Jay Is Games "High" difficulty: *nabokOS.exe*, *Signal*; Medium-High: *Heroes of Sokoban I–III*.
- PuzzleJAX BFS failures: *Zen Puzzle Garden* 0/5 levels, *Notsnake* 0/1, *Lime Rick* 40%, *Blocks* needs 788k nodes, *Take Heart Lass* late levels hit 1M.
- Community classics: *Atlas Shrank*, *Enigmash* (Jack Lance, has a YouTube walkthrough ⇒ contamination risk), *Pushing It*, *Season Finale* (294 rules), *Bubble Butler* (31 levels), *Sokoboros* (one 52×52 level), *Gorgons' Gaze* (John Thyer), *Puzzle Script DROD*, increpare's 2024–25 games (*Dollyban*, *Talo Pipi 2*, *Muraphilic Monophobic Multiban*, *Sokoban[Sokoban[Sokoban]]*), Thinky Jam 2023–2025 entries (59/72/65 games).

### 5.2 Candidate table (parsed from the PuzzleJAX corpus + gists today)

| game | levels | rules | objects | max map | flags | proposed tier |
|---|--:|--:|--:|--:|---|---|
| Slidings, Sokoban basic, Microban 1–10, Kettle 1–4 | – | – | – | – | – | A (calibration) |
| Heroes of Sokoban | 22 | 22 | 18 | 13×13 | | B |
| Heroes of Sokoban II: Monsters | 22 | 51 | 31 | 13×13 | | B |
| Heroes of Sokoban III | 22 | 79 | 31 | 23×13 | rrols | B |
| Take Heart Lass | 12 | 17 | 14 | 18×11 | | B |
| Lime Rick | 11 | 11 | 11 | 19×17 | | B/C |
| Kettle (late) | 11 | 14 | 8 | 15×15 | | B |
| Cratopia | 17 | 50 | 30 | 32×32 | rrols | B/C |
| Atlas Shrank | 12 | 44 | 27 | 54×20 | flickscreen, rrols | C |
| Zen Puzzle Garden | 5 | 3 | 6 | 12×12 | | C |
| Notsnake / Blocks / Multi-word Dictionary | 1 each | ≤4 | ≤7 | ≤13×11 | | C (single-level) |
| Bubble Butler: CMD REORGANIZE | 31 | 75 | 42 | 12×12 | rrols | C |
| Pushing It | 1 | 7 | 15 | 11×10 | rrols | C |
| Season Finale | 12 | 294 | 104 | 10×10 | rrols | C |
| Sokoboros | 1 | 90 | 74 | 52×52 | flickscreen | C (single-level) |
| Snakeoban | 10 | 27 | 18 | 9×11 | | C |
| Weird Bug | 10 | 13 | 13 | 21×11 | | C (rule-editing) |
| Puzzle Script DROD | 11 | 57 | 32 | 14×18 | rrols | C |
| Spider's Hollow | 11 | 30 | 31 | 11×9 | | B/C |
| I Have No Mouth, And I Must Toggle Blocks… | 10 | 23 | 25 | 21×11 | rrols | C |
| Gobble Rush!, Smother, MazezaM, Closure Demake, Dang I'm Huge (`rigid`) | 21/16/30/6/8 | | | | | B pool |
| Skipping Stones to Lonely Homes | 1 map | 227 | | 76×70 | **realtime_interval 0.1**, flickscreen | C, needs realtime handling |
| Tunnel Rat | 2 | 70 | 19 | 25×27 | noundo, **random** | excluded v1 |
| Beam Islands | 8 | 84 | 48 | 18×11 | **realtime_interval** | excluded v1 |
| Enigmash, Gorgons' Gaze, nabokOS.exe, Signal, Sorcerer's Detritus, Punt mazes, Cyber-Lasso, Spikes 'n' Stuff, Mirror Isles, Boxes Love Boxing Gloves, Dollyban, Talo Pipi 2 | not yet fetched | | | | | C candidates, fetch from gist/itch and screen |

(`rrols` = `run_rules_on_level_start`.) **Verified today:** BFS solves Heroes III level 5 in 7k expansions but blows a 200k cap on Atlas Shrank level 6 and Zen Puzzle Garden level 0; Lime Rick level 0 needs 186k expansions for a 19-move solution.

### 5.2b MVP certificates (2026-09-11, `pb screen`, BFS capped at 200k expansions / 60 s per level)

| game | levels | BFS-solved | unsolved at 200k / 60 s | longest solution |
|---|--:|--:|--:|--:|
| atlas_shrank | 12 | 5 | 7 | 40 |
| constellationz | 11 | 8 | 3 | 29 |
| cratopia | 17 | 8 | 9 | 92 |
| heroes_of_sokoban | 22 | 13 | 9 | 41 |
| heroes_of_sokoban_2 | 22 | 10 | 12 | 55 |
| heroes_of_sokoban_3 | 22 | 8 | 14 | 55 |
| kettle | 11 | 11 | 0 | 10 |
| limerick | 10 | 3 | 7 | 42 |
| microban | 10 | 7 | 3 | 97 |
| notsnake | 1 | 0 | 1 | 0 |
| slidings | 11 | 11 | 0 | 17 |
| sokoban_basic | 2 | 2 | 0 | 33 |
| take_heart_lass | 12 | 10 | 2 | 27 |
| zen_puzzle_garden | 5 | 0 | 5 | 0 |

Every BFS-solved level is replayed by the oracle agent through the harness with efficiency 1.0 (`runs/oracle-all`); the unsolved levels are the current hard set.

### 5.2c Hard set v2 (2026-10-12)

After the first eval, seven games were solved on every played level by all three models and were archived to
`games/archive/` (Constellationz, Heroes of Sokoban I, Kettle, Lime Rick, Notsnake, Take Heart Lass, Zen Puzzle Garden;
all data kept). 103 further games were fetched from gists into `games/candidates/` (`scripts/fetch_candidates.py`),
compile-checked and BFS-screened; realtime games were excluded, games using `random` are kept with a fixed engine seed.
24 were promoted by search hardness (`scripts/rank_candidates.py`): Talo Pipi 2, Muraphilic Monophobic Multiban,
PrograMaze, Season Finale, Dollyban, The Saga of the Candy Scroll, Clearing Space, Newton's Crates, I Have No Mouth…,
Indigestion, Stand Off, Hazard Golf, Lightdown, Explod, Crate Assembler, Fall Leaves, Bouncers, Sokoboros,
Sokoban[Sokoban[Sokoban]], Watch Your Step, Mirror Isles (Tier C); MazezaM, Transition, Mini Nomerads (Tier B).
The active set is 31 games; the hard-set eval plays levels 1–12.

### 5.3 Selection rules

1. Compiles on the vendored engine with no errors; no `realtime_interval`; no `random` (v1); no fork-only features.
2. ≥ 5 map levels with rising difficulty, or a single big level flagged as such.
3. Hardness certificate as above; diversity cap (≤ 40% plain Sokoban variants); include at least: snake/body (Lime Rick, Snakeoban), multi-character (Heroes), rule-mutation (Enigmash, Weird Bug), state-machine (Zen), word (Multi-word), gravity/physics (Atlas Shrank, Dang I'm Huge).
4. Permission: gists are public but unlicensed; e-mail authors, ship gist ids + hashes and fetch at run time if anyone declines.

### 5.4 Contamination control

- Sources and walkthroughs of famous games are online and in training data. Mitigations, all cheap: (a) discovery mode never shows rules; (b) *level transforms* validated by the engine (re-letter the legend, rename objects, pad/shift the map; mirror/rotate only when BFS confirms solution length is unchanged, since directional rules break symmetry); (c) a **hidden set**: unpublished levels commissioned from authors or taken from jam entries after model cut-offs; (d) a direct memorisation probe: ask the model for the solution of a famous level *without* playing and compare to BFS.

## 6. Models and run matrix

**Backends (implemented 2026-09-11).** Three ways to drive a model, all through the same harness and prompts:
`claude-code` (Claude Code CLI in print mode, `--tools ""`, one `--session-id`/`--resume` conversation per level),
`codex` (Codex CLI `exec` / `exec resume`, read-only sandbox, command executions counted and reported), and
`claude` (Anthropic SDK). The CLI agents authenticate via standard `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` environment credentials.

- Same system prompt and same harness for every model; highest available reasoning setting; default temperature; no tools in tracks 1–2. Current frontier set: Claude Fable 5.1 / Opus 5 / Sonnet 5, the current OpenAI, Google, xAI flagships, and the strongest open models (DeepSeek, Qwen) for a reference point. Haiku 4.5 as a cheap sanity model.
- Order: 1 model × 5 games (smoke) → all models × Tier A+B → Tier C with k = 3.
- Cost envelope: 25 games × ~12 levels × 3 seeds ≈ 900 episodes per model, ≤ 40 turns each; with early stopping most Tier C episodes end early. Budget on the order of a few thousand dollars per frontier model at high reasoning; report tokens and dollars per solved level.

## 7. Phases

| week | deliverable | done when |
|---|---|---|
| 0 (now) | engine spike | **done**: `spikes/headless_step.js`, `spikes/bfs.js`, measurements in `spikes/README.md` |
| 1 | `psd.js` + Python client; ASCII observation; fidelity test replaying the upstream recorded sessions | **done** (MVP, 2026-09-11): `engine/psd.js`, `puzzlebench/`, all 470 recorded play sessions match through the daemon (`node engine/fidelity_test.js`) |
| 2 | corpus + screen: ingest the 952 PuzzleJAX sources, gallery, Draknek/increpare/Jack Lance gists, itch exports; compile-check; flag features; BFS 1M / 60 s on every level (≤ 8k levels ≈ 130 CPU-h worst case, ~4 h on 32 cores) | `games/*/metadata.yaml` with per-level certificate; tiers chosen; author e-mails sent |
| 3 | agent loop, tracks 1–2, budgets, JSONL logs, random baseline, human baselines for Tier B/C | agent loop, both tracks, budgets, logs, random + oracle baselines **done** in the MVP; Claude smoke run and human baselines pending (needs API key) |
| 4 | full matrix, analysis (solve rate by tier/level, efficiency, failure taxonomy: rule misread, deadlock, undo misuse, loops), report + leaderboard page, release harness + game list + logs | first cross-model report **done**: Claude Opus 5 and Claude Fable 5.1 (Claude Code CLI) and gpt-6-astra (Codex CLI) on levels 1–8 of all 14 games: `docs/reports/cli-eval-2026-09-11/`; generated by `pb report` |

## 8. Risks and open decisions

- **Realtime games** (`realtime_interval`): Skipping Stones uses it only for animation; treating ticks as `tick` actions may work but needs a per-game check. Excluded until verified.
- **Whole-map vs. viewport** for flickscreen games: whole map in v1 (documented).
- **Semantic leakage** through object names: run the neutral-name ablation before publishing.
- **Harness sensitivity**: publish the harness, keep it fixed per version, report a no-history variant to show the gap.
- **Score gaming**: undo/restart are actions; loop detection via state hashes; turn cap.
- **Licensing**: ask; ship ids not sources if needed.
- Decisions for you: (1) discovery-only or both tracks (recommend both, discovery primary); (2) sequential levels with per-level score (recommend yes); (3) vision track in v2 (recommend yes, later).

## References

- PuzzleScript site, docs and source: https://www.puzzlescript.net/ · https://github.com/increpare/PuzzleScript (MIT)
- PuzzleJAX paper and repo: https://arxiv.org/abs/2508.16821 · https://github.com/smearle/script-doctor
- ScriptDoctor: https://arxiv.org/abs/2506.06524
- ARC-AGI-3 launch and technical report: https://arcprize.org/blog/arc-agi-3-launch · https://arcprize.org/media/ARC_AGI_3_Technical_Report.pdf
- lmgame-Bench: https://arxiv.org/abs/2505.15146
- Hard-game lists: https://quiteajolt.com/projects/puzzlescript/ · https://alan.draknek.org/games/puzzlescript/ · https://jayisgames.com/tag/puzzlescript · https://increpare.com/categories/puzzlescript.html · https://jacklance.github.io/games.html · https://sites.math.washington.edu/~ostroff/puzzles.html · https://thinkygames.com/games/ · https://itch.io/games/made-with-puzzlescript/tag-difficult
- Forks and solvers: https://github.com/Auroriax/PuzzleScriptPlus · https://github.com/vexorian/puzzlescript-bfs · https://github.com/HParker/puzzleengine · https://github.com/lee2sman/awesome-puzzlescript
