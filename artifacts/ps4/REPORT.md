# PS4 BLOCKED: the unchanged PS1 dodge test conflicts with F2 and F4. The fixed-width probe also disagrees with ZONE's hurtbox.

2026-12-14 UTC · [Order PS4](../../orders/PS4_FLOOR.md) · [Immutable plan](../../docs/PLAN_PS4_FLOOR.md) · [Registration](REGISTRATION.md) · [Ledger](ITERATIONS.md)

**Working rule 6 STOP.** At the required start height, the untouched game and the edit both land ZONE one input before the shield press. The existing [PS1 effects test](../../tests/test_ps1.py#L234) requires an invincible dodge with an afterimage. Its input sequence gets that effect through an air dodge at BASE. Changing gameplay to supply that dodge would violate plan line 25 or lines 28–31. Retaining the test is required by line 38. The edit and new tests remain in the worktree. No existing test, policy, checkpoint, renderer, stage geometry, probe or plan was changed.

## Gate lines · BASE -> final

```text
F1 PASS | 0/16 -> 16/16 edge exits.
F2 PASS | 0/42 at y = 510 -> 42/42 at y = 510.
F3 RED | Lead probe 70,625/151,200 -> 136/151,200 unsupported. Actual hurtboxes 70,269/151,200 -> 0/151,200.
F4 RED | Pinned control reproduced 21/21 -> first difference at t* 9/21 by lead probe, 21/21 by actual hurtboxes.
F5 PASS | 49/49 -> 49/49 checkpoints played 600 ticks each. Walk-offs 2/14 -> 70/106 stock losses, no bar.
F6 NOT RUN | No BASE gate -> 0/3,600 frames recorded. STOP before capture.
TESTS RED | 96 passed, 9 failed -> 127 passed, 10 failed. Retained 95/96. New 32/32.
PLAN PASS | SHA-256 unchanged before and after, ae10840bfc3a4d7e71add53e33878c55bf542e33fe962e3d5b07c96ab38bb87b.
```

**Clip path** `artifacts/ps4/final/clip_match.mp4` was not created. [Display preflight](baseline/display.log) returned `xdpyinfo:  unable to open display ":2".` Rule 3 permits offscreen recording. The test STOP occurred before [capture](tools/clip.py), leaving F6, real X11 recording and David's look unmeasured.

## TESTS · Why the seat stopped

**Suite run.** [BASE log](baseline/tests.log), [final log](final/tests.log), [named comparison](final/test_names.json), [lead log](lead/base_tests.log). Both executions exited 1 with 46 warnings each. The same nine tests failed with `RuntimeError: Cannot open display: :99` in both. The additional failure was `tests/test_ps1.py::test_hit_flash_dodge_and_projectile_paths` at line 255. The assertion was unchanged. The final suite shows

```text
>           assert events == {'spark', 'flash', 'dodge', 'knockback', 'projectile'}
E           AssertionError: assert {'flash', 'kn...ile', 'spark'} == {'dodge', 'fl...ile', 'spark'}
E
E             Extra items in the right set:
E             'dodge'
```

**Paired execution of the original test.** [Observer](tools/ps1_diagnosis.py) invoked the original function on each arm. The source SHA-256 was `ec1d09c7da09303c244bd2b48217f521180027f0d63992af127a3a22efb38b04` throughout. Each [record](diagnosis/identity.log) includes the initial state and all 115 game steps with the rendered effects. The indices below are the test's zero-based `i`.

| Arm | After i = 62 | Shield at i = 63 | First dodge afterimage | Result |
|---|---|---|---|---|
| [Pinned y = 500](diagnosis/base.log) | FALLING at 539.9494280781435 | AIR_DODGE, lands that step | i = 65 | 5/5 effects |
| [Pinned y = 510](diagnosis/control.log) | LANDING at 510 | SHIELDING | None | 4/5 |
| [Final default](diagnosis/delivery.log) | LANDING at 510 | SHIELDING | None | 4/5 |

The [control](diagnosis/control.jsonl) and [delivery](diagnosis/delivery.jsonl) are byte-identical with [SHA-256](diagnosis/traces.sha256) `84ba4925f462c5b773058dd8a6572667181016e28c09aa9f7f85778d1d9998d1`. Neither has a single unsupported grounded observation. Both show spark, flash, knockback and projectile.

**Reasoning.** Both fighters must start at 510. The existing [input handling](../../game_engine.py#L1037) processes shield before physics. An airborne shield press can start an air dodge. The same press on the ground without a direction or down gives a shield. From 510, the existing contact zone is crossed at i = 62. There is no edge exit to change in this case. Preserving the existing input stream and F4 fixes the event sequence. Giving this test a different landing or dodge rule, or restoring the 500 start, breaks the plan. A decision for the lead would be to retime the fixture's shield press to i = 62 while retaining every assertion. That change is untested and was not applied.

## F1 and F2 · Ground and spawn

**Source and scripted gameplay.** The original [engine](baseline/pin_58d6505/game_engine.py#L1754) only applies gravity to airborne fighters. Its landing check returns for zero vertical velocity. Nothing tested for support after a grounded horizontal step. The [focused diff](final/gameplay.diff) shows the gameplay changes independently of house formatting. [Platform contact](../../game_engine.py#L312) uses the existing inclusive horizontal interval and top minus FOOT_OFFSET. [Collision](../../game_engine.py#L1572) reevaluates support after movement. Loss clears grounded. Idle, walking, running and landing enter FALLING. Active moves keep their state and clock. The next tick uses ordinary gravity. [Initial placement](../../game_engine.py#L715) uses the main standing height on both existing stages. The original airborne KO spawn remains at 500. Seed 20261231 loses a stock on row 234 before either cutoff, so altering the shared respawn point would break F4.

**F1.** [Edge script](tools/edges.py), [BASE samples](baseline/f1_edges.json), [final samples](final/f1_edges.json), [count lines](final/edges.log). RUSH walks toward each edge. The move arm starts a forward tilt on step 8. Both cases reach exact last contact on step 12 and first separation on 13. BASE stayed grounded at unchanged y through step 90 in every case. On delivery eight walking exits enter FALLING and eight continue the active tilt. The 12 soft-platform exits land on lower platforms on step 36. Four main exits reach the blast zone on step 51. The observer captures the blast position before respawn. No support snap or new down-input mechanic was added.

**F2.** [BASE starts](baseline/f2_starts.json) and [final starts](final/f2_starts.json) are unforced, sampled at tick 0 before any inputs. Both fighters stand at x = 480 and 800 over the main platform in all 21 matches. All 42 initially hovered at y = 500. All 42 now stand at 550 − 40 = 510. The [new tests](../../tests/test_ps4.py) cover both stages, exact and partial contact on all character widths, attacks, dodge, specials, lower landing, blast respawn, soft-platform behavior and jumping. [32 passed](implementation/tests_ps4_extended.log).

## F3 and F4 · Measurement disagreement

**End-to-end game traces.** RUSH versus ZONE, Battlefield, char_variety/rush_policy.npz and zone_policy.npz under checkpoints. The shared [driver](tools/match.py) seeded the PS3 sampler for each of the 21 seeds. Every ordinary match contains 3,600 step calls and 7,200 fighter observations, including hit freeze. Tick 0 is separate. Trace field `tick` runs from 1 to 3,600. Subtract one for the lead probe's row index. Files are keyed by seed in [BASE traces](baseline/traces/), [BASE support](baseline/support/), [final traces](final/traces/) and [final support](final/support/). [BASE hashes](baseline/runs.json) and [final hashes](final/runs.json) bind sources, seeds, actions, rematches and row streams. BASE seed 20261213 was [byte-identical](baseline/ps3_reproduction.log) to both PS3 recordings.

**F3.** [Original probe](lead/f3_probe.py#L12), [reader](tools/readings.py), [BASE](baseline/f3_support.json), [final](final/f3_support.json). The reader uses standing-height error less than one pixel and inclusive horizontal overlap at that height. The lead probe fixes both half-widths at 22.5 px. The engine uses each fighter's hurtbox. RUSH is 45 px wide and ZONE is 50 px wide, per [character stats](../../characters.py#L54) and every saved row. The unmodified probe reproduced the fixed-width reading on [all BASE seeds](baseline/lead_all.log) and [all final seeds](final/lead_all.log). Seed 20261213 at BASE exactly matched P1 830 edge ticks in 15 episodes plus 539 off height, P2 326 in 5 plus 70. On delivery the same probe counted 0 for P1 and 6 for P2, all six in the disputed width.

| Rule and run | Past edge | Off height | Total flags |
|---|---:|---:|---:|
| Lead probe BASE | 39,713 | 30,912 | 70,625 |
| Actual hurtboxes BASE | 39,357 | 30,912 | 70,269 |
| Lead probe final | 136 | 0 | 136 |
| Actual hurtboxes final | 0 | 0 | 0 |

All 136 [disagreements](diagnosis/summary.log) are grounded ZONE observations with real contact, 31 on main, 17 on left, 78 on right, 10 on top. Each appears in `seeds[].differences` in [final/f3_support.json](final/f3_support.json). At seed 20261213 tick 152, x = 1062.5657858982554. The right edge is 1040. Real left is 1037.5657858982554, probe left is 1040.0657858982554. Real left is still 1039.9457858982555 on tick 153 and first clears the edge on 154. Releasing at 152 would disagree with the landing overlap specified on lines 21–22 and change play before the actual loss of support on lines 28–31. The lead can resolve the measurement by using each saved hurtbox's offset and width. No fixed-width override was added to gameplay.

**F4.** The [pin](baseline/pin_58d6505/) contains both game modules used for the matches. [Pre-edit control](baseline/control/runs.json) and [post-edit rerun](reference/runs.json) use the pinned imports with initial y = 510.0. [All 75,600 rows reproduced](reference/reproduction.log). The final default starts are byte-identical to the forced starts. The [comparer](tools/prefix.py) hashes every sorted compact JSON row with SHA-256, no key masked. The PS3 schema omits the static attack lookup cache before serialization. The [writer](tools/trace_writer.py) contains no run IDs or wall clock. The only timer matched by L09 is the game's timer in ticks. [BASE](baseline/trace_clock.log) and [final](final/trace_clock.log) are identical.

```text
grep -n -E 'elapsed|seconds|time|_us|_ms' artifacts/ps4/tools/trace_writer.py
26:              'combos': s.combo_counts, 'time_remaining': s.time_remaining}
```

[Prefix evidence](final/f4_prefix.json) and [count lines](final/prefix.log) show 6,963 identical rows before first real separation in aggregate. All 21 seeds have a cutoff. Each first difference is solely one fighter's grounded field, eight RUSH and thirteen ZONE. The fixed-width cutoff is one tick early on nine seeds and two ticks early on three. The table uses the writer's one-based tick field.

| Seed | Final probe flags | Probe t* | Actual t* | First difference | Equal prefix rows |
|---:|---:|---:|---:|---:|---:|
| 20261213 | 6 | 152 | 154 | 154 | 153 |
| 20261214 | 6 | 222 | 222 | 222 | 221 |
| 20261215 | 3 | 212 | 212 | 212 | 211 |
| 20261216 | 19 | 226 | 227 | 227 | 226 |
| 20261217 | 8 | 542 | 542 | 542 | 541 |
| 20261218 | 1 | 496 | 496 | 496 | 495 |
| 20261219 | 3 | 234 | 234 | 234 | 233 |
| 20261220 | 7 | 338 | 338 | 338 | 337 |
| 20261221 | 6 | 274 | 275 | 275 | 274 |
| 20261222 | 11 | 495 | 496 | 496 | 495 |
| 20261223 | 6 | 311 | 312 | 312 | 311 |
| 20261224 | 1 | 263 | 264 | 264 | 263 |
| 20261225 | 1 | 453 | 454 | 454 | 453 |
| 20261226 | 3 | 709 | 709 | 709 | 708 |
| 20261227 | 7 | 167 | 167 | 167 | 166 |
| 20261228 | 7 | 183 | 183 | 183 | 182 |
| 20261229 | 10 | 245 | 246 | 246 | 245 |
| 20261230 | 9 | 343 | 345 | 345 | 344 |
| 20261231 | 7 | 520 | 522 | 522 | 521 |
| 20261232 | 6 | 171 | 172 | 172 | 171 |
| 20261233 | 9 | 413 | 414 | 414 | 413 |

### L41 replays

[Replay log](final/mutants.log), [F3 record](final/mutants/f3.json), [F4 record](final/mutants/f4.json). Both replays preceded final F3/F4 readings. Each changed only one field at tick 1. The remaining 3,599 rows were byte-identical to the source in each case. F3 moved grounded P1 from x = 484 to 1070, 30 px past the right edge. Every seed had at least one disputed ZONE observation, so the reader used the first seed. Actual hurtboxes counted one. The fixed-width count went from six to seven and missed the absolute target of one. The dual assertion exited 1. F4 advanced only the first row's frame counter by one. Both comparisons rejected the early divergence.

```text
L41 F3 probe seed 20261213 misses 7 of 7200 first 1
L41 F3 hurtbox seed 20261213 misses 1 of 7200 first 1
L41 F4 probe seed 20261213 pass 0 of 1 first diff 1 t* 152
L41 F4 hurtbox seed 20261213 pass 0 of 1 first diff 1 t* 154
```

## F5 · Walk-offs

**Checkpoint play.** [BASE](baseline/checkpoints.json) and [final](final/checkpoints.json) contain 49 paths with identical input hashes. Both actors loaded each archive and played 600 steps on Battlefield, 29,400 steps per arm, with CPU NumPy inference. The reader checks the eight stored tensors, metadata digest, endianness and finite values. [Final count audit](final/count_audit.log).

**Seeded matches.** [BASE losses](baseline/f5_walkoffs.json), [final losses](final/f5_walkoffs.json), [BASE recount](baseline/loss_check.json), [final recount](final/loss_check.json). A walk-off here is a stock decrement with no increase in that fighter's damage percent in the preceding 180 ticks, excluding the loss tick and bounded by the start of the match. A rematch starts a fresh history. This proxy does not establish the cause of a particular KO. An independent scan of damage ticks in every window confirmed all 14 BASE and 106 final classifications. RUSH went from 2 to 42 qualifying losses, ZONE from 0 to 28. The PS3 driver restarted completed matches 0 times at BASE and 19 times after the edit, including after ticks 1165, 2036 and 3236 for seed 20261213. The policy code and checkpoint weights are unchanged.

| Seed | BASE walk-offs | Final walk-offs |
|---:|---:|---:|
| 20261213 | 1 | 6 |
| 20261214 | 0 | 5 |
| 20261215 | 0 | 2 |
| 20261216 | 0 | 4 |
| 20261217 | 1 | 2 |
| 20261218 | 0 | 3 |
| 20261219 | 0 | 4 |
| 20261220 | 0 | 3 |
| 20261221 | 0 | 2 |
| 20261222 | 0 | 2 |
| 20261223 | 0 | 3 |
| 20261224 | 0 | 3 |
| 20261225 | 0 | 2 |
| 20261226 | 0 | 2 |
| 20261227 | 0 | 4 |
| 20261228 | 0 | 6 |
| 20261229 | 0 | 3 |
| 20261230 | 0 | 2 |
| 20261231 | 0 | 3 |
| 20261232 | 0 | 7 |
| 20261233 | 0 | 2 |
| **Total** | **2** | **70** |

## Evidence integrity and scope

[Registration hashes](registration.sha256) include the order, plan, lead receipts and seat registration. [BASE manifest](BASELINE.sha256) sealed 123 files before editing the game. The [recorder and reader hashes](baseline/harness.sha256) still match. The later [diagnostic](tools/ps1_diagnosis.py) observes only the existing PS1 test. The same 119 provisioned inputs were [verified before](baseline/inputs.log) and [after](final/inputs.log). [Only game_engine.py differed](diagnosis/identity.log) in the 63 PS3 sources and assets. Added [tests/test_ps4.py](../../tests/test_ps4.py). The house lean pass removed 362 comments with identical parse and reduced 12 multiline docstrings to their first lines with normalized parse parity. See [lean check](implementation/lean.log), [final check](final/source.log), [changed file hashes](final/sources.sha256) and [plan receipt](final/plan.sha256).

The [ledger](ITERATIONS.md) records the commands and environment. Pytest used the requested includes, excluded test_quick_effects.py and added JUnit output to compare individual test outcomes. Each file in baseline/traces and final/traces is a real match run, independent of rendering. The simulation evidence covers the specified seeds, roster, stage and duration. No claim is made for other AI matches, visual quality or X11 behavior. No git operations, deletions, subagents, network or GPU use.

## Deviations

* No harness repairs, missing logs or wrong working directories. Evidence directories were fresh. The strict replay, dual F3, dual F4 and retention checks exited 1. Their original logs remain in place. The named test audit stopped at retention. Its existing checkpoint and loss recount functions were run separately on the saved data, logged in [count_audit.log](final/count_audit.log).
* The original lead reader uses one width for both fighters. The actual-width column is supplementary evidence. No thresholds or gates were changed. The literal result and L41 count remain RED.
* **Not claimed fixed.** The unchanged PS1 dodge fixture, the nine prior display failures and the fixed-width disagreements remain open. Rule 6 stopped gameplay work at the confirmed PS1 conflict. The [clip tool](tools/clip.py) was prepared but never run. There is no clip or visual acceptance. The display preflight failed before this STOP.
* All intermediate observations remain in [implementation](implementation/) and [diagnosis](diagnosis/). Local settings and temporary directories under local/ were isolated from other projects. No retired files.

## CHANGELOG.md entry

- 2026-12-14 | PS4 | Place fighters on the main platform at match start and clear grounded on the first tick their hurtbox loses support. Ground movement enters FALLING and active moves continue under existing gravity. Keep airborne KO respawns unchanged. Required by PLAN_PS4_FLOOR.md lines 21–31. Commit pending lead review, blocked.

## Prior art

* SFF game_engine.py, PS1 effects test, PS3 stagekit, match, trace_writer, capture and PS4 plan and lead probe (2026) supply landing geometry, fighter states, scripted inputs, seeded NumPy actor, trace schema, display transport and the measurement rules. PS4 shares contact across landing, support and start, records two span readings, checks the edge and window histories, and compares the original PS1 case at both heights.
* Christer Ericson, Real-Time Collision Detection (2005) for axis-aligned interval overlap. William McKeeman, Differential Testing for Software (1998) for paired executions. DeMillo, Lipton and Sayward (1978) for mutation testing. PS4 uses the registered prefix cutoff and two one-field replay changes. NIST FIPS 180-4 (2015) supplies SHA-256.
* Paszke et al. (2019), PyTorch archive storage, and Harris et al. (2020), NumPy array operations, underpin the existing PS3 policy loader. Python Software Foundation (2023) ast, tokenize and difflib and pytest project (2024) parametrization and JUnit XML supply the source and outcome checks. MIT X11 (1987), Bellard et al. FFmpeg (2000) and ITU-T H.264 (2003) inform the prepared capture path.
* No prior art known to me for this exact case matrix and combined diagnostic. External citations unverified — lead to check “Ericson AABB interval overlap”, “McKeeman Differential Testing for Software”, “Hints on Test Data Selection mutation testing”, “FIPS 180-4 SHA-256”, “PyTorch ZIP serialization state_dict”, “Harris NumPy array programming”, “Python 3.12 ast.dump tokenize difflib”, “pytest junitxml parametrization”, “Xlib XCopyArea XPutImage XGetImage” and “FFmpeg rawvideo libx264 ffprobe count_frames”.
