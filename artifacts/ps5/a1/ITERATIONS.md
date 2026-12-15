# PS5_PT_A1 implementation ledger

## 01 · 2026-12-14 UTC · Registration

Read David's ruling, the local house mirror, both orders, plan, r1 registration/ledger/report, GameLoop, match, T2, travel, test, policy, episode and PPO sources. The methods exercise the requested mechanisms. The earlier diagnosis used the PS4 floor and fixed attack carry. The fixed control in final/stock_audit.json is the binding T3 reference. Three shipped policies only, no GRAB and no new folder. Both registrations fix the seed streams and timing rule. No gate run before this amendment. Environment from worktree root via source artifacts/ps5/tools/env.sh. D=$A/a1 and J=$L/a1. Where the original ledger and report are sealed, this file and REPORT.md in a1 continue them without invalidating their hashes. Next verify hashes and fixed-game reference, then run shipped T2 first.

Prior art. SFF PS3/PS4, PS5_PT and David's PS5 ruling (2026) supply existing seeded match rows, F5 windows, paired evaluator and shipping decision. SFF train_character_variety, trainer and experience (2026) supply the CPU recipe. A1 adds receipts for this comparison and routing. NIST FIPS 180-4 (2015) SHA-256 for integrity. External reference unverified — lead to check "FIPS 180-4 SHA-256". No prior art known to me for this exact PS5 order combination.

## 02 · 2026-12-14 UTC · Control checks and first fixed T2 run

timeout 120s sha256sum --check --quiet per preflight.log, then timeout 45s python3 to inspect the three CPU models, hashes, runtime and saved P and T3 readings. All 195 r1 delivery, 48 baseline, 122 input, 9 instrument, 2 accepted source, 10 r1 registration and 29 A1 registration entries verified. Both immutable document hashes match. P1 24 → 104 of 104. P2 21/21, 156 required. GLIDE attack fraction 0.9258221768816525 → 0.8577452534742109. Fixed stocks 151200 at three, zero losses or walk-offs. No candidate policy on disk. Now timeout 5400s python3 -u "$T/vs_random.py" "$D/shipped" --shipped with CPU torch 4. Per-arm log, UTC boundaries and exit under shipped/. No training.

Prior art. SFF evaluate_vs_random, PS5_PT tools/vs_random.py and PolicyNetwork (2026) supply stochastic mirrored play, side rotation and re-seeding. A1 uses the same method on the fixed game for its actual control.

## 03 · 2026-12-14 UTC · Fixed shipped T2 measured before the probe

22:12:44–22:25:06 UTC. rc=0. Wrote artifacts/ps5/t2_shipped_fixed.json byte-identical to a1/shipped/t2_vs_random.json. timeout 10s sha256sum --check verified a1/shipped.sha256. timeout 20s python3 recount in shipped_recount.log checked policy hashes, sources, arm settings, 3×100 seed and side pairs, raw winners, caps, frames, and destination absence. FLEX 12 wins, 1 loss, 87 unresolved in 1055278 frames. RUSH 17/0/83 in 1029853. ZONE 3/0/97 in 1072103. The 267 unresolved games all reached the evaluator cap of 10800. The three exact thresholds are 12, 17, 3. No comparison bar for GRAB.

Next instrument the fixed CPU recipe by observing returns from the unchanged functions. Time ten FLEX collect_episode calls and one PPOTrainer.update. The wall between the first collection start and the update's end, divided by ten and multiplied by 1600, is the registered budget measurement. Record initialization and a full-frame projection separately. No file save or continuation of the probe. One unchanged 400-game call per character only if inside the budget.

Prior art. Schulman et al. (2016) GAE, Schulman et al. (2017) PPO, Kingma and Ba (2015) Adam, Harris et al. (2020) NumPy, Paszke et al. (2019) PyTorch as already used by SFF (2026). Shannon, PEP 669 (2022) and PSF Python 3.12 (2023) supply local monitoring callbacks. A1 observes these CPU episode and update returns and records continuous seed streams and elapsed time. No learning rule change. External references unverified — lead to check "Generalized Advantage Estimation", "Proximal Policy Optimization Algorithms", "Adam a method for stochastic optimization", "NumPy array programming", "PyTorch state_dict map_location", "Mark Shannon PEP 669 sys.monitoring PY_RETURN".

## 04 · 2026-12-14 UTC · Training instruments

Wrote tools/train_a1.py and tools/train_a1.sh and sealed a1/training_tools.sha256. Python 3.12 local start and return events record arguments and results without modifying the original functions. timeout 45s python3 checked TrainingConfig construction with the real frame and four CPU torch threads (t1_training/a1/runtime.log). Static bash -n and Python parse identity passed. No harness repairs. Optional host metadata read of /sys/fs/cgroup/cpu.max returned "head: cannot open '/sys/fs/cgroup/cpu.max' for reading: No such file or directory". No cgroup value used. The gate measures actual game and update wall time.

Running timeout 720s bash "$T/train_a1.sh" probe, which checks all hashes, invokes the in-memory probe with a 600s timeout and writes the command, start, per-event log, result and exit to t1_training/a1. The tool uses the original PolicyNetwork, PPOTrainer, TrainingConfig defaults identical to all train_character arguments, RandomPolicy, collect_episode and PPOTrainer.update. Prior art as in 03 plus NIST (2015) FIPS 180-4 digest and Paszke et al. (2019) state_dict load, unverified — lead to check "FIPS 180-4 SHA-256" and "PyTorch state_dict weights_only". A1 binds source and baseline hashes and will check the saved tensors against the actual returned policies.

## 05 · 2026-12-14 UTC · Timing and T1 decision

Probe rc=0. Verified t1_training/a1/probe.jsonl and read probe.log. timeout 20s python3 checked ten games plus one update, elapsed, actual threads and all ten explicit recipe fields via Python AST comparison, as in PS5_PT receipt_audit.py (2026) and PSF (2023), unverified — lead to check "Python 3.12 ast literal_eval". See probe_check.log and a1/probe.sha256. 107660 steps, sum of episode calls 24.49690590891987 s, PPO update 25.756189160980284 s, 50.682918563485146 s measured wall including the inter-call intervals. 5.068291856348514 s/game ×1600 = 8109.266970157622 s <10800. Even the diagnostic projection to 10800 frames is 8134.8767673882885 s. Setup separately 3.284688400104642 s. No saved weights, no continuation. Training permitted.

Now timeout 11000s bash "$T/train_a1.sh" train. The wrapper bounds the entire T1 Python invocation at 10800 seconds in the foreground and preserves logs in t1_training/a1. 400 games per character against RandomPolicy FLEX, four threads per order, seeds fixed before evaluation. No other runs or monitor waits.

## 06 · 2026-12-15 UTC · T1 RED, training STOP

The single foreground command in 05 returned rc=124 at the three-hour limit. train.begin 2026-12-14T22:30:20Z, train.end 2026-12-15T01:30:26Z. The whole-second shell markers are 10806 s apart including startup, signal handling and exit. The enforced timeout was 10800 s. I inspected train.log, train.jsonl, both model receipts and the output directory after return. No exception in the training log. Final progress line verbatim

    ZONE game 180 update 18 steps 1890972 elapsed 2192.3208583211526

train.jsonl ends on ZONE game 190 (stream_seconds 2218.3663402898237) with no update 19 return. FLEX and RUSH finished 400 games and 40 updates each, with 8/8 returned tensors checked each. ZONE never returned a model. GRAB never started. 990 logged game returns, 98 completed PPO updates. No resume, replacement, further training, tuning, alternate recipe, game iteration, or promotion. No retrained RUSH vs retrained ZONE or shipped RUSH vs retrained ZONE run is possible. T3 is unmeasured. The time limit is the blocker regardless of the other numbers. This is a budget STOP, not a T2 or T3 result.

Only terminal reporting and verification remain. Preserve the two completed files and report their frozen-policy readings under the already registered seeds and opponents. Record only the available head-to-head assignment (retrained RUSH and shipped ZONE), never substitute the mixed pair for T3 or the all-retrained arm. Keep unavailable cells null. No shortened per-character test or promoted partial arm. Keep shipped as the harness default under David's ruling. Recheck TESTS once and report hashes. Per PS5_PT L22 the time limit is on training. Additional wall for fixed-policy reporting, tests and receipt validation will be separate.

## 07 · 2026-12-15 UTC · Frozen output inventory and time diagnosis

timeout 20s sha256sum produced t1_training/a1/policies.sha256 and a1/training_raw.sha256. Reverified registration, prior observations, tools, training logs, policies and original inputs. timeout 20s python3 grouped actual game and update durations, t1_training/a1/timing.log. Per 10000 frames, game collection was 2.275 s probe, 2.337 FLEX, 2.390 RUSH and 2.355 ZONE. Per 10000 updated transitions the PPO step was 2.392 s in the probe, then 4.766 FLEX, 10.837 RUSH and 9.225 ZONE. The time grew primarily inside the update calls. System contention was not instrumented throughout the run and its cause is unproven. No change to thread count or recipe.

Frozen-output reporting. Saved r1 copies of common.py and vs_random.py before DEFAULT routing. Sealed report_tools.sha256. tools/saved_a1.py reads every completed 400-game T1 file after verifying the hash and 40 updates. For these two only it invokes the original unchanged evaluator with explicit shipped=False and the same 100 seeds each. Neither ZONE nor GRAB has a file. Command timeout 5400s python3 -u "$T/saved_a1.py". T4 assignment command timeout 900s python3 -u "$T/trace_writer.py" "$D/h2h_rush_new" --shipped-player 2 followed by timeout 450s python3 -u "$T/readings.py" "$D/h2h_rush_new". No weight update or T3 gate.

Prior art. SFF PS5_PT vs_random.py, match.py, trace_writer.py and readings.py (2026) supply the paired evaluator, explicit mixed assignment and scoring. A1 selects all fully saved outputs by original shape of the run rather than any win threshold and labels coverage. PSF statistics.median (Python 3.12, 2023) supplies the reported medians, unverified — lead to check "Python statistics median".

## 08 · 2026-12-15 UTC · Saved T2 results

01:32:37–01:40:19 UTC. Frozen weights, 200 games using the exact r1 evaluator, rc=0. FLEX 3 wins, 1 loss, 96 unresolved vs shipped 12/1/87. RUSH 26/1/73 vs 17/0/83. See retrained_partial/, partial.sha256. Both policy hashes still agree. FLEX is below the bar. This alone determines the shipped default even apart from the absence of ZONE. No more training. The only possible head-to-head is retrained RUSH vs shipped ZONE as specified in 07.

## 09 · 2026-12-15 UTC · Mixed reporting and shipping decision

Both commands in 07 rc=0. Confirmed the two paths and their original hashes in h2h_rush_new/runs.json. All 21 ×3600 ticks, 0 rematches and 21 unfinished. New RUSH lost 10 stocks, 4 meeting F5. Shipped ZONE lost 4 stocks, 0 meeting F5. Wins 0/0. The four RUSH events were on 20261215, 20261224, 20261225 and 20261227. Pooled walk/run share 0.11913383649785261, compared with 0.13855009782170313 in r1 final. No completed games in either assignment. This is head-to-head evidence only. No T3 measurement on two retrained policies.

Decision per David's shipping condition. Fixed FLEX 3 < 12 and ZONE unavailable. Freeze PS5 tools' default to the shipped set. Keep explicit policy path assignments distinct in the mixed CLI and the T2 function, and retain --shipped. Change only the selector and default arguments, no scoring or comparison logic. Preserve the old common.py and vs_random.py byte streams in r1_tools/ and verify both before and after. Reuse all other r1 tools unmodified. Verify fresh default and --shipped full traces against r1. No game checkpoint wiring.

Prior art. David's PLAN_PS5_RULING_T3 and PS5_PT_A1 (2026) prescribe the all-three T2 condition. SFF PS5_PT common.py and vs_random.py (2026) provide paths and flags. A1 binds their no-argument behavior to the shipped set while preserving explicit mixed paths. McKeeman (1998) differential testing and NIST FIPS 180-4 (2015) SHA-256 for byte comparisons. External references unverified — lead to check "McKeeman Differential Testing for Software" and "FIPS 180-4 SHA-256".

## 10 · 2026-12-15 UTC · Shipped DEFAULT verified

Saved changes in common.diff and vs_random.diff. DEFAULT is SHIPPED in common.py. The evaluator's complete body remains byte-identical to the r1 version. Only imports, selector, argument defaults and the corresponding prior art comments changed. Archived the prior tools in r1_tools. Active tools pinned in default_tools.sha256. The frozen original manifests still refer to the r1 versions of those two active paths. Check those two entries against the archived bytes and the active paths against the A1 manifest. No r1 receipt edited.

timeout 900s python3 -u "$T/trace_writer.py" "$D/default" and the same invocation on "$D/shipped_flag" with --shipped. Both rc=0. timeout 10s cmp compared runs.json and starts.jsonl to r1 final, timeout 30s cmp per full trace compared all 21 files in each run to final/traces. Exact matches on both paths, 75600 ticks each. See default/comparison.log and shipped_flag/comparison.log. L09 grep still only time_remaining. Next recount all update and evaluation rows and each stock window, then run TESTS once.

## 11 · 2026-12-15 UTC · Terminal audit procedure

Wrote tools/audit_a1.py for immutable event recounts. PS5_PT receipt_audit.parse confirmed AST identity with comments removed for all fourteen active and two archived Python tools. Running timeout 600s python3 -u "$T/audit_a1.py". It compares updates to the corresponding intervals in train.jsonl and console log, reseeded T2 scores to stored winners, per-player distance to raw displacement and each F5 loss to an explicit 180-element slice of prior tick transitions. It checks each trace hash in both DEFAULT invocations against the fixed runs. This is receipt validation only.

Prior art. SFF PS4 F5 and PS5_PT readings and verify_stop (2026) define the window and grounded travel. A1 cross-checks the two available uninterrupted arms from raw samples and supplies the output tables. SFF trainer (2026) supplies the update counts. PS5_PT, David's ruling (2026) supply scoring and selection. NIST (2015) FIPS 180-4 and PSF (2023) Python AST, CSV, JSON support copying, verifying and tabulating the data, unverified — lead to check "FIPS 180-4 SHA-256" and "Python 3.12 ast csv json". No prior art known to me for this exact report combination.

## 12 · 2026-12-15 UTC · Independent recount and final suite

audit.log rc=0. 10305313 frame returns, 10197313 in 98 completed updates and 108000 in ZONE's last ten episodes without a recorded completed update. All 500 T2 scores, 42 windows, 151200 match rows and 302400 player observations reconciled. No stock differences from the r1 tools. T1 status in t1_training/a1/status.json, A1 t2_vs_random.json, t3_walkoffs.json, t4_report.json, t4_stocks_lost.csv and default.json written. New checkpoint hashes remain as logged.

TESTS now once using timeout 360s bash "$T/suite.sh" "$A/iteration4_a1" under the original environment. The shell script adds only the JUnit destination to the required pytest command and implements the two named exceptions. Full test command, time boundaries and suite exit preserved.

## 13 · 2026-12-15 UTC · TESTS and documents

Single full suite, 01:46:44Z–01:47:00Z, rc=1. Verbatim "9 failed, 204 passed, 46 warnings in 15.16s". All failures were "RuntimeError: Cannot open display: :99" in the same nine lead BASE cases. timeout 60s python3 name check in test_check.log and test_names.json compared lead/base_tests.txt to the JUnit names from baseline/, final/accepted/ and iteration4_a1/. Lead 126/126 and local 128/128 retained, 76/76 additional tests passed, 213/213 outcomes match r1. Neither named flake failed, no retries. New and archived tool ASTs agree with comments removed. timeout 10s sha256sum both plan documents, lead --check PASS in documents.sha256. Suite and active tools in tests.sha256 and tools.sha256.

Prior art. SFF PS5_PT receipt_audit.outcomes and parse (2026) use pytest JUnit XML and Python AST. A1 compares complete outcomes by name and separates active tool paths from archived original bytes. External references unverified — lead to check "pytest 9 junitxml", "PSF Python 3.12 ast tokenize" and "NIST FIPS 180-4 SHA-256".

## 14 · 2026-12-15 UTC · Integrity and final reporting

timeout 180s python3 checked all r1 delivery entries, r1 instrument manifest, A1 registration and pre-DEFAULT reporting tools. The original r1 delivery has 193 entries still in place and two original tools checked at their archived paths. The 211 distinct expected original hashes are in originals.sha256. See integrity.log. The r1 gameplay and 60 other original Python sources match. The body of evaluate_set is still byte-identical. All 122 provisioned inputs including 85 files under checkpoints match. The only two added .npz files are FLEX and RUSH. No runtime files in local/, only directories including the empty torchinductor_vader cache folder. timeout 150s sha256sum -c --quiet verified all original and A1 inputs, observations, tools and tests with this documented path mapping. No repair, deletion or retired file. No rerun of training.

Next verify report links, per-fighter per-seed table, timing, hashes and decisions against the saved receipts. Seal A1 delivery after the final ledger entry. The immutable r1 report remains the earlier stop record. The current report is a1/REPORT.md.

## 15 · 2026-12-15 UTC · Delivery

A1 REPORT.md written and checked. timeout 60s python3 verification (report_check.log) reconciled 67 links and line anchors, all 11 gate labels, r1 gate text, both new hashes, time projection and per-stream timing, exit, T2 table and decision, T3 coverage, T4 travel and 21 rows in Markdown and CSV against the JSON, all four mixed F5 ticks and suite messages. See prior art in 11 and 13. No repairs or further experiments.

Final seal and verification from worktree root. timeout 180s python3 to hash A1 outputs plus tools, invoked sources, both policy sets, orders, documents, original r1 manifest, game, P1 tests, fixed control, stopped training receipts and final suite. timeout 180s sha256sum -c --quiet artifacts/ps5/a1/DELIVERY.sha256 artifacts/ps5/a1/originals.sha256 artifacts/ps5/baseline/inputs.sha256, then timeout 10s sha256sum -c artifacts/ps5/lead/{plan,ruling}.sha256 and timeout 10s sha256sum docs/PLAN_PS5_WALK.md docs/PLAN_PS5_RULING_T3.md. The A1 manifest excludes itself. PS5_PT BLOCKED: three-hour training limit reached during ZONE. GRAB never started.
