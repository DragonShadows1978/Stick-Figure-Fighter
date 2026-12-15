# PS5_PT_A1 blocked at the three-hour training limit

**The shipped policies remain the default.** Training timed out with FLEX and RUSH saved, ZONE incomplete and GRAB unstarted. FLEX won 3 of 100 against random on the fixed game, below shipped FLEX's 12. That miss determines the default under [David's ruling](../../../docs/PLAN_PS5_RULING_T3.md#L21). The [training limit](../../../orders/PS5_PT_A1.md#L27) is the STOP. There is no retrained ZONE file with which to measure T3.

[Registration](REGISTRATION.md) · [Ledger](ITERATIONS.md) · [Original order](../../../orders/PS5_PT_NO_GLIDE_RETRAIN.md) · [Amendment](../../../orders/PS5_PT_A1.md) · [r1 findings](../REPORT.md) · [Training status](../t1_training/a1/status.json) · [T2 records](t2_vs_random.json) · [T3 status](t3_walkoffs.json) · [T4 records](t4_report.json) · [Stock table](t4_stocks_lost.csv)

## Gate lines

```text
P1 PASS | 24/104 -> 104/104 cases. Friction 0/80 -> 80/80. All 856 roll and side-special rows identical.
P2 PASS | 21/21 pinned traces reproduced -> 21/21 prefixes passed. All 156 required rows identical.
GLIDE PASS | Shipped attack travel 92.582218% -> 85.774525% of grounded distance, 293,703.24 -> 61,104.50 px.
T1 RED / STOP | 0 -> 2/4 saved policies, 990/1,600 games, 98/160 completed updates. Timeout 10,800 s, rc=124. Shell interval 10,806 s.
T2 PARTIAL | Fixed wins per 100, shipped -> retrained. FLEX 12 -> 3, RUSH 17 -> 26, ZONE 3 -> unavailable, GRAB no bar -> unavailable.
T3 NOT MEASURED | Shipped walk-offs 70 -> 0 with the fix, stocks lost 106 -> 0. Retrained RUSH vs retrained ZONE unavailable. Bar <= 0.
T4 PARTIAL | Walk/run 13.855010% fixed shipped -> unavailable for both retrained. Retrained RUSH vs shipped ZONE 11.913384%, wins 0/0, stocks lost 10/4. Reverse unavailable.
DEFAULT PASS | Shipped checkpoints/char_variety/ retained. No flag and --shipped each reproduced 21/21 fixed traces.
TESTS PASS | Lead 126 passed, 11 failed -> r1 204 passed, 9 failed -> A1 204 passed, 9 failed. All 76 P1 tests passed. Suite rc=1.
PLAN PASS | SHA-256 8b0f1bcbb450471668c405064dcf93b1f544ed322657773879d9187e9aebace9.
RULING PASS | SHA-256 ab8d482247516f6a387ff14fad50284614a40a098f2eb9bb35059ec35067526f.
```

## T1 · CPU training and budget STOP

**End-to-end training evidence.** [Command](../t1_training/a1/train.command) · [Metadata and configuration](../t1_training/a1/train_start.json) · [Console](../t1_training/a1/train.log) · [Every event](../t1_training/a1/train.jsonl) · [Exit](../t1_training/a1/train.exit) · [Checkpoints](../t1_training/a1/policies.sha256) · [Wrapper](../tools/train_a1.py) · [Recipe](../../../train_character_variety.py#L87)

The shipped fixed T2 run finished at 22:25:06 UTC on December 14, before the probe and training. The wrapper used the existing 400-game train_character call with a RandomPolicy FLEX opponent. OMP_NUM_THREADS and CPU torch threads were both four. Seeds initialize Python, NumPy and CPU torch once per character. Counters in the event log are the one-based ordinals in these continuous streams. The network architecture, reward, actions, game rules, optimizer and recipe parameters stayed unchanged. The observer reads Python start and return events.

The single invocation had a 10,800-second timeout. [Start](../t1_training/a1/train.begin) 2026-12-14T22:30:20Z and [return](../t1_training/a1/train.end) 2026-12-15T01:30:26Z are shell timestamps at whole-second resolution. They bracket the timeout command, including startup and exit. The measured shell interval is 3 h 00 min 06 s. No completed four-character duration exists. The last console progress line and the exit were

```text
ZONE game 180 update 18 steps 1890972 elapsed 2192.3208583211526
rc=124
```

| Character | Seed | Games returned | Updates returned | Frames collected | Frames in completed updates | Saved |
|---|---:|---:|---:|---:|---:|---|
| FLEX | 2026121401 | 400 | 40 | 4,071,490 | 4,071,490 | Yes |
| RUSH | 2026121402 | 400 | 40 | 4,234,851 | 4,234,851 | Yes |
| ZONE | 2026121403 | 190 | 18 | 1,998,972 | 1,890,972 | No |
| GRAB | 2026121404 reserved, unused | 0 | 0 | 0 | 0 | No |
| Total | | 990 | 98 | 10,305,313 | 10,197,313 | 2 |

ZONE game 190 is the last per-game record, 2,218.366 s into the episode stream. Its final ten games account for 108,000 frames without a completed update. There is no checkpoint for the interrupted character. No training resumed. Both completed policies were saved once, reloaded and checked for finite values and exact equality across eight tensors each.

```text
96cf7032e4332df9136a19e5ad071736ee5b9ce1b0fb8e35ebed5e1b6f9091cb  checkpoints/char_variety_ps5/flex_policy.npz
e11ae83c06a15815e806b4ed7f1f97301ceee211d8dc792b1efea8a38f377c38  checkpoints/char_variety_ps5/rush_policy.npz
```

**Timing evidence.** [Probe](../t1_training/a1/probe.json) · [Config check](../t1_training/a1/probe_check.log) · [Timing by character](../t1_training/a1/timing.log)

The isolated FLEX batch, seed 2026121400, took 50.683 s for ten games and one update, 107,660 frames. Its 5.068292 s/game projected to 8,109.27 s for 1,600 games. The frame-cap projection was 8,134.88 s. Both were under 10,800 s. Setup was a separate 3.285 s. No probe weights were retained.

| Stream | Collection s per 10,000 frames | PPO s per 10,000 updated frames | Wall s per game through last completed batch |
|---|---:|---:|---:|
| Probe | 2.275 | 2.392 | 5.068 |
| FLEX | 2.337 | 4.766 | 7.327 |
| RUSH | 2.390 | 10.837 | 14.081 |
| ZONE | 2.355 | 9.225 | 12.180 |

**Reasoning.** Most of the extra elapsed time accumulated in PPO update calls. These measurements do not establish a cause for the slowdown. Nothing in this run authorizes extending the budget.

## T2 · Fixed game against RandomPolicy

**End-to-end evaluation.** [Pretraining control](../t2_shipped_fixed.json) · [Shipped log](shipped/t2.log) · [Saved policies only](retrained_partial/scope.json) · [Retrained log](retrained_partial/t2.log) · [Recount](audit.log)

Each measured cell used all 100 seeds from 1 through 100, same character for both players, Battlefield, three stocks, learned player first on odd seeds. Only an actual win counts. Every unresolved game reached the 10,800-tick evaluator cap. Training wins play no part in this table. The original game’s 81, 76 and 89 wins in [r1](../baseline/t2_vs_random.json) were diagnostics. The shipped wins below set the fixed-game thresholds.

| Fighter | Shipped wins | Losses | Unresolved | Retrained wins | Losses | Unresolved | Win difference | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| FLEX | 12 | 1 | 87 | 3 | 1 | 96 | −9 | Miss |
| RUSH | 17 | 0 | 83 | 26 | 1 | 73 | +9 | Meets |
| ZONE | 3 | 0 | 97 | — | — | — | — | Missing model |
| GRAB | — | — | — | — | — | — | — | No bar, unstarted |

The [partial-output driver](../tools/saved_a1.py) limited the evaluation roster to every completed checkpoint with 400 games and 40 updates. It called the unchanged [r1 evaluator](r1_tools/vs_random.py) with explicit retrained paths. FLEX's miss prevents promotion even though RUSH met its bar. Missing results remain unknown.

## T3 · No result for the required pair

**End-to-end control and missing coverage.** [Original losses](../baseline/walkoffs.json) · [Fixed shipped audit](../final/stock_audit.json) · [T3 record](t3_walkoffs.json)

| Fighter | Original shipped walk-offs / losses | Fixed shipped walk-offs / losses | Fixed retrained walk-offs / losses |
|---|---:|---:|---:|
| RUSH | 42 / 61 | 0 / 0 | — |
| ZONE | 28 / 45 | 0 / 0 | — |
| Total | 70 / 106 | 0 / 0 | — |

Each entry represents two counts. A stock decrement meets PS4 F5 if the preceding 180 ticks have no positive damage-percent change for that player. The loss tick is excluded and rematches start a new window. The shipped reference has 151,200 fighter observations at three stocks. T3 requires both retrained policies together. The single mixed pairing below answers a different question.

## T4 · Travel, wins and stocks

**End-to-end matches.** [Shipped scores](../final/scores.json) · [Shipped travel](../final/travel_by_state.json) · [Head-to-head traces](h2h_rush_new/traces/) · [Scores](h2h_rush_new/scores.json) · [Travel](h2h_rush_new/travel_by_state.json) · [Loss events](h2h_rush_new/walkoffs.json) · [Raw recount](../tools/audit_a1.py)

RUSH P1, ZONE P2, Battlefield, 3,600 ticks including freeze for each seed. The 21 windows in each measured assignment all ended with play still in progress. Zero completed bouts, zero ties and zero rematches in each. A stock lead did not earn a win. Pairs below give RUSH / ZONE, including stocks remaining at the end of each window summed over 21 seeds.

| RUSH vs ZONE | Wins | Stocks lost | Stocks taken | Stocks left | F5 | Walk/run px / total ground px | Share |
|---|---:|---:|---:|---:|---:|---:|---:|
| Shipped vs shipped | 0 / 0 | 0 / 0 | 0 / 0 | 63 / 63 | 0 / 0 | 9,870.10 / 71,238.52 | 13.855010% |
| Retrained vs retrained | — | — | — | — | — | — | — |
| Retrained vs shipped | 0 / 0 | 10 / 4 | 4 / 10 | 53 / 59 | 4 / 0 | 5,973.85 / 50,144.04 | 11.913384% |
| Shipped vs retrained | — | — | — | — | — | — | — |

Travel is pooled absolute horizontal displacement on consecutive grounded ticks, classified by resulting state and excluding stock and bout resets. Neither observed pairing recorded RUNNING distance. WALKING + RUNNING as a share of each fighter's own ground travel was 16.437950% / 9.006196% for shipped vs shipped and 13.958169% / 10.092829% for retrained vs shipped.

### Stocks lost per seeded match

Each cell gives RUSH / ZONE. The [CSV](t4_stocks_lost.csv) also has match totals. A dash or NA means the pairing lacked a retrained ZONE. The last column lists the retrained RUSH F5 loss tick in the measured head-to-head, when present.

| Seed | Shipped vs shipped | Retrained vs retrained | Retrained vs shipped | Shipped vs retrained | F5 tick |
|---:|---:|---:|---:|---:|---:|
| 20261213 | 0 / 0 | — | 1 / 0 | — | |
| 20261214 | 0 / 0 | — | 0 / 0 | — | |
| 20261215 | 0 / 0 | — | 1 / 0 | — | 3251 |
| 20261216 | 0 / 0 | — | 1 / 1 | — | |
| 20261217 | 0 / 0 | — | 0 / 0 | — | |
| 20261218 | 0 / 0 | — | 0 / 0 | — | |
| 20261219 | 0 / 0 | — | 1 / 0 | — | |
| 20261220 | 0 / 0 | — | 0 / 0 | — | |
| 20261221 | 0 / 0 | — | 0 / 0 | — | |
| 20261222 | 0 / 0 | — | 0 / 0 | — | |
| 20261223 | 0 / 0 | — | 0 / 1 | — | |
| 20261224 | 0 / 0 | — | 1 / 0 | — | 2097 |
| 20261225 | 0 / 0 | — | 1 / 0 | — | 2352 |
| 20261226 | 0 / 0 | — | 1 / 0 | — | |
| 20261227 | 0 / 0 | — | 1 / 0 | — | 3362 |
| 20261228 | 0 / 0 | — | 1 / 0 | — | |
| 20261229 | 0 / 0 | — | 0 / 0 | — | |
| 20261230 | 0 / 0 | — | 0 / 1 | — | |
| 20261231 | 0 / 0 | — | 1 / 1 | — | |
| 20261232 | 0 / 0 | — | 0 / 0 | — | |
| 20261233 | 0 / 0 | — | 0 / 0 | — | |
| Total | 0 / 0 | — | 10 / 4 | — | 4 events |
| Lost per match | 0 / 0 | — | 0.476190 / 0.190476 | — | |

Across the mixed pairing, 14 losses in 21 matches is 0.666667 combined per match. The four F5 events were all on RUSH. Two had earlier damage outside the 180-tick window. This is a finite observation under one assignment. No all-retrained walk-off count or head-to-head sweep is inferred.

## DEFAULT, P1, P2, GLIDE and TESTS

**Selector verification.** [Default decision](default.json) · [Selector diff](common.diff) · [Evaluator diff](vs_random.diff) · [No flag](default/comparison.log) · [Explicit shipped flag](shipped_flag/comparison.log)

The PS5 harness defaults to `checkpoints/char_variety/` even with partial new files on disk. The explicit mixed assignment still resolves the two paths separately. For both the no-flag and shipped-flag invocations the full runs.json, starts.jsonl and all 21 raw traces were byte-identical to r1 final, 75,600 rows each. The game has no new policy path.

**r1 evidence retained.** [Moves](../final/accepted/p1_moves.json) · [Move table and diagnosis](../REPORT.md) · [P2](../p2_prefix.json) · [Original travel](../baseline/travel_by_state.json) · [Fixed travel](../final/travel_by_state.json)

All 3,834 move samples passed at delivery, including 856 identical roll and side-special rows. P2 matched 42 starting fighter states and all 156 required rows. The shipped ground attack share passed the original over-50% calibration and fell after P1. The walk/run share rose from 2.303148% to 13.855010%. A1 made no game, rig or P1 test edit.

**Suite evidence.** [Lead BASE](../lead/base_tests.txt) · [Command](../iteration4_a1/command.txt) · [Full log](../iteration4_a1/tests.log) · [JUnit](../iteration4_a1/tests.xml) · [By-name comparison](test_names.json) · [All failure messages](test_check.log)

One full A1 run on DISPLAY=:2. Retained 126/126 lead and 128/128 local BASE passes. All 213 individual outcomes match r1 delivery. Neither timing flake failed. No exception or retry. The suite returned 1. All nine failures, eight in test_effects_comprehensive.py and one in test_visual_effects.py, reported `RuntimeError: Cannot open display: :99`. The final pytest line was `9 failed, 204 passed, 46 warnings in 15.16s`.

## Deviations and limits

The budget exhausted during ZONE despite a passing registered probe. The incomplete T1 is RED. The two finished files were evaluated for reporting only, using all registered seeds. The all-retrained comparison and opposite head-to-head have no result. No harness repair, threshold change, extra training or replacement policy. The diagnostic read of /sys/fs/cgroup/cpu.max returned `head: cannot open '/sys/fs/cgroup/cpu.max' for reading: No such file or directory`. No cgroup estimate entered the decision.

**Not claimed fixed.** The original plan's four-policy training deliverable, T3 for a retrained pair, and complete T4 coverage remain open. The finite T2 results do not establish a general win probability. The nine pre-existing display failures persist. W1–W7, visual acceptance and merge remain outside this order. Any further training requires a separate lead decision.

**Integrity.** [Preflight](preflight.log) · [Integrity check](integrity.log) · [Original hashes](originals.sha256) · [Current tools](tools.sha256) · [Document pins](documents.sha256)

The parent report and ledger are the sealed r1 history. See this directory for A1. All 122 inputs and all r1 game and test bytes remain unchanged. The original r1 delivery manifest verifies 193 entries in place. The two active tool paths changed for the ruling. The original [common.py](r1_tools/common.py) and [vs_random.py](r1_tools/vs_random.py) bytes verify against the remaining two r1 hashes. The original manifests have not been rewritten. The evaluator body is byte-identical. The training command documents this single run. Its pre-selection pins refer to the archived tool versions and its output guard excludes a second run in place. No git commands, deletes or retired files. The local runtime directories, including the empty torchinductor_vader cache directory under ../local/tmp, hold no files. The two saved checkpoints and all raw receipts are retained.

## Prior art

- SFF PS3, PS4 F5, PS5_PT, the character-variety recipe and evaluator (2026) supply match streams, row schema, damage windows, travel, seeded side rotation, network and training. David's 2026 ruling supplies the amended T3 and all-three shipping rule. A1 adds isolated CPU receipts, the observed decision, checkpoint validation and per-match reporting for the available arms.
- Schulman et al. (2016, GAE and 2017, PPO), Kingma and Ba (2015, Adam), Harris et al. (2020, NumPy) and Paszke et al. (2019, PyTorch) underlie the existing implementation. No learning rule changed.
- Shannon (2022, PEP 669) and PSF Python 3.12 (2023) supply execution events and data handling. NIST FIPS 180-4 (2015), McKeeman (1998) and SFF PS5_PT’s pytest JUnit XML comparison (2026) supply hashing, differential checks and named test comparisons. A1 reconciles completed batches, window counts and no-flag replays.
- External references unverified — lead to check “Generalized Advantage Estimation”, “Proximal Policy Optimization Algorithms”, “Adam a method for stochastic optimization”, “NumPy array programming”, “PyTorch state_dict”, “PEP 669 PY_RETURN”, “Python ast tokenize csv”, “FIPS 180-4 SHA-256”, “McKeeman Differential Testing for Software” and “pytest junitxml”. No prior art known to me for this exact PS5 report combination.

## Proposed CHANGELOG.md entry

2026-12-14 | PS5_PT / PS5_PT_A1 | Applied floor friction to grounded attack carry while preserving roll and side-special speeds. Skipped redundant landing checks for the headless timing requirement. Recorded completed FLEX and RUSH training outputs. Kept the shipped PS5 harness default under David's T2 condition after FLEX missed its bar. Training reached the three-hour limit during ZONE. Commit pending lead review.

PS5_PT BLOCKED: three-hour training limit reached during ZONE. GRAB never started.
