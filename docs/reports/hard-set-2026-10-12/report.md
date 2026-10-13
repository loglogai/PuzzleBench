# PuzzleBench hard set

_Generated 2026-10-23T00:28+00:00. Runs: eval2-claude-opus-5-max, eval2-codex-gpt-6-astra-max._

Protocol: discovery track (no rules shown), levels 0-11, budget 20 turns / 200 actions per level, up to 20 actions per turn, game stops after 3 consecutive unsolved levels. Effort: max.

## Headline

| run | model | games | clean_games | score_range | score_clean | benchmark_score | levels_solved | levels_played | solve_rate | mean_efficiency | turns | mean_turn_s | output_tokens | input_tokens | tool_calls | est_cost_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eval2-claude-opus-5-max | claude-opus-5 | 31 | 27 | 0.641 | 0.64 | 0.457 | 207 | 270 | 0.767 | 0.58 | 2219 | 348.5 | 36793423 | 221423775 | 0 | 1245.61 |
| eval2-codex-gpt-6-astra-max | gpt-6-astra | 31 | 31 | 0.806 | 0.806 | 0.611 | 244 | 276 | 0.884 | 0.557 | 2305 | 76.9 | 27356658 | 412243618 | 0 | 0.0 |

score_range = mean over games of the index-weighted solve score over the levels in range (later levels weigh more); levels that ended in a harness/CLI error, and levels never reached because of such errors, are excluded from the denominator, so they are neutral rather than counted as failures. score_clean = the same over games with no harness error at all. benchmark_score = the same weighting over every level of each game (a run capped at 8 levels cannot reach 1 on a 22-level game). Efficiency = min(1.15, (BFS-optimal / agent actions)^2) on solved levels with a BFS reference.

## Findings

- **claude-opus-5**: 56 genuine failure(s): 14 ran out of budget (clearing_space L5, crate_assembler L9, crate_assembler L10, hazard_golf L3, heroes_of_sokoban_3 L5, indigestion L8, mazezam L8, mazezam L9, mirror_isles L12, season_finale L3, season_finale L4, season_finale L5, talo_pipi_2 L1, talo_pipi_2 L7), 42 gave up (atlas_shrank L5, atlas_shrank L7, atlas_shrank L8, atlas_shrank L9, crate_assembler L2, crate_assembler L3, crate_assembler L5, crate_assembler L6, crate_assembler L11, crate_assembler L12, cratopia L10, cratopia L11, dollyban L8, dollyban L9, fall_leaves L6, fall_leaves L7, heroes_of_sokoban_2 L11, heroes_of_sokoban_3 L11, indigestion L9, indigestion L10, lightdown L7, mini_nomerads L7, mini_nomerads L8, mini_nomerads L9, muraphilic_multiban L8, newtons_crates L7, newtons_crates L8, newtons_crates L9, newtons_crates L10, newtons_crates L11, newtons_crates L12, programaze L5, slidings L7, sokoboros L1, stand_off L5, stand_off L7, stand_off L8, stand_off L9, talo_pipi_2 L3, talo_pipi_2 L6, talo_pipi_2 L8, watch_your_step L1).
  - False impossibility claims: 3 give-up(s) on levels with a known solution: crate_assembler L3 (40-move solution exists); slidings L7 (15-move solution exists); stand_off L7 (17-move solution exists).
  - Solved 88 level(s) that a 200k-expansion search could not.
  - A solved level took a median of 5 turn(s) and about 89,067 output tokens (thinking included); a turn averaged 348.5 s.
  - 7 level(s) ended in a harness/CLI error and are not counted as model failures: dollyban L10, dollyban L11, lightdown L8, mazezam L6, mazezam L10, mazezam L11, sokoban_cubed L1.
- **gpt-6-astra**: 32 genuine failure(s): 7 ran out of budget (atlas_shrank L5, heroes_of_sokoban_3 L7, season_finale L3, season_finale L4, season_finale L5, stand_off L10, talo_pipi_2 L1), 25 gave up (atlas_shrank L8, atlas_shrank L9, atlas_shrank L10, clearing_space L9, crate_assembler L11, crate_assembler L12, explod L3, heroes_of_sokoban_3 L11, indigestion L11, mini_nomerads L7, mini_nomerads L8, mini_nomerads L9, newtons_crates L8, newtons_crates L11, newtons_crates L12, slidings L7, slidings L8, sokoboros L1, stand_off L5, stand_off L8, stand_off L9, talo_pipi_2 L3, talo_pipi_2 L6, talo_pipi_2 L7, talo_pipi_2 L8).
  - False impossibility claims: 3 give-up(s) on levels with a known solution: explod L3 (17-move solution exists); slidings L7 (15-move solution exists); slidings L8 (14-move solution exists).
  - Solved 116 level(s) that a 200k-expansion search could not.
  - A solved level took a median of 6.0 turn(s) and about 66,024 output tokens (thinking included); a turn averaged 76.9 s.

## By tier

| tier | score | score_full | solved | played | model |
|---|---|---|---|---|---|
| A | 0.965 | 0.965 | 22 | 23 | claude-opus-5 |
| A | 0.924 | 0.924 | 21 | 23 | gpt-6-astra |
| B | 0.736 | 0.289 | 55 | 68 | claude-opus-5 |
| B | 0.873 | 0.338 | 64 | 69 | gpt-6-astra |
| C | 0.567 | 0.455 | 130 | 178 | claude-opus-5 |
| C | 0.771 | 0.642 | 159 | 184 | gpt-6-astra |

## Per game

| game | tier | levels | BFS solved | claude-opus-5 solved/played | claude-opus-5 score | gpt-6-astra solved/played | gpt-6-astra score |
|---|---|---|---|---|---|---|---|
| atlas_shrank | C | 12 | 5 | 5/9 | 0.205 | 6/10 | 0.295 |
| bouncers | C | 5 | 0 | 5/5 | 1.0 | 5/5 | 1.0 |
| candy_scroll | C | 30 | 10 | 12/12 | 1.0 | 12/12 | 1.0 |
| clearing_space | C | 11 | 4 | 10/11 | 0.924 | 10/11 | 0.864 |
| crate_assembler | C | 16 | 7 | 4/12 | 0.256 | 10/12 | 0.705 |
| cratopia | B | 17 | 8 | 10/12 | 0.731 | 12/12 | 1.0 |
| dollyban | C | 15 | 6 | 7/11 | 0.622 | 12/12 | 1.0 |
| explod | C | 10 | 5 | 10/10 | 1.0 | 9/10 | 0.945 |
| fall_leaves | C | 7 | 0 | 5/7 | 0.536 | 7/7 | 1.0 |
| hazard_golf | C | 9 | 6 | 8/9 | 0.933 | 9/9 | 1.0 |
| heroes_of_sokoban_2 | B | 22 | 10 | 11/12 | 0.859 | 12/12 | 1.0 |
| heroes_of_sokoban_3 | B | 22 | 8 | 10/12 | 0.795 | 10/12 | 0.769 |
| i_have_no_mouth | C | 10 | 3 | 10/10 | 1.0 | 10/10 | 1.0 |
| indigestion | C | 16 | 5 | 7/10 | 0.359 | 11/12 | 0.859 |
| lightdown | C | 8 | 3 | 6/8 | 0.75 | 8/8 | 1.0 |
| mazezam | B | 30 | 27 | 6/11 | 0.564 | 12/12 | 1.0 |
| microban | A | 10 | 7 | 10/10 | 1.0 | 10/10 | 1.0 |
| mini_nomerads | B | 9 | 5 | 6/9 | 0.467 | 6/9 | 0.467 |
| mirror_isles | C | 22 | 7 | 11/12 | 0.846 | 12/12 | 1.0 |
| muraphilic_multiban | C | 8 | 2 | 7/8 | 0.778 | 8/8 | 1.0 |
| newtons_crates | C | 17 | 5 | 6/12 | 0.269 | 9/12 | 0.603 |
| programaze | C | 8 | 1 | 7/8 | 0.861 | 8/8 | 1.0 |
| season_finale | C | 12 | 3 | 2/5 | 0.038 | 2/5 | 0.038 |
| slidings | A | 11 | 11 | 10/11 | 0.894 | 9/11 | 0.773 |
| sokoban_basic | A | 2 | 2 | 2/2 | 1.0 | 2/2 | 1.0 |
| sokoban_cubed | C | 1 | 0 | 0/1 |  | 1/1 | 1.0 |
| sokoboros | C | 1 | 0 | 0/1 | 0.0 | 0/1 | 0.0 |
| stand_off | C | 10 | 3 | 5/9 | 0.291 | 6/10 | 0.418 |
| talo_pipi_2 | C | 9 | 3 | 3/8 | 0.244 | 3/8 | 0.244 |
| transition | B | 21 | 14 | 12/12 | 1.0 | 12/12 | 1.0 |
| watch_your_step | C | 1 | 0 | 0/1 | 0.0 | 1/1 | 1.0 |

## Level matrix

Cell: `S` solved, `x` unsolved, `g` gave up, `E` error, `.` not played. BFS row: `S` solved within the certificate budget.

**atlas_shrank** (tier C, 12 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | x | S | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | g | S | g | g | g | . | . | . |
| gpt-6-astra | S | S | S | S | x | S | S | g | g | g | . | . |

**bouncers** (tier C, 5 levels)

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| BFS | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S |
| gpt-6-astra | S | S | S | S | S |

**candy_scroll** (tier C, 30 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | x | S | S | x | x | x | S | S | S | S | S | x | x | x | x | x | x | x | x | x | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |

**clearing_space** (tier C, 11 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | x | S | S | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | x | S | S | S | S | S | S |
| gpt-6-astra | S | S | S | S | S | S | S | S | g | S | S |

**crate_assembler** (tier C, 16 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | x | S | S | x | x | S | S | S | x | x | x | x | x | x | S |
| claude-opus-5 | S | g | g | S | g | g | S | S | x | x | g | g | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | g | g | . | . | . | . |

**cratopia** (tier B, 17 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | S | x | x | x | x | x | x | x | x | S | S | S | S |
| claude-opus-5 | S | S | S | S | S | S | S | S | S | g | g | S | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . | . | . |

**dollyban** (tier C, 15 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | x | S | x | x | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | g | g | E | E | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . |

**explod** (tier C, 10 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | S | x | S | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | S | S |
| gpt-6-astra | S | S | g | S | S | S | S | S | S | S |

**fall_leaves** (tier C, 7 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| BFS | x | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | g | g |
| gpt-6-astra | S | S | S | S | S | S | S |

**hazard_golf** (tier C, 9 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | S | S | S | x | x |
| claude-opus-5 | S | S | x | S | S | S | S | S | S |
| gpt-6-astra | S | S | S | S | S | S | S | S | S |

**heroes_of_sokoban_2** (tier B, 22 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | x | S | S | S | S | x | S | S | x | x | x | x | S | S | S | x | x | S | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | S | S | g | S | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . |

**heroes_of_sokoban_3** (tier B, 22 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | x | S | S | S | S | S | S | x | S | x | x | x | x | x | x | x | x | x | x | x | x | S |
| claude-opus-5 | S | S | S | S | x | S | S | S | S | S | g | S | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | x | S | S | S | g | S | . | . | . | . | . | . | . | . | . | . |

**i_have_no_mouth** (tier C, 10 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | x | x | S | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | S | S |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S |

**indigestion** (tier C, 16 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | x | S | S | x | x | x | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | x | g | g | . | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | g | S | . | . | . | . |

**lightdown** (tier C, 8 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| BFS | S | S | x | x | S | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | g | E |
| gpt-6-astra | S | S | S | S | S | S | S | S |

**mazezam** (tier B, 30 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | S | S | S | S | S | S | S | S | S | S | S | S | x | S | S | S | S | S | S | x | S | x | S | S | S |
| claude-opus-5 | S | S | S | S | S | E | S | x | x | E | E | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |

**microban** (tier A, 10 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | x | x | x | S | S | S |
| claude-opus-5 | S | S | S | S | S | S | S | S | S | S |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S |

**mini_nomerads** (tier B, 9 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | g | g | g |
| gpt-6-astra | S | S | S | S | S | S | g | g | g |

**mirror_isles** (tier C, 22 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | x | S | x | x | x | S | S | x | x | x | x | x | x | S | x | x | S | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | S | S | S | S | x | . | . | . | . | . | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . | . |

**muraphilic_multiban** (tier C, 8 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| BFS | x | S | x | S | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | S | g |
| gpt-6-astra | S | S | S | S | S | S | S | S |

**newtons_crates** (tier C, 17 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | x | x | x | x | x | x | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | S | S | g | g | g | g | g | g | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | g | S | S | g | g | . | . | . | . | . |

**programaze** (tier C, 8 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| BFS | S | x | x | x | x | x | x | x |
| claude-opus-5 | S | S | S | S | g | S | S | S |
| gpt-6-astra | S | S | S | S | S | S | S | S |

**season_finale** (tier C, 12 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | x | x | x | x | x | x | x | x |
| claude-opus-5 | S | S | x | x | x | . | . | . | . | . | . | . |
| gpt-6-astra | S | S | x | x | x | . | . | . | . | . | . | . |

**slidings** (tier A, 11 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | S | S | S | S | S | S | S | S |
| claude-opus-5 | S | S | S | S | S | S | g | S | S | S | S |
| gpt-6-astra | S | S | S | S | S | S | g | g | S | S | S |

**sokoban_basic** (tier A, 2 levels)

| | 1 | 2 |
|---|---|---|
| BFS | S | S |
| claude-opus-5 | S | S |
| gpt-6-astra | S | S |

**sokoban_cubed** (tier C, 1 levels)

| | 1 |
|---|---|
| BFS | x |
| claude-opus-5 | E |
| gpt-6-astra | S |

**sokoboros** (tier C, 1 levels)

| | 1 |
|---|---|
| BFS | x |
| claude-opus-5 | g |
| gpt-6-astra | g |

**stand_off** (tier C, 10 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | x | x | x | x | S | x | x | x |
| claude-opus-5 | S | S | S | S | g | S | g | g | g | . |
| gpt-6-astra | S | S | S | S | g | S | S | g | g | x |

**talo_pipi_2** (tier C, 9 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| BFS | x | S | x | x | S | x | x | x | S |
| claude-opus-5 | x | S | g | S | S | g | x | g | . |
| gpt-6-astra | x | S | g | S | S | g | g | g | . |

**transition** (tier B, 21 levels)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BFS | S | S | S | x | S | S | x | S | x | x | S | S | S | S | S | S | x | x | S | x | S |
| claude-opus-5 | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . |
| gpt-6-astra | S | S | S | S | S | S | S | S | S | S | S | S | . | . | . | . | . | . | . | . | . |

**watch_your_step** (tier C, 1 levels)

| | 1 |
|---|---|
| BFS | x |
| claude-opus-5 | g |
| gpt-6-astra | S |

## Where the models beat search, and where search beats them

- **claude-opus-5** solved 88 level(s) that BFS could not: bouncers L1, bouncers L2, bouncers L3, bouncers L4, bouncers L5, candy_scroll L4, candy_scroll L5, candy_scroll L8, candy_scroll L9, candy_scroll L10, clearing_space L3, clearing_space L6, clearing_space L7, clearing_space L8, clearing_space L9, clearing_space L10, clearing_space L11, cratopia L4, cratopia L6, cratopia L7, cratopia L8, cratopia L9, cratopia L12, dollyban L6, explod L4, explod L6, explod L8, explod L9, explod L10, fall_leaves L1, fall_leaves L2, fall_leaves L3, fall_leaves L4, fall_leaves L5, hazard_golf L4, hazard_golf L8, hazard_golf L9, heroes_of_sokoban_2 L1, heroes_of_sokoban_2 L6, heroes_of_sokoban_2 L9, heroes_of_sokoban_2 L10, heroes_of_sokoban_2 L12, heroes_of_sokoban_3 L1, heroes_of_sokoban_3 L8, heroes_of_sokoban_3 L10, heroes_of_sokoban_3 L12, i_have_no_mouth L3, i_have_no_mouth L4, i_have_no_mouth L6, i_have_no_mouth L7, i_have_no_mouth L8, i_have_no_mouth L9, i_have_no_mouth L10, indigestion L4, indigestion L5, lightdown L3, lightdown L4, lightdown L6, microban L5, microban L6, microban L7, mini_nomerads L6, mirror_isles L3, mirror_isles L5, mirror_isles L6, mirror_isles L7, mirror_isles L10, mirror_isles L11, muraphilic_multiban L1, muraphilic_multiban L3, muraphilic_multiban L5, muraphilic_multiban L6, muraphilic_multiban L7, newtons_crates L6, programaze L2, programaze L3, programaze L4, programaze L6, programaze L7, programaze L8, stand_off L3, stand_off L4, stand_off L6, talo_pipi_2 L4, transition L4, transition L7, transition L9, transition L10. Failed 13 level(s) that BFS solves: clearing_space L5, crate_assembler L3, crate_assembler L9, hazard_golf L3, heroes_of_sokoban_3 L5, mazezam L6, mazezam L8, mazezam L9, mazezam L10, mazezam L11, season_finale L3, slidings L7 ....
- **gpt-6-astra** solved 116 level(s) that BFS could not: atlas_shrank L7, bouncers L1, bouncers L2, bouncers L3, bouncers L4, bouncers L5, candy_scroll L4, candy_scroll L5, candy_scroll L8, candy_scroll L9, candy_scroll L10, clearing_space L3, clearing_space L6, clearing_space L7, clearing_space L8, clearing_space L10, clearing_space L11, crate_assembler L2, crate_assembler L5, crate_assembler L6, crate_assembler L10, cratopia L4, cratopia L6, cratopia L7, cratopia L8, cratopia L9, cratopia L10, cratopia L11, cratopia L12, dollyban L6, dollyban L8, dollyban L9, dollyban L10, dollyban L11, dollyban L12, explod L4, explod L6, explod L8, explod L9, explod L10, fall_leaves L1, fall_leaves L2, fall_leaves L3, fall_leaves L4, fall_leaves L5, fall_leaves L6, fall_leaves L7, hazard_golf L4, hazard_golf L8, hazard_golf L9, heroes_of_sokoban_2 L1, heroes_of_sokoban_2 L6, heroes_of_sokoban_2 L9, heroes_of_sokoban_2 L10, heroes_of_sokoban_2 L11, heroes_of_sokoban_2 L12, heroes_of_sokoban_3 L1, heroes_of_sokoban_3 L8, heroes_of_sokoban_3 L10, heroes_of_sokoban_3 L12, i_have_no_mouth L3, i_have_no_mouth L4, i_have_no_mouth L6, i_have_no_mouth L7, i_have_no_mouth L8, i_have_no_mouth L9, i_have_no_mouth L10, indigestion L4, indigestion L5, indigestion L8, indigestion L9, indigestion L10, indigestion L12, lightdown L3, lightdown L4, lightdown L6, lightdown L7, lightdown L8, microban L5, microban L6, microban L7, mini_nomerads L6, mirror_isles L3, mirror_isles L5, mirror_isles L6, mirror_isles L7, mirror_isles L10, mirror_isles L11, mirror_isles L12, muraphilic_multiban L1, muraphilic_multiban L3, muraphilic_multiban L5, muraphilic_multiban L6, muraphilic_multiban L7, muraphilic_multiban L8, newtons_crates L6, newtons_crates L7, newtons_crates L9, newtons_crates L10, programaze L2, programaze L3, programaze L4, programaze L5, programaze L6, programaze L7, programaze L8, sokoban_cubed L1, stand_off L3, stand_off L4, stand_off L6, talo_pipi_2 L4, transition L4, transition L7, transition L9, transition L10, watch_your_step L1. Failed 5 level(s) that BFS solves: explod L3, heroes_of_sokoban_3 L7, season_finale L3, slidings L7, slidings L8.

## Failure examples (last reply on an unsolved level)

**claude-opus-5 on atlas_shrank level 5** (19 turns, 135 actions, gave up):

> pped.
> • Switches are pressed by a crate OR by the player standing on them; a door opens only when ALL its switches are pressed, and re-closes instantly. You MAY stand (and hold a crate) inside a door as it closes, and can mantle out sideways afterwards — this is how you smuggle a crate past a door (stand in the doorway, `action` the switch crate, then mantle out).
> • Planning heuristics: never drop a crate onto a wall-top that is a step in your own climbing chain (it blocks that mantle forever); never push a crate to a wall/edge where you cannot reach its far side; to pass a crate in a tight corridor, lift it and step — it lands where you stood, putting you on its other side.
> 
> ACTIONS: giveup

**claude-opus-5 on atlas_shrank level 7** (19 turns, 138 actions, gave up):

> be pushed and, if the diagonal-up cell is free (and you're empty-handed), you step up one cell. Crates and the player press switches identically. Doors here needed ALL three switches; openings dump everything standing over a door cell, so switches above doors can only be held by a crate propped on a stack filling the shaft beneath. Safe tiles during an opening = cells above WALLS only. Rule of thumb next time: before spending crates, count the crate budget against (prop stack + one presser per extra switch + one carried platform crate + one presser consumed per opening) — if the map's crates can't cover it, the gated door is a dead end and the intended route lies elsewhere.
> 
> ACTIONS: giveup

**claude-opus-5 on atlas_shrank level 8** (18 turns, 173 actions, gave up):

> h step; if its destination is blocked but your move is legal, you DROP it (it falls). (7) Switches are weight plates: a crate OR the player standing on it opens ALL doors; they shut the instant weight leaves, so permanent passage costs one crate parked on the plate. Open doors are empty space for player and falling crates. STRATEGY LESSON (why I lost L8): COUNT THE CRATE BUDGET BEFORE SPENDING ANY. A 4-level climb costs 1+2+3=6 crates (steps in consecutive columns, wall as 4th step); a climb over a plate-crate costs 6 more. Tally every requirement (ascent + switch tower + destination) against total available crates FIRST, and remember sealed/decoy crates may be unobtainable.
> 
> ACTIONS: giveup

**gpt-6-astra on atlas_shrank level 5** (20 turns, 174 actions):

> I was facing away from the crate when I tried to lift it. I’ll correct that and build the steps on the right.
> ACTIONS: right action right right right action right action left left left left action left right action right right right right

**gpt-6-astra on atlas_shrank level 8** (18 turns, 192 actions, gave up):

> I spent too many actions testing failed routes. Eight actions aren’t enough to finish this attempt.
> NOTES: Free crates activate switches; held crates do not. Up/down do nothing. Build access steps before stacking a crate on an elevated switch.
> ACTIONS: giveup

**gpt-6-astra on atlas_shrank level 9** (19 turns, 198 actions, gave up):

> The doors remain closed, and two actions cannot reach the remaining switch or exit.
> NOTES: Blocked crates become steps, but climbing requires headroom. Entering a low tunnel drops your held crate behind you. Solve elevated switches before dismantling access steps.
> ACTIONS: giveup
