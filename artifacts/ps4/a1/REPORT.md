# PS4 DONE

**All A1 gates pass.** Across 21 seeded matches the game recorded zero unsupported grounded fighter-ticks. The first change in every matched-height comparison was one fighter losing grounded status exactly when its hurtbox cleared the platform. The PS1 retiming changed one byte. Both original assertions and every other test remain intact.

[Match clip](clip_match.mp4) · [A1 order](../../../orders/PS4_A1.md) · [Floor order](../../../orders/PS4_FLOOR.md) · [Immutable plan](../../../docs/PLAN_PS4_FLOOR.md) · [Registration](REGISTRATION.md) · [Ledger](../ITERATIONS.md) · [Round-one report](../REPORT.md)

**Clip path** `artifacts/ps4/a1/clip_match.mp4`

**For review.** ZONE loses support on tick 154 at 2.55 s and is below the right edge by tick 199 at 3.30 s. The walk-off count rose from 2 to 70. AI changes are outside PS4. The capture used the authorized offscreen path. The lead re-records on `:2` and David judges the look.

## Gate lines · BASE -> final

```text
F1 PASS | 0/16 -> 16/16 edge exits.
F2 PASS | 0/42 -> 42/42 grounded starts at y = 510.
F3 PASS | 39,357 past an edge + 30,912 off height -> 0 + 0. Unsupported fighter-ticks 70,269/151,200 -> 0/151,200.
F4 PASS | 21/21 pinned controls reproduced -> 21/21 first differences at t*. All 6,963 earlier rows identical.
F5 PASS | 49/49 -> 49/49 checkpoints played 600 ticks each. Walk-offs 2/14 -> 70/106 stock losses, no bar.
F6 PASS (offscreen) | No BASE gate -> 3,600/3,600 frames, seed 20261213, 60 s, 1280x720, 60 FPS.
TESTS PASS | 96 passed, 9 failed -> 128 passed, 9 failed. Retained 96/96, added 32/32. Same nine :99 failures.
PLAN PASS | SHA-256 ae10840bfc3a4d7e71add53e33878c55bf542e33fe962e3d5b07c96ab38bb87b -> ae10840bfc3a4d7e71add53e33878c55bf542e33fe962e3d5b07c96ab38bb87b.
```

## A1.2 · Start-height test

**Paired unit tests, before the edit.** The [original test](test_ps1.before) has SHA-256 `ec1d09c7da09303c244bd2b48217f521180027f0d63992af127a3a22efb38b04`. The [pytest runner](../tools/a1_case.py) used the [58d6505 pin](../baseline/pin_58d6505/) with only the two initial y positions set to 510.0 after construction, then the final game with its native start. The [control](a/control.pytest.log) and [final](a/delivery.pytest.log) each exited 1 at the same original assertion.

```text
>           assert events == {'spark', 'flash', 'dodge', 'knockback', 'projectile'}
E           AssertionError: assert {'flash', 'kn...ile', 'spark'} == {'dodge', 'fl...ile', 'spark'}
E             
E             Extra items in the right set:
E             'dodge'
E             Use -v to get more diff

tests/test_ps1.py:255: AssertionError
```

The [observer](../tools/ps1_diagnosis.py) recorded the unchanged case separately. [Pinned](a/control.json) and [native](a/delivery.json) both started at 510.0. All [116 rows](a/traces.sha256) match byte for byte, including the initial state. The [pin trace](a/control.jsonl) and [delivery trace](a/delivery.jsonl) have SHA-256 `84ba4925f462c5b773058dd8a6572667181016e28c09aa9f7f85778d1d9998d1`. On both arms ZONE was airborne after zero-based input 61, landed at 62 and shielded at 63. The [original 500 start](../diagnosis/base.log) was still airborne entering 63. The [premise check](a/premise.log) therefore authorized A1.2. No landing, attack, dodge or renderer code was adjusted.

**Final unit test.** The [retimed case](../../../tests/test_ps1.py#L234) passed [1/1](b/pytest.log). The [render observations](b/observation.log) and [115 samples](b/observation.json) show AIR_DODGE at 62, an afterimage with 16 invincibility frames at 64, all five events and 7.5 damage. The [byte check](assertions.log) includes both complete assertion lines 255 and 256 with their indentation and newlines. No mask. The [diff](test_ps1.diff) changes only the first shield input.

```diff
--- a/tests/test_ps1.py
+++ b/tests/test_ps1.py
@@ -239,7 +239,7 @@
         events = set()
         for i in range(115):
             p1.input = InputState(right=i < 40, attack=i in (41, 69), jump=i == 88)
-            p2.input = InputState(left=i < 40, special=i == 92, shield=63 <= i <= 83)
+            p2.input = InputState(left=i < 40, special=i == 92, shield=62 <= i <= 83)
             game.game_loop.step()
             game._on_render(state)
             if any(effect.effect_type == EffectType.HIT_SPARK for effect in r.effects):
```

**Full suite.** [Lead BASE](../lead/base_tests.log), [seat BASE](../baseline/tests.log), [exact A1 command](tests_exact.log), [A1 with XML output](tests.log), [JUnit](tests.xml), [named outcomes](test_names.json), [comparison](test_audit.log). Both A1 executions returned 1 with 46 warnings. The 105 original names have exactly their BASE outcomes. All [32 additions](../../../tests/test_ps4.py) pass. The display failures remain open.

```text
DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests test_characters.py test_effects_comprehensive.py test_visual_effects.py
test_effects_comprehensive.py::test_projectile_rendering RuntimeError: Cannot open display: :99
test_effects_comprehensive.py::test_hit_effects RuntimeError: Cannot open display: :99
test_effects_comprehensive.py::test_shield_visualization RuntimeError: Cannot open display: :99
test_effects_comprehensive.py::test_dodge_afterimages RuntimeError: Cannot open display: :99
test_effects_comprehensive.py::test_counter_reflector RuntimeError: Cannot open display: :99
test_effects_comprehensive.py::test_super_armor RuntimeError: Cannot open display: :99
test_effects_comprehensive.py::test_knockback_trails RuntimeError: Cannot open display: :99
test_effects_comprehensive.py::test_landing_dust RuntimeError: Cannot open display: :99
test_visual_effects.py::test_visual_effects RuntimeError: Cannot open display: :99
```

## F1 and F2 · Round-one game retained

**Source and scripted gameplay.** The [gameplay diff](../final/gameplay.diff), [contact test](../../../game_engine.py#L312), [initial placement](../../../game_engine.py#L722) and [support after movement](../../../game_engine.py#L1572) are unchanged since round one. The [A1 source comparison](source_hashes.diff) covers 61 Python files in the root and tests directory. Only the PS1 timing byte changed. [Continuity checks](continuity.log) reread the recorded F1, F2 and F5 results under A1.4.

* F1 [BASE samples](../baseline/f1_edges.json) and [final samples](../final/f1_edges.json) cover both edges of four platforms, walking and mid-tilt. On [BASE](../baseline/edges.log) all 16 fighters remained grounded through step 90. On [final](../final/edges.log) all reached last contact on 12 and lost support on 13. Eight entered FALLING, eight continued FORWARD_TILT. Twelve soft-platform cases landed lower on step 36. Four main-platform cases reached the blast zone on step 51.
* F2 [BASE](../baseline/f2_starts.json) and [final](../final/f2_starts.json) show the 42 unforced tick-zero positions at x = 480 and 800. The grounded y changed from 500 to 550 − 40 = 510. The airborne KO respawn stays at 500.

## F3 · Per-fighter support

**End-to-end traces.** The [A1 driver](../tools/a1_probe.py) ran `python3 artifacts/ps4/lead/f3_probe_v2.py <trace>` on each of the 21 [BASE](../baseline/traces/) and 21 [final](../final/traces/) files. The [unmodified lead file](../lead/f3_probe_v2.py), SHA-256 `7b1ea57a71f0b97fb7fb524316286bae1f6816e2b92e71a613675bee89734477`, uses each row's offset and width, inclusive overlap and absolute standing-height error below 1 px. [RUSH and ZONE](../lead/hurtbox_widths.txt) have offsets −22.5 and −25 and widths 45 and 50. The [row reader](../tools/readings.py) checked both identities and widths on every ordinary and reference row. The [five-row hand output](hand_v2.txt) and [BASE clip seed](probe_v2/baseline/20261213.txt) match the lead receipts exactly.

[Per-trace stdout](probe_v2/) · [BASE log](baseline_probe_v2.log) · [Final log](final_probe_v2.log) · [Counts](f3_support.json). Each arm contains 21 × 3,600 RUSH vs ZONE steps on Battlefield. The [BASE](../baseline/runs.json) and [final](../final/runs.json) recordings use the PS3 driver setup with the char_variety policies. The logs below preserve the probe's zero-based indices. Rows in the trace have a one-based tick field.

| Arm | Fighter | Past edge | Episodes | Off height | Unsupported |
|---|---|---:|---:|---:|---:|
| BASE | 0 RUSH | 19,873 | 249 | 17,748 | 37,621 |
| BASE | 1 ZONE | 19,484 | 176 | 13,164 | 32,648 |
| Final | 0 RUSH | 0 | 0 | 0 | 0 |
| Final | 1 ZONE | 0 | 0 | 0 | 0 |

**Measurement ruling.** Round one's fixed 45 px width produced 136 final flags, all on ZONE, and only 9/21 prefix passes. The previous [disagreements](../final/f3_support.json) and [prefix results](../final/f4_prefix.json) remain available. The amended probe agrees with all 42 original per-hurtbox readings. The game sources and traces were held fixed.

### L41 replays

**Replay tests.** Before final readings, checked [both mutations](mutants.log) against the recorded final trace. At tick 1 the [F3 copy](../final/mutants/f3.jsonl) moves grounded P1 from 484 to 1070, 30 px past the right edge. The [F4 copy](../final/mutants/f4.jsonl) changes only frame 1 to 2. The other 3,599 rows match byte for byte in each. [F3 evidence](mutants/f3.json) and [F4 evidence](mutants/f4.json) preserve the expected rejection.

```text
fighter 0: grounded past an edge 1 ticks in 1 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
L41 F3 probe v2 seed 20261213 misses 1 of 7200
L41 F4 probe v2 seed 20261213 pass 0 of 1 first diff 1 t* 154
```

## F4 · Matched-height comparison

**End-to-end differential test.** The [post-edit pin run](../reference/runs.json) and [pre-edit control](../baseline/control/runs.json) reproduced [all 75,600 rows](../reference/reproduction.log). The 42 forced starts at 510.0 matched the unforced delivery starts byte for byte. The [v2 control run](reference_probe_v2.log) counted 24,161 edge ticks for RUSH and 19,698 for ZONE, zero height misses. These matched-height files serve F4 only.

The full probe prints counts. The driver located the first unsupported row using the reference hurtboxes and ran v2 twice, once on the rows preceding that tick and once with the tick included. Both runs read the original bytes through standard input. For each seed, the [prefix outputs](probe_v2/cutoffs/) show zero misses through t*−1 and exactly one through t*. Every seed had a cutoff. The [comparer](../tools/prefix.py) hashes sorted compact JSON for each whole row with SHA-256, masking no keys. [Details](f4_prefix.json), [run](prefix.log), [raw byte check](prefix_audit.log). The first change was solely `grounded` from true to false in all 21 cases, 8 RUSH and 13 ZONE.

L09 [trace writer](../tools/trace_writer.py), [grep output](trace_clock.log), [null pair](../lead/null_pair.sha256), [verification](identity.log). The only timer is the game counter in ticks. The PS3 null pair has identical SHA-256.

```text
grep -n -E 'elapsed|seconds|time|_us|_ms' artifacts/ps4/tools/trace_writer.py
26:              'combos': s.combo_counts, 'time_remaining': s.time_remaining}
```

| Seed | Equal prefix rows | v2 t* | First difference | Fighter |
|---:|---:|---:|---:|---|
| 20261213 | 153 | 154 | 154 | ZONE |
| 20261214 | 221 | 222 | 222 | RUSH |
| 20261215 | 211 | 212 | 212 | RUSH |
| 20261216 | 226 | 227 | 227 | ZONE |
| 20261217 | 541 | 542 | 542 | RUSH |
| 20261218 | 495 | 496 | 496 | RUSH |
| 20261219 | 233 | 234 | 234 | RUSH |
| 20261220 | 337 | 338 | 338 | ZONE |
| 20261221 | 274 | 275 | 275 | ZONE |
| 20261222 | 495 | 496 | 496 | ZONE |
| 20261223 | 311 | 312 | 312 | ZONE |
| 20261224 | 263 | 264 | 264 | ZONE |
| 20261225 | 453 | 454 | 454 | ZONE |
| 20261226 | 708 | 709 | 709 | RUSH |
| 20261227 | 166 | 167 | 167 | RUSH |
| 20261228 | 182 | 183 | 183 | RUSH |
| 20261229 | 245 | 246 | 246 | ZONE |
| 20261230 | 344 | 345 | 345 | ZONE |
| 20261231 | 521 | 522 | 522 | ZONE |
| 20261232 | 171 | 172 | 172 | ZONE |
| 20261233 | 413 | 414 | 414 | ZONE |

## F5 · Walk-offs

**Checkpoint play and stock histories.** The unchanged [BASE](../baseline/checkpoints.json) and [final](../final/checkpoints.json) records cover the same 49 archive hashes. Each played 600 steps per arm, 29,400 per arm in total. [Continuity checks](continuity.log) verified the archives and recomputed the classifications from the actual traces. A qualifying stock loss has no increase in that fighter's damage percent in the preceding 180 ticks, clipped at match start and excluding the loss tick. Each rematch resets history. This proxy does not assign a cause to each loss.

[BASE events](../baseline/f5_walkoffs.json) · [Final events](../final/f5_walkoffs.json) · [BASE windows](../baseline/loss_check.json) · [Final windows](../final/loss_check.json) · [A1 recount](f5_walkoffs.json). RUSH went from 2 to 42 qualifying losses and ZONE from 0 to 28. The driver recorded 0 rematches at BASE and 19 on final. The AI and policies were held fixed. There is no walk-off threshold.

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

## F6 · Recorded match

**Game capture and media verification.** The [display preflight](display.log) returned `xdpyinfo:  unable to open display ":2".` The [PS4 recorder](../tools/clip.py) also tried XOpenDisplay on `:2`, then used CPU arrays for the offscreen front and back buffers under working rule 3. The [encoder log](clip.log) records `Display offscreen`. The game's startup banner still prints the requested `:2` name.

The [clip](clip_match.mp4) uses the default rig on Battlefield with seed 20261213. For every present the recorder checked frame and freeze counters, positions, velocities, states, grounded flags, stocks and damage against the recorded final simulation. The [capture receipt](clip.json) matches the [final action digest](../final/runs.json) and rematches after ticks 1165, 2036 and 3236. [FFprobe](ffprobe.json) decoded all 3,600 frames. [Timestamp data](frame_timing.json) and [audit](clip_audit.log) give 3,600 presentation times at i/60 s for i = 0 through 3599, each lasting exactly 1/60 s. The 60-second encode does not measure wall-clock performance.

* [Tick 154, 2.55 s](frames/sample_01.png) shows ZONE at the first recorded loss of support. ZONE remains in its active attack, y = 510.0. The next trace row has y = 510.6.
* [Tick 199, 3.30 s](frames/sample_02.png) shows ZONE below the platform after an air jump. The [trace](../final/traces/20261213.jsonl) shows a jump input and JUMPING at tick 162, then y = 582.2 at tick 199.
* [MP4 SHA-256](clip.sha256) `58ca1249fab3db63783ba9a020400845e3b00f8c6321a5d03a0bb861dc8aaa18`.

## Evidence and limits

* [A1 registration hashes](registration.sha256), [continuation tools](continuation_tools.sha256), [BASE seal](../BASELINE.sha256), [pre-edit delivery check](round1_check.log), [input hashes checked](inputs.log), [PLAN](plan.sha256). The plan, orders, original probe, corrected probe, engine, policies and checkpoints retain their supplied hashes. A1 used new evidence paths. The prior registration, plan and reports remain in place.
* All 273 original delivery entries matched before the continuation. Two entries in the prior manifest describe the pre-A1 fixture and the shorter ledger. [The original fixture](test_ps1.before) and [original ledger](round1_ledger.md) preserve both files byte for byte. The other 271 entries still match at their original paths. The live ledger has only been appended. The only source change outside artifacts in this continuation is the single input digit in the authorized test.
* The A1 run is limited to the specified tests, 21 seeded match pairs, matched-height references, checkpoint plays and a single clip. The pin is excluded from suite retention. No inference about arbitrary matches, other policies or visual acceptance follows. The [environment](env.sh) uses CPU only, no network and isolated worktree-local settings.

## Deviations

* No harness repairs, missing logs, wrong working directories, deletions or file retirements. The prior round-one STOP and its RED results remain recorded. A1 changes the measurement rule and permits the retimed fixture after the paired failure. The two expected A1.2(a) failures and the nine inherited failures are preserved.
* **Not claimed fixed.** The nine `:99` display errors remain. Direct X11 capture on `:2` was unavailable. F6 meets the offscreen allowance. The lead owns the X11 re-recording and David owns visual review.
* No AI changes, retraining, tuning of walk-offs or changes to other excluded mechanics. No git commands, subagents, GPU or network. The isolated local/ directories and the two decoded frame samples remain with the evidence.

## CHANGELOG.md entry

- 2026-12-14 | PS4 + A1 | Start fighters on the main platform at y = 510 and clear grounded on the first tick their hurtbox loses support. Ground movement enters FALLING and active moves continue under existing gravity. Keep airborne KO respawns unchanged. Move the PS1 shield press from input 63 to 62 with both assertions intact. Required by PLAN_PS4_FLOOR.md lines 21–31 and PS4_A1.md A1.2. Commit pending lead review.

## Prior art

* SFF (2026) supplies the original landing geometry, PS1 effects fixture, PS3 seeded driver and PS4 trace writer, prefix comparer, recorder and lead probe v2. PS4 shares landing contact with support and initial placement. A1 uses the last airborne input from the 510 control and checks the first unsupported row with adjacent raw reference prefixes. No prior art known to me for this exact replay pair.
* Christer Ericson, Real-Time Collision Detection (2005), supplies the interval overlap technique. William McKeeman, Differential Testing for Software (1998), informs the paired executions. DeMillo, Lipton and Sayward (1978) inform replay mutation testing. NIST FIPS 180-4 (2015) supplies SHA-256. PS4 specifies the exact edge matrix, damage window and replay changes.
* Paszke et al. (2019) PyTorch storage and Harris et al. (2020) NumPy operations underlie the existing CPU policy loader. Python Software Foundation (2023) Python 3.12 and the pytest project (2024) supply source spans, return observations, exact fractions and named results. A1 verifies the two assertion lines, effect timing and presentation timestamps.
* MIT X11 (1987), Bellard et al. FFmpeg (2000) and ITU-T H.264 (2003) supply the display interface, encoder and format. A1 uses the existing offscreen transport and verifies the game-to-clip correspondence.
* External citations unverified — lead to check “Ericson AABB interval overlap”, “McKeeman Differential Testing for Software”, “Hints on Test Data Selection mutation testing”, “FIPS 180-4 SHA-256”, “PyTorch ZIP serialization state_dict”, “Harris NumPy array programming”, “Python 3.12 ast sys.setprofile fractions”, “pytest junitxml”, “Xlib XPutImage XCopyArea”, “FFmpeg rawvideo libx264” and “ffprobe best_effort_timestamp time_base”.

## Probe v2 lines · BASE

```text
20261213
fighter 0: grounded past an edge 830 ticks in 15 episodes; grounded off standing height 539 ticks (ticks 0-538)
fighter 1: grounded past an edge 316 ticks in 5 episodes; grounded off standing height 70 ticks (ticks 0-69)
ticks 3600
20261214
fighter 0: grounded past an edge 776 ticks in 10 episodes; grounded off standing height 55 ticks (ticks 0-54)
fighter 1: grounded past an edge 432 ticks in 5 episodes; grounded off standing height 418 ticks (ticks 0-417)
ticks 3600
20261215
fighter 0: grounded past an edge 803 ticks in 13 episodes; grounded off standing height 115 ticks (ticks 0-114)
fighter 1: grounded past an edge 1300 ticks in 9 episodes; grounded off standing height 98 ticks (ticks 0-97)
ticks 3600
20261216
fighter 0: grounded past an edge 815 ticks in 15 episodes; grounded off standing height 356 ticks (ticks 0-355)
fighter 1: grounded past an edge 1816 ticks in 18 episodes; grounded off standing height 79 ticks (ticks 0-78)
ticks 3600
20261217
fighter 0: grounded past an edge 1165 ticks in 17 episodes; grounded off standing height 290 ticks (ticks 0-289)
fighter 1: grounded past an edge 221 ticks in 5 episodes; grounded off standing height 748 ticks (ticks 0-747)
ticks 3600
20261218
fighter 0: grounded past an edge 1127 ticks in 10 episodes; grounded off standing height 89 ticks (ticks 0-88)
fighter 1: grounded past an edge 38 ticks in 1 episodes; grounded off standing height 350 ticks (ticks 0-349)
ticks 3600
20261219
fighter 0: grounded past an edge 1606 ticks in 12 episodes; grounded off standing height 89 ticks (ticks 0-88)
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 3237 ticks (ticks 0-3236)
ticks 3600
20261220
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 3600 ticks (ticks 0-3599)
fighter 1: grounded past an edge 1679 ticks in 13 episodes; grounded off standing height 220 ticks (ticks 0-219)
ticks 3600
20261221
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 3600 ticks (ticks 0-3599)
fighter 1: grounded past an edge 1597 ticks in 18 episodes; grounded off standing height 166 ticks (ticks 0-165)
ticks 3600
20261222
fighter 0: grounded past an edge 644 ticks in 15 episodes; grounded off standing height 1719 ticks (ticks 0-1718)
fighter 1: grounded past an edge 814 ticks in 8 episodes; grounded off standing height 267 ticks (ticks 0-266)
ticks 3600
20261223
fighter 0: grounded past an edge 1442 ticks in 19 episodes; grounded off standing height 1274 ticks (ticks 0-1273)
fighter 1: grounded past an edge 1574 ticks in 14 episodes; grounded off standing height 151 ticks (ticks 0-150)
ticks 3600
20261224
fighter 0: grounded past an edge 1744 ticks in 23 episodes; grounded off standing height 93 ticks (ticks 0-92)
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 3600 ticks (ticks 0-3599)
ticks 3600
20261225
fighter 0: grounded past an edge 1694 ticks in 20 episodes; grounded off standing height 516 ticks (ticks 0-515)
fighter 1: grounded past an edge 1149 ticks in 5 episodes; grounded off standing height 47 ticks (ticks 0-46)
ticks 3600
20261226
fighter 0: grounded past an edge 2054 ticks in 14 episodes; grounded off standing height 62 ticks (ticks 0-61)
fighter 1: grounded past an edge 180 ticks in 3 episodes; grounded off standing height 1409 ticks (ticks 0-1408)
ticks 3600
20261227
fighter 0: grounded past an edge 1530 ticks in 13 episodes; grounded off standing height 43 ticks (ticks 0-42)
fighter 1: grounded past an edge 1741 ticks in 16 episodes; grounded off standing height 105 ticks (ticks 0-104)
ticks 3600
20261228
fighter 0: grounded past an edge 200 ticks in 4 episodes; grounded off standing height 784 ticks (ticks 0-783)
fighter 1: grounded past an edge 1475 ticks in 11 episodes; grounded off standing height 1149 ticks (ticks 0-1148)
ticks 3600
20261229
fighter 0: grounded past an edge 1612 ticks in 19 episodes; grounded off standing height 64 ticks (ticks 0-63)
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 79 ticks (ticks 0-78)
ticks 3600
20261230
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 3600 ticks (ticks 0-3599)
fighter 1: grounded past an edge 1325 ticks in 9 episodes; grounded off standing height 224 ticks (ticks 0-223)
ticks 3600
20261231
fighter 0: grounded past an edge 412 ticks in 7 episodes; grounded off standing height 137 ticks (ticks 0-136)
fighter 1: grounded past an edge 1786 ticks in 16 episodes; grounded off standing height 68 ticks (ticks 0-67)
ticks 3600
20261232
fighter 0: grounded past an edge 1027 ticks in 19 episodes; grounded off standing height 468 ticks (ticks 0-467)
fighter 1: grounded past an edge 565 ticks in 7 episodes; grounded off standing height 458 ticks (ticks 0-457)
ticks 3600
20261233
fighter 0: grounded past an edge 392 ticks in 4 episodes; grounded off standing height 255 ticks (ticks 0-254)
fighter 1: grounded past an edge 1476 ticks in 13 episodes; grounded off standing height 221 ticks (ticks 0-220)
ticks 3600
```

## Probe v2 lines · Final

```text
20261213
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261214
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261215
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261216
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261217
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261218
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261219
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261220
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261221
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261222
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261223
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261224
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261225
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261226
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261227
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261228
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261229
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261230
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261231
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261232
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
20261233
fighter 0: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
fighter 1: grounded past an edge 0 ticks in 0 episodes; grounded off standing height 0 ticks
ticks 3600
```
