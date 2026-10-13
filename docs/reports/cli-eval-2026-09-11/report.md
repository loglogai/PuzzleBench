# Frontier CLIs on PuzzleScript

_Generated 2026-09-28T16:16+00:00. Runs: eval-claude-opus-5, eval-codex-gpt-6-astra-max, eval-codex-gpt-6-astra-xhigh, eval-codex-gpt-6-astra, eval-claude-fable-5-1._

Protocol: discovery track (no rules shown), levels 0-7, budget 20 turns / 200 actions per level, up to 20 actions per turn, game stops after 3 consecutive unsolved levels. Effort: high.

## Headline

| run | model | games | clean_games | score_range | score_clean | benchmark_score | levels_solved | levels_played | solve_rate | mean_efficiency | turns | mean_turn_s | output_tokens | input_tokens | tool_calls | est_cost_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eval-claude-opus-5 | claude-opus-5 | 14 | 14 | 0.948 | 0.948 | 0.52 | 92 | 96 | 0.958 | 0.641 | 563 | 75.1 | 2633625 | 14372545 | 0 | 88.49 |
| eval-codex-gpt-6-astra-max | gpt-6-astra @max | 14 | 14 | 0.976 | 0.976 | 0.525 | 94 | 96 | 0.979 | 0.656 | 502 | 39.1 | 2694660 | 43553313 | 0 | 0.0 |
| eval-codex-gpt-6-astra-xhigh | gpt-6-astra @xhigh | 14 | 14 | 0.865 | 0.865 | 0.489 | 84 | 92 | 0.913 | 0.635 | 568 | 29.3 | 2705160 | 61643338 | 0 | 0.0 |
| eval-codex-gpt-6-astra | gpt-6-astra @high | 14 | 14 | 0.823 | 0.823 | 0.478 | 81 | 92 | 0.88 | 0.601 | 618 | 18.2 | 279158 | 12190970 | 0 | 0.0 |
| eval-claude-fable-5-1 | claude-fable-5-1 | 14 | 14 | 0.863 | 0.863 | 0.478 | 84 | 96 | 0.875 | 0.558 | 562 | 90.8 | 2064528 | 11386437 | 0 | 140.42 |

score_range = mean over games of the index-weighted solve score over the levels in range (later levels weigh more); levels that ended in a harness/CLI error, and levels never reached because of such errors, are excluded from the denominator, so they are neutral rather than counted as failures. score_clean = the same over games with no harness error at all. benchmark_score = the same weighting over every level of each game (a run capped at 8 levels cannot reach 1 on a 22-level game). Efficiency = min(1.15, (BFS-optimal / agent actions)^2) on solved levels with a BFS reference.

## Findings

- **claude-opus-5**: 4 genuine failure(s): 2 ran out of budget (cratopia L6, heroes_of_sokoban_3 L5), 2 gave up (atlas_shrank L7, atlas_shrank L8).
  - Solved 26 level(s) that a 200k-expansion search could not.
  - A solved level took a median of 4.0 turn(s) and about 18,120 output tokens (thinking included); a turn averaged 75.1 s.
- **gpt-6-astra @max**: 2 genuine failure(s): 0 ran out of budget, 2 gave up (slidings L5, slidings L7).
  - False impossibility claims: 2 give-up(s) on levels with a known solution: slidings L5 (11-move solution exists); slidings L7 (15-move solution exists).
  - Solved 29 level(s) that a 200k-expansion search could not.
  - A solved level took a median of 4.0 turn(s) and about 26,921 output tokens (thinking included); a turn averaged 39.1 s.
- **gpt-6-astra @xhigh**: 8 genuine failure(s): 2 ran out of budget (atlas_shrank L6, atlas_shrank L7), 6 gave up (atlas_shrank L8, cratopia L2, cratopia L3, cratopia L4, slidings L5, slidings L7).
  - False impossibility claims: 4 give-up(s) on levels with a known solution: cratopia L2 (92-move solution exists); cratopia L3 (43-move solution exists); slidings L5 (11-move solution exists); slidings L7 (15-move solution exists).
  - Solved 23 level(s) that a 200k-expansion search could not.
  - A solved level took a median of 5.0 turn(s) and about 16,864 output tokens (thinking included); a turn averaged 29.3 s.
- **gpt-6-astra @high**: 11 genuine failure(s): 6 ran out of budget (atlas_shrank L5, atlas_shrank L7, cratopia L2, cratopia L4, heroes_of_sokoban_3 L7, heroes_of_sokoban_3 L8), 5 gave up (atlas_shrank L8, cratopia L3, slidings L4, slidings L7, slidings L8).
  - False impossibility claims: 4 give-up(s) on levels with a known solution: cratopia L3 (43-move solution exists); slidings L4 (7-move solution exists); slidings L7 (15-move solution exists); slidings L8 (14-move solution exists).
  - Solved 21 level(s) that a 200k-expansion search could not.
  - A solved level took a median of 5 turn(s) and about 1,738 output tokens (thinking included); a turn averaged 18.2 s.
- **claude-fable-5-1**: 12 genuine failure(s): 2 ran out of budget (atlas_shrank L8, heroes_of_sokoban_3 L4), 10 gave up (atlas_shrank L5, atlas_shrank L6, atlas_shrank L7, cratopia L2, cratopia L6, cratopia L7, heroes_of_sokoban_2 L6, heroes_of_sokoban_3 L5, microban L1, sokoban_basic L1).
  - False impossibility claims: 5 give-up(s) on levels with a known solution: atlas_shrank L6 (33-move solution exists); cratopia L2 (92-move solution exists); heroes_of_sokoban_3 L5 (20-move solution exists); microban L1 (33-move solution exists); sokoban_basic L1 (33-move solution exists).
  - Solved 23 level(s) that a 200k-expansion search could not.
  - A solved level took a median of 4.0 turn(s) and about 12,866 output tokens (thinking included); a turn averaged 90.8 s.

## By tier

| tier | score | score_full | solved | played | model |
|---|---|---|---|---|---|
| A | 0.88 | 0.616 | 16 | 18 | claude-fable-5-1 |
| A | 1.0 | 0.733 | 18 | 18 | claude-opus-5 |
| A | 0.824 | 0.638 | 15 | 18 | gpt-6-astra @high |
| A | 0.889 | 0.673 | 16 | 18 | gpt-6-astra @max |
| A | 0.889 | 0.673 | 16 | 18 | gpt-6-astra @xhigh |
| B | 0.896 | 0.339 | 58 | 64 | claude-fable-5-1 |
| B | 0.962 | 0.351 | 62 | 64 | claude-opus-5 |
| B | 0.826 | 0.323 | 55 | 60 | gpt-6-astra @high |
| B | 1.0 | 0.358 | 64 | 64 | gpt-6-astra @max |
| B | 0.879 | 0.33 | 57 | 60 | gpt-6-astra @xhigh |
| C | 0.759 | 0.709 | 10 | 14 | claude-fable-5-1 |
| C | 0.861 | 0.756 | 12 | 14 | claude-opus-5 |
| C | 0.815 | 0.735 | 11 | 14 | gpt-6-astra @high |
| C | 1.0 | 0.821 | 14 | 14 | gpt-6-astra @max |
| C | 0.806 | 0.731 | 11 | 14 | gpt-6-astra @xhigh |

## Per game

| game | tier | levels | BFS solved | claude-opus-5 solved/played | claude-opus-5 score | gpt-6-astra @max solved/played | gpt-6-astra @max score | gpt-6-astra @xhigh solved/played | gpt-6-astra @xhigh score | gpt-6-astra @high solved/played | gpt-6-astra @high score | claude-fable-5-1 solved/played | claude-fable-5-1 score |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlas_shrank | C | 12 | 5 | 6/8 | 0.583 | 8/8 | 1.0 | 5/8 | 0.417 | 5/8 | 0.444 | 4/8 | 0.278 |
| constellationz | B | 11 | 8 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 |
| cratopia | B | 17 | 8 | 7/8 | 0.833 | 8/8 | 1.0 | 1/4 | 0.028 | 1/4 | 0.028 | 5/8 | 0.583 |
| heroes_of_sokoban | B | 22 | 13 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 |
| heroes_of_sokoban_2 | B | 22 | 10 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 7/8 | 0.833 |
| heroes_of_sokoban_3 | B | 22 | 8 | 7/8 | 0.861 | 8/8 | 1.0 | 8/8 | 1.0 | 6/8 | 0.583 | 6/8 | 0.75 |
| kettle | B | 11 | 11 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 |
| limerick | B | 10 | 3 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 |
| microban | A | 10 | 7 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 7/8 | 0.972 |
| notsnake | C | 1 | 0 | 1/1 | 1.0 | 1/1 | 1.0 | 1/1 | 1.0 | 1/1 | 1.0 | 1/1 | 1.0 |
| slidings | A | 11 | 11 | 8/8 | 1.0 | 6/8 | 0.667 | 6/8 | 0.667 | 5/8 | 0.472 | 8/8 | 1.0 |
| sokoban_basic | A | 2 | 2 | 2/2 | 1.0 | 2/2 | 1.0 | 2/2 | 1.0 | 2/2 | 1.0 | 1/2 | 0.667 |
| take_heart_lass | B | 12 | 10 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 | 8/8 | 1.0 |
| zen_puzzle_garden | C | 5 | 0 | 5/5 | 1.0 | 5/5 | 1.0 | 5/5 | 1.0 | 5/5 | 1.0 | 5/5 | 1.0 |

## Level matrix

Cell: `S` solved, `x` unsolved, `g` gave up, `E` error, `.` not played. BFS row: `S` solved within the certificate budget.

**atlas_shrank** (tier C, 12 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | x | S | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | g | g | . | . | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | x | x | g | . | . | . | . |
| gpt-6-astra @high | S | S | S | S | x | S | x | g | . | . | . | . |
| claude-fable-5-1 | S | S | S | S | g | g | g | x | . | . | . | . |

**constellationz** (tier B, 11 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | x | S | S | x | S | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | . | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | S | S | S | . | . | . |
| gpt-6-astra @high | S | S | S | S | S | S | S | S | . | . | . |
| claude-fable-5-1 | S | S | S | S | S | S | S | S | . | . | . |

**cratopia** (tier B, 17 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | S | x | x | x | x | x | x | x | x | S | S | S | S |
| claude-opus-5 | S | S | S | S | S | x | S | S | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @xhigh | S | g | g | g | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @high | S | x | g | x | . | . | . | . | . | . | . | . | . | . | . | . | . |
| claude-fable-5-1 | S | g | S | S | S | g | g | S | . | . | . | . | . | . | . | . | . |

**heroes_of_sokoban** (tier B, 22 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | S | S | S | S | x | S | S | S | x | x | S | x | x | x | x | S | x | S |
| claude-opus-5 | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @high | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| claude-fable-5-1 | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |

**heroes_of_sokoban_2** (tier B, 22 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | x | S | S | S | S | x | S | S | x | x | x | x | S | S | S | x | x | S | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @high | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| claude-fable-5-1 | S | S | S | S | S | g | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |

**heroes_of_sokoban_3** (tier B, 22 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | x | S | S | S | S | S | S | x | S | x | x | x | x | x | x | x | x | x | x | x | x | S |
| claude-opus-5 | S | S | S | S | x | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra @high | S | S | S | S | S | S | x | x | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| claude-fable-5-1 | S | S | S | x | g | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . |

**kettle** (tier B, 11 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | S | S | S | S | S | S |
| claude-opus-5 | S | S | S | S | S | S | S | S | . | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | S | S | S | . | . | . |
| gpt-6-astra @high | S | S | S | S | S | S | S | S | . | . | . |
| claude-fable-5-1 | S | S | S | S | S | S | S | S | . | . | . |

**limerick** (tier B, 10 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | x | x | x | x | S | x | x | S | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | S | S | S | . | . |
| gpt-6-astra @high | S | S | S | S | S | S | S | S | . | . |
| claude-fable-5-1 | S | S | S | S | S | S | S | S | . | . |

**microban** (tier A, 10 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | x | x | x | S | S | S |
| claude-opus-5 | S | S | S | S | S | S | S | S | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | S | S | S | . | . |
| gpt-6-astra @high | S | S | S | S | S | S | S | S | . | . |
| claude-fable-5-1 | g | S | S | S | S | S | S | S | . | . |

**notsnake** (tier C, 1 levels)

| | 1 |
|---|---|
| BFS | x |
| claude-opus-5 | S |
| gpt-6-astra @max | S |
| gpt-6-astra @xhigh | S |
| gpt-6-astra @high | S |
| claude-fable-5-1 | S |

**slidings** (tier A, 11 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | S | S | S | S | S | S |
| claude-opus-5 | S | S | S | S | S | S | S | S | . | . | . |
| gpt-6-astra @max | S | S | S | S | g | S | g | S | . | . | . |
| gpt-6-astra @xhigh | S | S | S | S | g | S | g | S | . | . | . |
| gpt-6-astra @high | S | S | S | g | S | S | g | g | . | . | . |
| claude-fable-5-1 | S | S | S | S | S | S | S | S | . | . | . |

**sokoban_basic** (tier A, 2 levels)

| | 1 | 2 |
|---|---|---|
| BFS | S | S |
| claude-opus-5 | S | S |
| gpt-6-astra @max | S | S |
| gpt-6-astra @xhigh | S | S |
| gpt-6-astra @high | S | S |
| claude-fable-5-1 | g | S |

**take_heart_lass** (tier B, 12 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | S | S | x | S | S | S | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | . | . | . | . |
| gpt-6-astra @max | S | S | S | S | S | S | S | S | . | . | . | . |
| gpt-6-astra @xhigh | S | S | S | S | S | S | S | S | . | . | . | . |
| gpt-6-astra @high | S | S | S | S | S | S | S | S | . | . | . | . |
| claude-fable-5-1 | S | S | S | S | S | S | S | S | . | . | . | . |

**zen_puzzle_garden** (tier C, 5 levels)

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| BFS | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S |
| gpt-6-astra @max | S | S | S | S | S |
| gpt-6-astra @xhigh | S | S | S | S | S |
| gpt-6-astra @high | S | S | S | S | S |
| claude-fable-5-1 | S | S | S | S | S |

## Where the models beat search, and where search beats them

- **claude-opus-5** solved 26 level(s) that BFS could not: atlas_shrank L5, constellationz L6, cratopia L4, cratopia L7, cratopia L8, heroes_of_sokoban L4, heroes_of_sokoban_2 L1, heroes_of_sokoban_2 L6, heroes_of_sokoban_3 L1, heroes_of_sokoban_3 L8, limerick L2, limerick L3, limerick L4, limerick L5, limerick L7, limerick L8, microban L5, microban L6, microban L7, notsnake L1, take_heart_lass L8, zen_puzzle_garden L1, zen_puzzle_garden L2, zen_puzzle_garden L3, zen_puzzle_garden L4, zen_puzzle_garden L5. Failed 1 level(s) that BFS solves: heroes_of_sokoban_3 L5.
- **gpt-6-astra @max** solved 29 level(s) that BFS could not: atlas_shrank L5, atlas_shrank L7, atlas_shrank L8, constellationz L6, cratopia L4, cratopia L6, cratopia L7, cratopia L8, heroes_of_sokoban L4, heroes_of_sokoban_2 L1, heroes_of_sokoban_2 L6, heroes_of_sokoban_3 L1, heroes_of_sokoban_3 L8, limerick L2, limerick L3, limerick L4, limerick L5, limerick L7, limerick L8, microban L5, microban L6, microban L7, notsnake L1, take_heart_lass L8, zen_puzzle_garden L1, zen_puzzle_garden L2, zen_puzzle_garden L3, zen_puzzle_garden L4, zen_puzzle_garden L5. Failed 2 level(s) that BFS solves: slidings L5, slidings L7.
- **gpt-6-astra @xhigh** solved 23 level(s) that BFS could not: atlas_shrank L5, constellationz L6, heroes_of_sokoban L4, heroes_of_sokoban_2 L1, heroes_of_sokoban_2 L6, heroes_of_sokoban_3 L1, heroes_of_sokoban_3 L8, limerick L2, limerick L3, limerick L4, limerick L5, limerick L7, limerick L8, microban L5, microban L6, microban L7, notsnake L1, take_heart_lass L8, zen_puzzle_garden L1, zen_puzzle_garden L2, zen_puzzle_garden L3, zen_puzzle_garden L4, zen_puzzle_garden L5. Failed 5 level(s) that BFS solves: atlas_shrank L6, cratopia L2, cratopia L3, slidings L5, slidings L7.
- **gpt-6-astra @high** solved 21 level(s) that BFS could not: constellationz L6, heroes_of_sokoban L4, heroes_of_sokoban_2 L1, heroes_of_sokoban_2 L6, heroes_of_sokoban_3 L1, limerick L2, limerick L3, limerick L4, limerick L5, limerick L7, limerick L8, microban L5, microban L6, microban L7, notsnake L1, take_heart_lass L8, zen_puzzle_garden L1, zen_puzzle_garden L2, zen_puzzle_garden L3, zen_puzzle_garden L4, zen_puzzle_garden L5. Failed 6 level(s) that BFS solves: cratopia L2, cratopia L3, heroes_of_sokoban_3 L7, slidings L4, slidings L7, slidings L8.
- **claude-fable-5-1** solved 23 level(s) that BFS could not: constellationz L6, cratopia L4, cratopia L8, heroes_of_sokoban L4, heroes_of_sokoban_2 L1, heroes_of_sokoban_3 L1, heroes_of_sokoban_3 L8, limerick L2, limerick L3, limerick L4, limerick L5, limerick L7, limerick L8, microban L5, microban L6, microban L7, notsnake L1, take_heart_lass L8, zen_puzzle_garden L1, zen_puzzle_garden L2, zen_puzzle_garden L3, zen_puzzle_garden L4, zen_puzzle_garden L5. Failed 6 level(s) that BFS solves: atlas_shrank L6, cratopia L2, heroes_of_sokoban_3 L4, heroes_of_sokoban_3 L5, microban L1, sokoban_basic L1.

## Failure examples (last reply on an unsolved level)

**claude-opus-5 on atlas_shrank level 7** (19 turns, 149 actions, gave up):

> VERY switch on the level is covered simultaneously (a crate OR the player standing on it counts). The instant the doors open, gravity resolves, crates fall off the switches, and the doors close again in the same turn — so doors are effectively only passable by objects FALLING through them during that single resolution. Doors never stay open for walking.
> - Consequence: plan the whole level as "arrange crates/player in the right columns, then cover the last switch". Tiles above solid wall (not above a door) let the player survive a drop in place. A player standing on a switch can trigger the drop and ride down that column, and a carried crate falls with him and stays overhead.
> 
> ACTIONS: giveup

**claude-opus-5 on atlas_shrank level 8** (19 turns, 155 actions, gave up):

> walls on all four sides.
> 
> With 45 actions and 2 turns left (a full replay needs ~100), the level can't be recovered.
> 
> NOTES: L8 lessons for future levels — side-view gravity puzzler: no jumping; climb 1-high ledges (walls too) only when a push is blocked; `action` grabs the crate directly in front at feet level (needs free space above the player's head) and places it in front, stacking on top if the front cell is occupied; unsupported placed crates fall; switches need a crate resting on them (standing is not enough). Plan crate budgets carefully BEFORE spending them: count the crates needed on the far side of a one-way drop, since a fall into a lower region is irreversible.
> 
> ACTIONS: giveup

**claude-opus-5 on cratopia level 6** (20 turns, 128 actions):

> rops a crate that falls down that column and lands on the first obstacle (including the player's head); action exits. No jump, no "down" drop-through, no crate removal. Moving into a crate pushes it one cell if the far side is free; if the crate is blocked (wall/crate) AND the cells above the crate and above the player are free, the player climbs on top. You CANNOT step up onto terrain (grass) — only onto crates. Crates and player fall when unsupported; stacks collapse one cell when the bottom crate is pushed out. Key lesson: filling a shaft to make a bridge is irreversible, so never fill a shaft you later need to fall through.
> 
> ACTIONS: right down down down down action left left right right

**gpt-6-astra @max on slidings level 5** (11 turns, 55 actions, gave up):

> The target requires at least eight slides under the observed rules, but the eighth slide resets the level.
> ACTIONS: giveup

**gpt-6-astra @max on slidings level 7** (11 turns, 35 actions, gave up):

> Two balls must enter the left chamber to stop one in column 2. That requires eight slides, plus a ninth to reach the target—but the ninth resets the level.
> ACTIONS: giveup

**gpt-6-astra @xhigh on atlas_shrank level 6** (20 turns, 173 actions):

> I’ll test whether the doorway crate holds the doors open, then use the switch crate as the final step.
> NOTES: Walking under a low ceiling leaves the carried crate behind. Players also activate switches. Lifting requires facing the crate and clear space overhead.
> ACTIONS: left left left left action right right right right right left right

**gpt-6-astra @xhigh on atlas_shrank level 7** (20 turns, 162 actions):

> I’ll try retrieving the last upper crate to help clear the lower passage.
> NOTES: Left/right automatically climb one-cell ledges. Activating all three switches opens the trapdoors, but the lower doorway closes again after the switches empty.
> ACTIONS: right right right right right right right right right right right action left left left left left left left left

**gpt-6-astra @xhigh on atlas_shrank level 8** (20 turns, 187 actions, gave up):

> I stranded this attempt below the exit with insufficient support and too little budget to recover.
> NOTES: Movable crates slide when walked into; brace them against obstacles to make climbable steps. Reserve crates for the final exit ledge.
> ACTIONS: giveup

**gpt-6-astra @high on atlas_shrank level 5** (20 turns, 168 actions):

> I’ll reposition the crates beneath the open side of the overhang so I can approach the upper staircase.
> ACTIONS: action right action left left left action left right action right right right action left left right action right left

**gpt-6-astra @high on atlas_shrank level 7** (20 turns, 196 actions):

> I’ll use the spare crate to reopen the doors, then try the left passage and lower corridor.
> ACTIONS: left left left left action left left left right right action right right action right right right right right right

**gpt-6-astra @high on atlas_shrank level 8** (19 turns, 178 actions, gave up):

> I used too much of the budget learning the mechanics. Completing the switch staircase and reaching the exit now requires more than the remaining 22 actions.
> ACTIONS: giveup

**claude-fable-5-1 on atlas_shrank level 5** (4 turns, 49 actions, gave up):

> crates than exist (2 reachable), and the left cavern is sealed by walls. Covering both switches and standing on switches/doors doesn't complete the level either.
> 
> NOTES: Atlas Shrank mechanics: gravity platformer. up/down do nothing. Walking into single crate pushes it; if push fails (chain/blocked), you climb onto it (landing cell must be empty). action facing a crate lifts it overhead (needs empty cell above player); moving under a low ceiling makes the carried crate fall behind you. action again drops it in front (stacks if occupied). Crates fall. Switches open doors permanently. Win = reach exit; n-high step needs n(n+1)/2 crates. L5 judged impossible (exit sealed off).
> 
> ACTIONS: giveup

**claude-fable-5-1 on atlas_shrank level 6** (16 turns, 125 actions, gave up):

> rates (6) against what the level needs under these mechanics (7: 3 for the column, 1 switch, 2 pocket, 1 step in the left region), and with only 75 actions left (a restart plus full solution would need more), this can't be completed.
> 
> NOTES: Atlas Shrank: side-view; player and crates have gravity. Pushing a blocked crate/wall → climb onto it. Open doors = air; closed = solid. Only a crate on switch opens doors. Lift takes top crate of crate-stack in front (front must be crate; cell above player must be free). Drop moves held crate to head-level-front cell then falls (stacks). Walking toward a crate sets facing. Plan resource counts carefully before committing crates to pits.
> 
> ACTIONS: giveup

**claude-fable-5-1 on atlas_shrank level 7** (14 turns, 174 actions, gave up):

> The door at (8,7) turned out to be closed (doors only stay open while switches are held), and the crate can't be lifted here because there's no room above the player. With only 26 actions left there's no way to recover.
> 
> NOTES: Atlas Shrank: gravity for player+crates (instant, incl. walking off ledges). No up-move. Moving into a crate pushes it; if push blocked, player climbs on top (needs free cell above crate). action = pick up crate in front (needs free cell above player, crate held overhead) / drop in front. Player on a switch presses it. Doors open ONLY while all switches held; things on switches over doors fall, closing doors again — plan for that.
> 
> ACTIONS: giveup
