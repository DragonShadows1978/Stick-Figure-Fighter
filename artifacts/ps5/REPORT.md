# PS5_PT BLOCKED: T3 requires fewer than zero walk-offs on the fixed game.

**[Plan lines 50–51](../../docs/PLAN_PS5_WALK.md#L50) cannot be met.** The shipped RUSH and ZONE policies lost zero stocks on the fixed game. Every retrained policy must have a nonnegative walk-off count. Even a perfect zero would only tie. The 70 walk-offs on the original game are a diagnosis. The comparison bar is the fixed game's zero.

**[Order lines 8 and 94](../../orders/PS5_PT_NO_GLIDE_RETRAIN.md#L94) require a stop.** I stopped before training. I did not change the comparison, increase the number of games or modify the policies. The fixed game and tests are in the worktree for lead review. The lead owns the merge.

2026-12-14 UTC · [Registration](REGISTRATION.md) · [Ledger](ITERATIONS.md) · [Delivery index](final/INDEX.md) · [Final diff](final/accepted/gameplay.diff) · [Stock verification](final/stock_audit.json)

## Gate lines

```text
P1 PASS | 24/104 -> 104/104 cases. Friction 0/80 -> 80/80. All 856 roll and side-special rows identical.
P2 PASS | 21/21 pinned traces reproduced -> 21/21 prefixes passed. All 156 required rows identical.
GLIDE PASS | Shipped attack travel 92.582218% -> 85.774525% of grounded distance, 293,703.24 -> 61,104.50 px.
T1 NOT RUN | 0/4 policies, 0/1,600 games. Training wall time 0 s. No new policy SHA-256s.
T2 NOT RUN ON FIXED GAME | Untouched wins per 100 games FLEX 81, RUSH 76, ZONE 89. GRAB has no bar.
T3 BLOCKED | Shipped walk-offs 70 -> 0. Stock losses 106 -> 0. Retrained would need fewer than 0.
T4 PARTIAL | Shipped walk/run share 2.303148% -> 13.855010%. Retrained share, head-to-head wins and stocks unmeasured.
DEFAULT PARTIAL | --shipped loaded 2/2 match policies. Default checkpoints/char_variety_ps5/ has 0/4 policies.
TESTS PASS | Lead 126 passed, 11 failed -> local 128 passed, 9 failed -> final 204 passed, 9 failed. All 76 new tests passed.
PLAN PASS | SHA-256 unchanged at 8b0f1bcbb450471668c405064dcf93b1f544ed322657773879d9187e9aebace9.
```

## T3 · Stock-loss counts

| Fighter | Untouched walk-offs | Untouched losses | Fixed walk-offs | Fixed losses | Retrained |
|---|---:|---:|---:|---:|---|
| RUSH | 42 | 61 | 0 | 0 | Not run |
| ZONE | 28 | 45 | 0 | 0 | Not run |
| Total | 70 | 106 | 0 | 0 | Not run |

**End-to-end evidence.** [T3 records](t3_walkoffs.json), [untouched events](baseline/walkoffs.json), [fixed events](final/walkoffs.json) and [independent recount](final/stock_audit.log). PS4 F5 counts one event per stock decrement with no increase in that player's damage percentage in the 180 preceding ticks. The window excludes the loss tick and starts no earlier than the current bout. A rematch resets the window. The table contains counts. No loss fraction is defined when zero stocks are lost.

The original 21 windows included 19 completed games and 19 rematches. All 21 fixed windows ended with play still in progress, three stocks apiece, no reset. The raw stock histogram is 151,200 observations at exactly three. Damage still increased 31 times for RUSH and 14 for ZONE. Those are percentage transitions, not a count of discrete moves. The [second replay](tools/verify_stop.py) uses PS4's original archive reader and the [second iteration](iteration2/game_engine.py) with PS4's original collision code. It reproduced every action digest and all 75,600 fixed rows byte for byte. [Fixed scores](final/scores.json) and [untouched scores](baseline/scores.json) retain unfinished bouts.

**Reasoning.** An F5 count is a sum of indicators, each zero or one. With a bar of zero the inequality is impossible for any choice of retrained weights. This is the plan-impossibility stop. No post-training T3 performance is claimed.

## T1, T2, T4 and DEFAULT

**T1.** [Training status](t1_training/status.json). Training wall time 0 s. No training command, budget probe, seed consumption, learned weights or new policy SHA-256s. The four reserved training seeds in the registration were never used. The three-hour limit was not the blocker.

**T2.** [Random-policy records](t2_vs_random.json), [original game log](baseline/t2.log), [runner](tools/vs_random.py).

| Character | Untouched shipped wins | Fixed shipped wins | Fixed retrained wins |
|---|---:|---|---|
| FLEX | 81/100 | Not run | Not run |
| RUSH | 76/100 | Not run | Not run |
| ZONE | 89/100 | Not run | Not run |
| GRAB | No policy | No bar | Not run |

The 300 untouched games used [evaluate.run_evaluation_game](../../evaluate.py) with the same character for both players, alternating the learned player's side as in evaluate_vs_random. The learned player was first on odd seeds. Seeds 1–100 per character, three stocks, Battlefield, 10,800-tick cap, stochastic CPU PolicyNetwork and the repository's RandomPolicy. All 300 finished with a winner. The fixed shipped T3 result arrived before fixed T2, so neither fixed T2 arm ran. The original win counts do not establish a fixed-game threshold.

**T4.** [Travel report](t4_report.json). The shipped walk/run result is available. No new model exists for a head-to-head comparison. The recorded RUSH–ZONE games used shipped policies on both sides.

**DEFAULT.** [Path record](final/default.json), [selector](tools/common.py), [driver](tools/match.py) and [trace CLI](tools/trace_writer.py). The harness selects `checkpoints/char_variety_ps5/` by default and the existing `checkpoints/char_variety/` with `--shipped`. The shipped flag was used for both match arms and the untouched T2 evaluation. The default set is absent, so the no-flag path cannot load it. No default fallback or checkpoint path was added to game code. No checkpoint file was written.

## P1 · All moves

**Source diagnosis and treatment.** The [original dispatch](baseline/pin_2ac8a88/game_engine.py#L960) bypassed the sole [normal movement friction step](baseline/pin_2ac8a88/game_engine.py#L1011) during attacks. With a directional press, normal movement also wrote walk speed on the entry tick. The [current dispatch](../../game_engine.py#L964) applies the same signed 0.85 factor and below-0.1 cutoff to grounded carry in attacks, specials, counters and reflectors. The [entry step](../../game_engine.py#L1069) uses incoming speed when a horizontal command would overwrite it. From rest, a new direction still takes its original first step. An attack that turns keeps the signed momentum of the previous tick under friction while facing follows input. Side specials retain their explicit speed on all four characters. Roll updates, attack clocks, jumps and air friction remain in their original code paths.

**Scripted game evidence.** [Move driver](tools/moves.py), [original moves](baseline/p1_moves.json), [first fixed receipt](final/p1_moves.json), [delivery receipt](final/accepted/p1_moves.json), [three-run equality](final/p1_reproduction.json). The sweep reads all 16 character records per fighter, omits the five aerial entries and adds both rolls. A real signed walking step precedes the move. The three smashes per character have no input selector, so the script enters ATTACKING with the original character's AttackData at frame zero. The backward roll uses the engine's dodge entry. Other moves use actual inputs. Distances measure the first move-duration steps, with input entries numbered 0 through duration−1 and directly entered moves numbered 1 through duration. Release displacements are also retained individually. The full controls include the release tick.

The original had 904/3,834 matching samples. Delivery had 3,834/3,834, maximum velocity error 0 at tolerance 1e-9. All 24 set-speed cases match the original, including every sampled row hash. The table gives absolute travel in pixels, original → fixed. Each direction was checked separately. Both signs agree at the displayed precision.

| Move | RUSH | ZONE | GRAB | FLEX |
|---|---:|---:|---:|---:|
| Jab | 47.60 → 20.34 | 42.84 → 15.02 | 44.88 → 11.90 | 51.00 → 16.34 |
| Forward Tilt | 88.00 → 22.03 | 78.40 → 15.25 | 77.00 → 11.90 | 84.00 → 16.34 |
| Up Tilt | 68.00 → 21.79 | 61.88 → 15.25 | 59.84 → 11.90 | 66.30 → 16.34 |
| Down Tilt | 61.20 → 21.45 | 52.36 → 15.25 | 56.10 → 11.90 | 61.20 → 16.34 |
| Forward Smash | 160.00 → 22.03 | 134.40 → 15.25 | 127.60 → 11.90 | 132.00 → 16.34 |
| Up Smash | 152.00 → 22.03 | 117.60 → 15.25 | 114.40 → 11.90 | 120.00 → 16.34 |
| Down Smash | 140.00 → 22.03 | 106.40 → 15.25 | 105.60 → 11.90 | 114.00 → 16.34 |
| Neutral Special | 153.00 → 22.03 | 90.44 → 15.25 | 102.85 → 11.90 | 96.90 → 16.34 |
| Side Special | 140.00 → 140.00 | 137.50 → 137.50 | 123.75 → 123.75 | 120.00 → 120.00 |
| Up Special | 163.20 → 22.03 | 83.30 → 15.25 | 97.24 → 11.90 | 114.75 → 16.34 |
| Down Special | 187.00 → 22.03 | 119.00 → 15.25 | 112.20 → 11.90 | 81.60 → 16.34 |
| Roll Forward | 189.60 → 189.60 | 130.40 → 130.40 | 106.60 → 106.60 | 142.20 → 142.20 |
| Roll Backward | 191.04 → 191.04 | 131.34 → 131.34 | 107.46 → 107.46 | 143.28 → 143.28 |

## P2 and GLIDE · Paired replay

**End-to-end matches.** Pinned [sources](baseline/pin_2ac8a88/), [baseline](baseline/runs.json), [post-edit pin](reference/runs.json), [fixed](final/runs.json), [P2 comparison](p2_prefix.json), [grep](final/trace_clock.log). The order identifies the untouched revision as 2ac8a88. Its 61 source hashes matched PS4 A1. Both game modules were copied before edits. All original runs reproduced [PS4's final hashes](../ps4/final/runs.json), including action digests, tick zero, rematches and complete trace bytes. After edits, all 21 pinned streams matched the isolated baseline again. The writer recorded the PS3 fields. The static attack lookup cache is outside that schema. SHA-256 compares each complete sorted compact JSON row. No recorded key is masked. The sole L09 match is the game's time_remaining.

RUSH vs ZONE on Battlefield, seeds 20261213–20261233, 3,600 calls to step per seed with freeze included. When a game ends the next tick starts a fresh game on the same sampler stream. Both players' starting rows match for all 21 seeds. The raw [original](baseline/traces/), [control](reference/traces/) and [fixed](final/traces/) streams are keyed by seed.

**Cutoff.** The [comparer](tools/prefix.py) records the first grounded attack with nonzero movement speed and also requires the previous tick's speed to have been nonzero for the reported carry cutoff. A fresh direction from rest gives 13 seeds where these differ by one tick. All 143 rows before the earlier cutoff and all 156 before the stricter cutoff agree. There are 158 equal prefix rows in total. First differences occur at the stricter cutoff in 19 seeds and one later in two. The first changed fields are position and velocity only.

| Seed | Carry tick | First difference | Equal prefix | Untouched walk-offs | Untouched losses | Fixed walk-offs | Fixed losses |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261213 | 2 | 2 | 1 | 6 | 11 | 0 | 0 |
| 20261214 | 3 | 3 | 2 | 5 | 6 | 0 | 0 |
| 20261215 | 3 | 3 | 2 | 2 | 6 | 0 | 0 |
| 20261216 | 2 | 2 | 1 | 4 | 5 | 0 | 0 |
| 20261217 | 2 | 2 | 1 | 2 | 5 | 0 | 0 |
| 20261218 | 6 | 6 | 5 | 3 | 4 | 0 | 0 |
| 20261219 | 29 | 29 | 28 | 4 | 6 | 0 | 0 |
| 20261220 | 2 | 2 | 1 | 3 | 4 | 0 | 0 |
| 20261221 | 21 | 21 | 20 | 2 | 4 | 0 | 0 |
| 20261222 | 2 | 2 | 1 | 2 | 3 | 0 | 0 |
| 20261223 | 2 | 2 | 1 | 3 | 5 | 0 | 0 |
| 20261224 | 3 | 3 | 2 | 3 | 4 | 0 | 0 |
| 20261225 | 2 | 3 | 2 | 2 | 3 | 0 | 0 |
| 20261226 | 17 | 17 | 16 | 2 | 4 | 0 | 0 |
| 20261227 | 23 | 24 | 23 | 4 | 6 | 0 | 0 |
| 20261228 | 2 | 2 | 1 | 6 | 7 | 0 | 0 |
| 20261229 | 21 | 21 | 20 | 3 | 5 | 0 | 0 |
| 20261230 | 2 | 2 | 1 | 2 | 2 | 0 | 0 |
| 20261231 | 29 | 29 | 28 | 3 | 4 | 0 | 0 |
| 20261232 | 2 | 2 | 1 | 7 | 8 | 0 | 0 |
| 20261233 | 2 | 2 | 1 | 2 | 4 | 0 | 0 |

**Ground travel.** [Untouched census](baseline/travel_by_state.json) and [fixed census](final/travel_by_state.json). Sum absolute x displacement over consecutive grounded samples, assign each displacement to the resulting state, exclude stock and match reset teleports. The ratio uses pooled pixels for both players. The attack share fell on 21/21 seeds. On seed 20261213 it fell from 92.326020% to 83.827008%. Including landing ticks gives 92.571451% → 85.776192% across the 21 seeds.

| Grounded state | Untouched px | Fixed px |
|---|---:|---:|
| ATTACKING | 293,703.24 | 61,104.50 |
| IDLE | 16,168.27 | 262.53 |
| WALKING | 7,306.39 | 9,870.10 |
| RUNNING | 0.00 | 0.00 |
| LANDING | 13.85 | 1.38 |
| HITSTUN | 43.29 | 0.00 |
| Total | 317,235.05 | 71,238.52 |

**Not claimed fixed.** The shipped policies still travel predominantly during attacks and no fixed match finished inside these 60-second windows. The sample establishes no general walk-off rate, AI improvement or visual quality. W1–W7 are separate.

## TESTS, delivery and deviations

**Suite evidence.** [Lead](lead/base_tests.txt) · [local BASE](baseline/tests.log) · [iteration 1](iteration1/tests.log) · [iteration 2](iteration2/tests.log) · [delivery](final/accepted/tests.log) · [test names](final/test_names.json) · [audit](final/receipt_audit.log). Tests ran with DISPLAY=:2, PYTHONDONTWRITEBYTECODE=1 and no cache provider. Both runs used the [suite command](tools/suite.sh) with a JUnit XML output sink. The [76 added tests](../../tests/test_ps5_pt.py) also ran against [the untouched imports](reference/p1_tests.log), where 68 failed and the eight set-speed controls passed. The delivery passed all 76. All 126 lead passes and all 128 local passes were retained. Neither named timing flake failed locally. No rerun exception was used.

The first two full runs after the edit were RED at `test_characters.py::test_headless_match`. No existing test was changed. The messages were

```text
AssertionError: Should run at >50000 FPS headless, got 48696
AssertionError: Should run at >50000 FPS headless, got 46991
```

The [first](iteration1/cost_first.log) and [second](iteration2/cost_live.log) profiles led to moving friction into existing state dispatch, skipping no-op landing calls using the original early-return condition and replacing the support generator with the same short-circuit interval search. The third full suite passed the speed assertion. Its log does not expose a passing FPS number. This is a suite result on a loaded machine, with no broader timing guarantee. The [pin](final/accepted/floor_pin.log) and [delivery](final/accepted/floor_live.log) returned identical serialized boundary outcomes for 151,200 constructed platform cases, including 1,400 landing callbacks. The [stock audit](final/stock_audit.json) independently checks the optimization on actual match rows.

The suite still exits 1. The nine persistent failures report `RuntimeError: Cannot open display: :99` in both local suites. Eight are in test_effects_comprehensive.py and one is in test_visual_effects.py. Their names and messages are in the [named comparison](final/test_names.json).

**Deviations.** No gate repairs, test edits, deletions, git operations or checkpoint writes. The first suite and move receipts were written in final/ before the timing failure. They remain there. Subsequent runs used fresh iteration directories. Use [final/accepted/](final/accepted/) for the third iteration's source binding, diff, tests and move run. The three P1 case arrays agree exactly. [Index](final/INDEX.md). A terminal preview of the first XML ended with a broken pipe. All saved XML files parsed in full. The lead aggregated 122 inputs without recording its serialization. An exploratory digest-format probe was inconclusive. All 122 files were verified individually using the PS2 input and PS4 A1 source manifests and the local [input hashes](baseline/inputs.sha256). No protected file changed. The local/ runtime directories contain no files. No retired files.

**Integrity.** [Registration pins](registration.sha256), [baseline pins](BASELINE.sha256), [delivery source hashes](final/accepted/sources.sha256), [plan receipt](final/plan.sha256). The game delta is confined to the attack-state tuple and four GameLoop methods. The other 60 original Python sources match byte for byte. Removing comments leaves the edited Python syntax trees unchanged. No renderer, rig, training, policy or character data changes. The lead owns any plan amendment or merge.

## Prior art

- SFF GameLoop, characters and PS5 plan (2026) supply the existing signed floor decay, cutoff, set-speed exceptions and attack data. PS5_PT applies that same decay on entry and during grounded attack updates.
- SFF PS3/PS4 (2026) supply the match sampler, rematch stream, JSON rows, prefix comparisons, support predicate, edge tests and F5 windows. PS5_PT adds the signed move census, incoming-speed cutoff, two policy paths, pooled state travel, independent stock audit and boundary comparison. SFF evaluate.py (2026) supplies the opponent, side rotation and game cap.
- Aho, Sethi and Ullman (1986) describe loop-invariant code motion and short-circuit evaluation. The change guards the landing loop and retains PS4's predicates. McKeeman (1998) describes differential testing. NIST FIPS 180-4 (2015) supplies SHA-256.
- Harris et al. (2020) and Paszke et al. (2019) supply NumPy and PyTorch. The driver retains the PS4 sampler and reads CPU tensors by name. PSF Python 3.12 (2023) supplies enum identity, profiling and AST checks. pytest (2024) supplies parameterization and JUnit XML. Existing trainer references include Schulman et al. (2016, GAE) and Schulman et al. (2017, PPO). No optimization update ran.
- External references unverified — lead to check “Aho Sethi Ullman loop invariant code motion short circuit Boolean”, “McKeeman Differential Testing for Software”, “FIPS 180-4 SHA-256”, “NumPy array programming”, “PyTorch state_dict weights_only map_location”, “Python 3.12 enum cProfile ast tokenize”, “pytest parametrize junitxml”, “Generalized Advantage Estimation” and “Proximal Policy Optimization Algorithms”. No prior art known to me for this exact combined PS5 census.

## Proposed CHANGELOG.md entry

2026-12-14 | PS5_PT | Applied existing floor friction to carried speed during grounded attacks for P1. Rolls and side specials retain their set speeds. Skipped redundant landing checks to meet the headless test's timing bar. Training stopped before launch because T3 requires fewer than zero walk-offs. Commit pending lead review.
