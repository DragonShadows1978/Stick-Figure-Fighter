# PS3 DONE | Stick Figure Fighter animation | 2026-12-14 UTC

**The live rig is now the default.** M1–M6, D2, offscreen D3, test retention and plan identity pass. D4 files and D1 review sheets are ready. **David’s visual review and the lead’s X11 `:2` rerun and recordings remain open.** The full pytest command still exits 1 on the same nine `:99` failures.

[60 s seeded match](final/clip_match.mp4) · [56.65 s move reel](final/move_reel.mp4) · [All 44 comparisons](final/overview.png) · [Turns and hit freeze](final/motion_examples.png)

For the clearest change, look at presents 102–109 on the [match sheet](final/motion_examples.png). RUSH goes from jab through one idle tick into hook. The sprite stands up for that one tick and mirrors immediately. The rig carries the guard across the idle tick and rotates into the hook over six steps. Across all 662 state or move changes, the mean of the largest joint step fell from 67.01416205000372 to 2.4235971708558157 rig units. This is a descriptive subset of the two recorded matches, separate from the M2 gate. See [audit](final/audit.json).

## Gate lines | BASE -> final

```text
M1 PASS | Port 864/864 -> 864/864, max 2.842170943040401e-14 both. Unblended draws 2425/7200 -> 5811/5811, max 62.781086448597925 -> 0 rig units.
M2 PASS | Max step 107.27913543648644 -> 107.2760029024828. Over T 30/7198 -> 0/7198. Windows over 8 frames 0 -> 0, longest 0 -> 7.
M3 PASS | Instant mirrors 131 -> 0. Turns under 3 frames 131 -> 0. Minimum 1 -> 6 frames.
M4 PASS | Max tint step 1 -> 0.25, opacity step 0 -> 0, shake step 6 -> 3 px.
M5 PASS | Walk/run phase = distance / 71.67289699081394 px. Max phase error 0.014412632085083255 -> 9.71445146547012e-17. Mean stance slip 11.747819689879753 -> 2.2182797604217763e-14 px (44 -> 41 steps).
M6 PASS | BASE vs PS1 3600/3600 -> final vs BASE 3600/3600. Same trace SHA-256 89f6fd9cd85cc8c86d3b206687ff2db17c822e80cb39f0fc767ff5672f454fdb.
D3 PASS offscreen | p50 16.666033 -> 16.6773025 ms, p99 17.695665190000003 -> 18.504441469999993 ms. Over 33.3 ms 0/3600 (0%) -> 0/3600 (0%).
TESTS PASS retention | 71 passed, 9 failed -> 96 passed, 9 failed. Retained 71/71, new 25/25. Full suite RED on the same 9 display :99 failures.
PLAN PASS | Unchanged before and after. SHA-256 7d61646cb3c6010437ac00751fcf874227b6ecc2c53400573852684aa533854c.
```

T = 107.2760029024828 rig units. I took the largest Euclidean step of any of 18 pelvis-relative joints between consecutive ticks within the 12 Python rig tracks at game timing. The maximum was RUSH UP_TILT, uppercut right wrist, ticks 4 -> 5, phases 3/7 -> 4/7.

The gate lines use the registered suite and match. The PS2 port already existed at BASE, unused by the game. In the separate 864-sample art comparison the PS1 sprite interpolator reached 108/864 within 0.01, maximum error 68.02701496517625. The live port reached 864/864. See [BASE M1](baseline/m1_parity.json), [final M1](final/m1_parity.json).

## Visual review | D1, D2, D4

**Game captures.** Both clips are silent H.264, 1280×720 at 60 fps, encoded from game buffers on CPU with `/usr/bin/ffmpeg`, libx264, CRF 14, BT.709. Sound is outside PS3. The full match has 3,600 consecutive presents from the default renderer with the PS1 stage, HUD and effects. [match.json](final/match.json) holds every source frame hash. The [reel](final/move_reel.mp4) puts PS1 above PS3. RUSH and GRAB face right. ZONE and FLEX face left. Normal speed uses a frame per tick and repeats complete passes of shorter moves. At quarter speed each source tick occupies four frames. Each column holds the last captured pose when its character finishes earlier than the longest timer. Run and jump use moving native crops. The match is uncropped.

| Review files | Right facing | Left facing |
|---|---|---|
| RUSH · rush | [sheet_rush_right.png](final/sheet_rush_right.png) | [sheet_rush_left.png](final/sheet_rush_left.png) |
| ZONE · zone | [sheet_zone_right.png](final/sheet_zone_right.png) | [sheet_zone_left.png](final/sheet_zone_left.png) |
| GRAB · pyre | [sheet_pyre_right.png](final/sheet_pyre_right.png) | [sheet_pyre_left.png](final/sheet_pyre_left.png) |
| FLEX · ivy | [sheet_ivy_right.png](final/sheet_ivy_right.png) | [sheet_ivy_left.png](final/sheet_ivy_left.png) |

[Overview](final/overview.png) and [match examples](final/motion_examples.png) complement the eight sheets. All paths are relative to `artifacts/ps3/` unless worktree-relative. [cells.json](final/cells.json) maps the detailed sheets and overview to native pixels, [motion_examples.json](final/motion_examples.json) maps the match examples. The appendix lists all contributing full-frame paths. Each cell records the crop rectangle, destination, tick, arm and BGR SHA-256. The detailed columns target the nearest available PS1 move phase to 0, 16, 30, 43, 55, 68, 82 and 100 percent. The run uses the elapsed fraction of the pass. End columns use the last tick. Discrete ticks can select the same source twice. Before and after use identical ticks and crop bounds.

| Reel chapter | Normal start, s | Quarter start, s |
|---|---:|---:|
| Idle | 0.00 | 2.35 |
| Stance | 11.75 | 13.52 |
| Run | 20.58 | 22.23 |
| Jump | 24.43 | 26.13 |
| Jab | 29.53 | 31.13 |
| Hook | 32.73 | 34.48 |
| Uppercut | 36.82 | 38.42 |
| Kick | 40.55 | 42.55 |
| Roundhouse | 44.55 | 46.38 |
| Block | 50.05 | 51.88 |
| Hit | 53.35 | 55.18 |

Navigation times are rounded to hundredths. [move_reel.json](final/move_reel.json) records exact starts, lengths, repetitions, directions, crop rectangles and source order for all 22 sections. [PS1 g2.json](../ps1/final/g2.json) binds the 11 mapped moves × 4 palettes. KO has no mapped game pair. It remains in M1 and T.

**Source and raster checks.** [BASE pairs](baseline/pairs.json) and [final pairs](final/pairs.json) each hold 44 scene groups, 2,130 full 1280×720 captures and 4,080 active draws on Final Destination. [BASE](baseline/pair_draws.jsonl) and [final](final/pair_draws.jsonl) records agree on game tick, state, attack timer, position, palette, floor, direction and PS1 clock. The harness drove the actual `game._on_render` with all integer attack ticks, character speeds, state counters and game-stepped jumps. It did not draw reference poses into the comparison cells. [pose_review.json](final/pose_review.json) confirms zero maximum error on 4,072 unblended scripted poses and eight blended landing frames. The lowest boot contour reached the recorded ground line with zero geometric vertical error on 3,710 grounded script and 6,578 grounded match draws. The joint margin check allows the head radius plus outline and 8 px for other joint centers. Its smallest remaining margins were 13.01678069496188 px on the 748 PS3 sheet crops and 19.0 px over 2,040 PS3 reel source ticks. Effects can extend beyond the joints.

[Media audit](final/media.json) and [strip log](final/strip.log) verify 1,496/1,496 overview and detailed crops from 998 unique game PNGs, 40/40 additional match crops from 30 game PNGs, 176/176 native panels in 22 reel stills, 31 match stills per arm and three CLI stills. Both video tables have one constant sample interval of 256/15360 s, 3,600 and 3,399 video samples respectively. Every sample contains a slice. File lengths, sample sizes, rate, dimensions and encoder exits were checked. Pixel comparisons use the PNGs and pre-encode buffers. This does not claim a decoded lossless pixel match or human acceptance.

**D2.** [Flag runs](final/flags.json) used the actual `main.main` parser, default, `--sprites` and `--procedural`. Each completed the 3,600-tick match. The default reproduced 3,600/3,600 final front-buffer hashes. `--sprites` reproduced 3,600/3,600 BASE hashes. Compare the same present 105 for [rig](final/flag_rig.png), [sprites](final/flag_sprites.png) and [procedural](final/flag_procedural.png). `--use-sprites` remains a tested alias.

## Scope and isolation

[Immutable plan](../../docs/PLAN_PS3_ANIMATION.md) · [order](../../orders/PS3_ANIMATION.md) · [registration](REGISTRATION.md) · [ledger](ITERATIONS.md) · [baseline manifest](BASELINE.sha256) · [identity check](final/identity.log) · [delivery manifest](DELIVERY.sha256)

**Source evidence.** The order identifies BASE `be48562` as PS1 `74ac8aa` plus the unwired rig port. No git command was used. [Preflight](baseline/environment_02.log) showed the port absent from game imports. [Untouched check](baseline/untouched.log), [BASE sources](baseline/sources.sha256), [registration pins](baseline/registration.sha256) and [input check](baseline/inputs.log) precede edits. The BASE sweep ended with the full pair captures. All 2,198 BASE files and the six [shared tools](baseline/harness.sha256) still match their original digests. [Delivery sources](final/sources.sha256) and [audit](final/audit.json) compare the 60 and 63 path sets. All 119 supplied input digests still match, including read-only checkpoints.

| Edited or added | Scope |
|---|---|
| [main.py](../../main.py), [renderer.py](../../renderer.py) | Parser, default rig dispatch, pause handling, legacy choices and armor ring |
| [art_surface.py](../../art_surface.py) | Cairo ellipse, taper and curved strike ribbon |
| [fighter_animation.py](../../fighter_animation.py) | Per-fighter pose, stride, turn, support, hit and tint history |
| [fighter_art.py](../../fighter_art.py) | Palette ink ramps, anti-aliased tapered limbs, lit caps, outline, boots, visor, ground shadows, prior-pose strike smear and afterimages |
| [tests/test_ps3.py](../../tests/test_ps3.py) | 25 new cases including raster comparisons and CLI selection |

These six files parse identically with comments stripped and have one-line or absent docstrings. The manifests show unchanged rig port, SpriteSystem, JS reference, engine, gameplay timers, hitboxes, AI and balance sources. The renderer keeps using the existing render-only damage-flash countdown. The new body uses the rig’s authored squash and stretch. PS3 adds no game keyframes, simulation timers, framework, GPU work, compiled code or external process in the game. Node is limited to M1. FFmpeg is limited to the two encodes.


## Motion measurements

**End-to-end input.** Both arms use Battlefield, RUSH vs ZONE, checkpoints `checkpoints/char_variety/rush_policy.npz` and `checkpoints/char_variety/zone_policy.npz`, `RandomState(20261213)`, 3,600 steps, no rematch. The 7,200 actions for the first 3,600 ticks hash to `c13d277d0e03c2dc843dd70c3f83aa318951ee929430bdcc0084d057152dcb1e` in the PS1 receipt, both headless runs, both captures, both timed runs and three CLI runs. The match driver uses the game observation and action functions, the supplied archive layout and CPU NumPy inference. There were 6,599 attack draws. Policy behavior was outside the order.

**Draw observation.** [capture.py](tools/capture.py) observes the actual primary `Pose.draw` or `FighterArt.draw` argument immediately before painting. The ordered [BASE](baseline/motion.jsonl) and [final](final/motion.jsonl) logs have 7,200 rows each. They store 18 joint centers relative to pelvis in local rig units, scale, white/gold/blue tint weights, opacity, fighter shake, camera, support shift, anchor, phase, timers and identity. No duplicate counts for afterimages. [measure.py](tools/measure.py) validates the ordered census and simulation fields. [audit.py](tools/audit.py) also matches the two fighters to each raw headless tick. [BASE readings](baseline/measure.log) · [final readings](final/measure.log).

**M1 | End-to-end reference and draws.** [reference.js](tools/reference.js) runs the supplied `Full_Assets/rig.js` and `animations.js` in Node v24.21.0. Per track, the 8 export times `i/7` clamp at the last frame. The 64 equally spaced midpoints `(i+0.5)/64` use authored looping. The grid has 864 distinct move/time tuples and 15,552 joint comparisons, 0.01 rig unit limit. [BASE Node output](baseline/node.json) and [final](final/node.json) are byte-identical. The PS1 interpolation diagnostic uses the same grid. The game comparison instead evaluates the Python port at each draw’s own phase, excluding exactly the 1,389 final blend draws. No non-run phase discrepancies. [M1 per move](final/m1_parity.json) includes source hashes.

**M2 | End-to-end motion.** [BASE clocks](baseline/tracks.json) and [final clocks](final/tracks.json) are byte-identical. The maximum uses 82 timing series, 2,906 adjacent tick pairs, and 18 Euclidean distances per pair. A joint step is `hypot(Δx, Δy)` after subtracting the pelvis in each pose. Facing is measured separately. No step crosses tracks in T. [measure.py](tools/measure.py) calls `pose_at` from [fighter_rig.py](../../fighter_rig.py) at these clocks.

- `SpriteSystem._phase / 7` and the integer `attack_key_ticks` for the four characters’ normal, aerial and special attack data. The counter and reflector states use stance. RUSH UP_TILT keys are `(0,1,2,4,5,10,14,19)`. The right wrist traverses 3/7 to 4/7 in a single game tick.
- Real single and double launch velocities followed by `GameLoop.step` to landing. Timed and cyclic states use their frame counters. The run set includes legacy clocks plus every character’s walk and run speed divided by the rig stride.
- KO has no gameplay mapping. I sampled its authored 1,000 ms at 60 Hz. Its maximum step was 25.278325909502225, below the uppercut maximum.

The observed match includes 3,599 consecutive steps per player. [BASE M2](baseline/m2.json) is RED and [final M2](final/m2.json) meets T **at equality**. Both maxima are the RUSH right wrist in the uppercut at presents 48–49. The unrounded delivery count over T is zero. Projecting x by signed facing also gives 162.95496032985827 -> 107.2760029024828 and 139 -> 0 over T. There are 305 final contiguous blend windows and none over eight. [Animator](../../fighter_animation.py) retargets from the displayed angles within the remaining window, blends with quintic easing, keeps the stride clock through short interruptions and samples the current game phase throughout. [Test log](final/tests_ps3.log) covers 1- and 2-tick gaps, rapid retargets and return to the track.

**Disagreement with the diagnosis.** BASE does snap at the boundaries, but its largest local step is inside the baked uppercut, just 0.0031325340036403304 rig units above T. The boundary-only maximum is 96.51174117836433 -> 35.743148336287156. Those large PS1 boundary jumps alone do not exceed T. [The separate boundary distribution](final/audit.json), window membership, strips and visual review matter here. The roughly 68-unit PS1 reference error is a pose error and should not be used as T.

**M3 | End-to-end turns.** [BASE](baseline/m3.json) and [final](final/m3.json) read 131 requested direction flips, 76 and 55 per fighter. A turn runs from the last signed unit scale to the opposite endpoint. The six signed samples use weights `(2,3,4,3,2,1)/15` oldest first. There were 131 -> 91 completed turns. Final spans comprise 88 of length 6 and one each of 8, 11 and 12 frames. Rapid changes can reverse a partial turn. Sixteen excursions returned to their starting side in 7–10 frames, none unfinished. Opacity stayed at 1. The count of requests need not equal completed turns.

**M4 | End-to-end tint and freeze.** [BASE](baseline/m4.json) and [final](final/m4.json) include both entry and release. The reader takes the maximum of the largest tint component change, total tint weight change and opacity change. Steps over 0.25 fell 82 -> 0. The Euclidean change of the fighter’s freeze offset excludes camera movement. Steps over 3 px fell 4 -> 0. Tinted draws rose 161 -> 314 with a peak weight of 1. Shaken draws remained 8 -> 8 with peak offset 3 px. The PS1 invincibility branch toggles a replacement tint. Its recorded primary opacity stays 1 even though the plan describes an on/off figure. The recorded tint step is the failing signal.

**M5 | Unit tests and match diagnostic.** The full-cycle stride is 0.75 px per rig unit times the sum of each ankle’s absolute horizontal displacement from `pose_at('run',0)` to `pose_at('run',0.5)`. The gait phase increments by absolute ground travel divided by that stride, modulo one. Eight [phase cases](final/tests_ps3.log) drive the engine’s physics for both states, four characters, both travel signs, speeds, stops and wrap. The seeded match has 112 WALKING draws and **zero RUNNING draws**. It supplies 52 adjacent grounded locomotion steps, with maximum phase errors in the gate line. Accumulating from zero through all 112 entries and steps also reproduced every final gait phase ([pose review](final/pose_review.json)).

[BASE feet](baseline/m5.json) and [final feet](final/m5.json) use the lower ankle or toe at the current tick, compare that point to the same joint at the preceding tick, and exclude support-side switches from the primary slip statistic. Coordinates include the rendered stance adjustment and facing, with camera and freeze offsets subtracted. Absolute horizontal change is in game pixels.

| Slip | BASE | Final |
|---|---:|---:|
| Same-side steps | 44 | 41 |
| Support switches | 8 | 11 |
| Mean px | 11.747819689879753 | 2.2182797604217763e-14 |
| Median px | 3.5024956728799452 | 0 |
| Peak px | 56.75634165819008 | 1.1368683772161603e-13 |
| All 112 entries and steps, mean px | 15.915887055512703 | 0.3474833681740443 |
| All 112 entries and steps, peak px | 56.75634165819008 | 6.093476278982848 |

**Not claimed fixed — sustained foot slip.** The longest walking bout in the match lasted six ticks. These short bouts cannot establish steady running. [gait.json](final/gait.json) tests four strides per character, speed and direction on Final Destination. All 16 cases have zero backward body steps. Mean slip for the same support joint ranges from 0.9601847082804612 to 2.4201617982176384 px per case, worst single step 9.571547459397038 px. The rig’s lower foot sometimes swings forward. At GRAB RUNNING right, ticks 14 -> 15, the body stays at x = 555.3838896856201 and the right ankle moves 551.2257136428552 -> 560.7972611022523. **Reasoning.** Holding that ankle fixed through this step with the same rig pose would require moving the body backward. I limited the stance correction to preserve forward progress in settled movement. The [audit](final/audit.json) reports the corresponding conditional bound for each saved case. There is no registered slip threshold. This is a visible residual for David to judge in the run reel.

**M6 | End-to-end headless simulation.** The [trace writer](tools/trace_writer.py) saves sorted compact JSON for tick, frame, fighters, projectiles, freeze, winner, match completion, combos and the in-game timer. It keeps PS1’s exclusion of the static `_attack_data` cache. No run ID, wall-clock key or comparison mask. Each digest covers the row bytes without the newline. The whole digest covers the ordered concatenation of the binary row digests. [BASE digests](baseline/trace.json), [final digests](final/trace.json), [PS1](../ps1/final/trace.json) and both raw row streams agree. Raw [BASE](baseline/trace.jsonl) and [final](final/trace.jsonl) file SHA-256 is `4893b2d349a5ba5b36cedf37ef3c200f5506aa2ad0388887b91531823bb5b745`. This file hash includes newlines and is distinct from the registered whole-trace calculation.

L09 command and sole output, from [BASE](baseline/trace_clock.log) and [final recheck](final/clock_recheck.log). `time_remaining` is in game ticks.

```text
grep -n -E 'elapsed|seconds|time|_us|_ms' artifacts/ps3/tools/trace_writer.py
32:                      'combos': s.combo_counts, 'time_remaining': s.time_remaining}
```

**Checkpoint smoke.** [BASE](baseline/checkpoints.json) and [final](final/checkpoints.json) agree for all 49 policy archives, two agents per archive for 120 headless ticks, 5,880 ticks per arm. The [driver](tools/match.py) checks their common metadata digest, byte order, shapes and finite values for the eight stored tensors. It uses ZIP reads and NumPy inference. This covers the supplied checkpoints and action interface, with no training or claims about other archive layouts.


## Timing, calibration and tests

**D3 | Offscreen end-to-end pacing.** [Preflight](baseline/environment_02.log) recorded `xdpyinfo:  unable to open display ":2".` and `DISPLAY :2 XOpenDisplay(:2) False`. The harness tried `:2` at launch, then used the rule 3 fallback. [stagekit.py](tools/stagekit.py) routes the existing X11 image upload and copy to separate CPU back and front arrays. [match.py](tools/match.py) timestamps the actual completed `X11Renderer.flip` with `perf_counter_ns`. Game pacing, target 60 Hz, 1280×720, art, stage, HUD and effects stay on. Each independent run has 3,601 consecutive post-copy stamps and 3,600 intervals. The first stamp anchors the first difference. The timed runs exclude video encoding.

| Run | Timestamps | All intervals | p50 ms | p99 ms | Over 33.3 ms |
|---|---|---|---:|---:|---:|
| BASE sprites | [raw](baseline/presents.json) | [pacing](baseline/pacing.json) | 16.666033 | 17.695665190000003 | 0/3600 |
| Development 01 rig | [raw](iteration_01/presents.json) | [pacing](iteration_01/pacing.json) | 16.666854999999998 | 17.342416359999973 | 0/3600 |
| Final default rig | [raw](final/presents.json) | [pacing](final/pacing.json) | 16.6773025 | 18.504441469999993 | 0/3600 |

Each run uses linear type 7 percentiles. Gates are 15.7–17.7 ms inclusive for p50, at most 20 ms for p99, at most 36 of 3,600 above 33.3 ms. No pooling. [Audit](final/audit.json) reconstructs BASE and final intervals from the raw stamps. **Not claimed fixed — X11 pacing.** These figures omit X server, transport and compositor costs. A real `:2` D3 result and X11 clip recordings remain for the lead under working rule 3.

**Calibration and replay evidence.** At BASE, [measure.log](baseline/measure.log) records M1, M2, M3 and M4 RED, measured before game edits. The calibration misses required for M2–M4 all occurred. [Delivery measurement](final/measure.log) ran the following three replays independently on the complete 7,200-row record before the original M2–M4 readings. [M2](final/replay_m2.json) displaces P1’s right wrist by T + 1 along the incoming step at tick 2. [M3](final/replay_m3.json) makes P1 mirror on tick 104. [M4](final/replay_m4.json) sets P1’s white tint to 0.5 on tick 2. Each changes one fighter-frame and binds the same original SHA-256 `a2bdea1c190469c12cfde3b84f422fd0474d660f02a1bf3b20acab79a5f237ac`. The two M4 failures are the entry and exit. [BASE D3 replay](baseline/replay37.json) and [final D3 replay](final/replay37.json) each replace exactly 37 in-limit intervals at 34.0 ms within that run. Both exceed the event budget. The p99 gate fails as well. Actual reader lines follow.

```text
REPLAY M2 RED {'fighter_frames': 7200, 'transitions': 7198, 'T': 107.2760029024828, 'max_step': 111.16855007668953, 'over_T': 1, 'joint_steps_over_T': 1, 'projected_max_step': 111.16855007668953, 'projected_over_T': 1, 'worst': {'player': 0, 'joint': 'rWrist', 'ticks': [1, 2], 'moves': ['hook', 'hook']}, 'windows': 305, 'blend_frames': 1389, 'over_8': 0, 'max_blend': 7, 'passed': False}
REPLAY M3 RED {'fighter_frames': 7200, 'input_flips': 131, 'turns': 91, 'instant': 1, 'under_3': 1, 'minimum': 1, 'spans': Counter({6: 87, 1: 1, 8: 1, 11: 1, 12: 1}), 'passed': False}
REPLAY M4 RED {'fighter_frames': 7200, 'max_tint': 0.5, 'max_weight': 0.5, 'max_opacity': 0.0, 'max_flash': 0.5, 'max_shake_px': 3.0, 'flash_over_quarter': 2, 'shake_over_3': 0, 'tinted_frames': 315, 'shaken_frames': 8, 'peak_weight': 1.0, 'peak_offset_px': 3.0, 'flash_peak_tick': 2, 'shake_peak_tick': 547, 'passed': False}
D3 replay37 RED {'frames': 3600, 'p50_ms': 16.670412, 'p99_ms': 34.0, 'over_33_3_ms': 37, 'share_over_33_3_ms': 0.010277777777777778, 'elapsed_s': 60.641396264, 'passed': False}
D3 replay37 RED {'frames': 3600, 'p50_ms': 16.680122, 'p99_ms': 34.0, 'over_33_3_ms': 37, 'share_over_33_3_ms': 0.010277777777777778, 'elapsed_s': 60.65138049, 'passed': False}
```

**Suite run | TESTS.** Both arms ran `DISPLAY=:2 timeout 180s python3 -m pytest -q -p no:cacheprovider tests test_characters.py test_effects_comprehensive.py test_visual_effects.py`. [BASE log](baseline/tests.log) and [final log](final/tests.log) exit 1. [BASE collection](baseline/collected.log) and [final collection](final/collected.log) have 80 and 105 test IDs respectively. [audit.json](final/audit.json) compares the passing names, zero losses. [Final tests plus test_characters.py](final/retained_tests.log) pass 96/96. [PS3-only log](final/tests_ps3.log) passes 25/25. New tests also cover the turn reversing, damage fades, full freeze entry and exit, afterimages, pause, player replacement, anti-aliasing, shadows, smears and sustained ground progression.

**Not claimed fixed — nine legacy effects tests.** The same nine IDs fail in both logs with `RuntimeError: Cannot open display: :99`. I left their display choice untouched. Switching to `$DISPLAY` here would select another unreachable X server. [Preflight](baseline/environment_02.log) also confirms `vision_tool` absent. `test_quick_effects.py` is excluded as ordered. No pass is inferred for the failing tests.

```text
9 failed, 71 passed, 46 warnings in 10.73s
E           RuntimeError: Cannot open display: :99
FAILED test_effects_comprehensive.py::test_projectile_rendering - RuntimeErro...
FAILED test_effects_comprehensive.py::test_hit_effects - RuntimeError: Cannot...
FAILED test_effects_comprehensive.py::test_shield_visualization - RuntimeErro...
FAILED test_effects_comprehensive.py::test_dodge_afterimages - RuntimeError: ...
FAILED test_effects_comprehensive.py::test_counter_reflector - RuntimeError: ...
FAILED test_effects_comprehensive.py::test_super_armor - RuntimeError: Cannot...
FAILED test_effects_comprehensive.py::test_knockback_trails - RuntimeError: C...
FAILED test_effects_comprehensive.py::test_landing_dust - RuntimeError: Canno...
FAILED test_visual_effects.py::test_visual_effects - RuntimeError: Cannot ope...
9 failed, 96 passed, 46 warnings in 11.68s
```

## Reproduction and limits

Run from the worktree root. The retained [ledger](ITERATIONS.md) records the actual commands, order, development readings and negative results. All gate commands ran in the foreground under `timeout`. Environment included `DISPLAY=:2`, `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `PYTHONHASHSEED=0`, `PYTHONDONTWRITEBYTECODE=1`. I exported the installed Python user site on `PYTHONPATH` before isolating `HOME`, `XDG_CACHE_HOME` and `TMPDIR` under `artifacts/ps3/home/`. The measured tools and [registration](REGISTRATION.md) are pinned. Writes use fresh receipt paths.

**Lead rerun on X11.** Use a fresh directory below `artifacts/ps3/` with `:2` reachable. The driver prints `Display X11 :2` for a real server. It uses `XSync` after the flip for D3 and `XGetImage` for frames. An output marked `offscreen` still needs the real-display check. The following is a reproduction recipe for the lead. It leaves both measured arms intact and uses the sealed BASE images for the top reel row. It has not been exercised on a live X server here.

```bash
set -e
export DISPLAY=:2 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
t=artifacts/ps3/tools
out=artifacts/ps3/lead_x11
mkdir "$out"
timeout 10s xdpyinfo -display :2 > "$out/display.log" 2>&1
export PYTHONPATH="$(python3 -m site --user-site)"
export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
export HOME="$PWD/artifacts/ps3/home" XDG_CACHE_HOME="$PWD/artifacts/ps3/home/.cache" TMPDIR="$PWD/artifacts/ps3/home/tmp"
timeout 180s python3 "$t/match.py" pace "$out" > "$out/pacing.log" 2>&1
timeout 30s python3 "$t/match.py" replay "$out" > "$out/replay37.log" 2>&1
timeout 480s python3 "$t/capture.py" clip "$out" > "$out/match.log" 2>&1
timeout 90s python3 "$t/measure.py" "$out" > "$out/measure.log" 2>&1
timeout 300s python3 "$t/capture.py" pairs "$out" > "$out/pairs.log" 2>&1
timeout 600s python3 - "$out" > "$out/reel.log" 2>&1 <<'PY'
import sys
sys.path.insert(0,'artifacts/ps3/tools')
import review
review.DELIVERY = review.setup(sys.argv[1])
for filename in ('pacing.json','match.json','pairs.json'):
    assert review.load(review.DELIVERY/filename)['transport']=='X11 :2'
review.reel(review.DELIVERY,review.recordings())
PY
```

**Review boundary.** David makes the visual acceptance decision. That review is pending. The finite matches, scripted poses and tests do not establish quality for every possible interrupted move sequence, other policies or displays. Repeated attacks, quick turn requests and occasional partial turns remain visible. Environment-dependent timing is per run. Training, balance, characters, keyframes, arenas, HUD, unrelated effects, unused palettes, audio, menus, theme branch, packaging and merging are outside this work.

## Deviations

1. **Preflight slip.** [environment.log](baseline/environment.log) recorded `ModuleNotFoundError: No module named 'numpy'` after a new HOME hid the user site. I resolved the installed site first and reran into [environment_02.log](baseline/environment_02.log) before the first gate. Counted conservatively as correction 1/5.
2. **Review proof.** The supplementary [first draft](iteration_05/proof/motion_examples.png) had an overlapping PS1 label in the legend. I rewrapped the caption and rendered a [new proof](iteration_05/proof_v2/motion_examples.png) before delivery, identical to [the final sheet](final/motion_examples.png). Counted conservatively as correction 2/5 across the run. No measured harness repair after a gate reading, no threshold or plan amendment.
3. **Authorized fallback.** X11 `:2` was unreachable. Rule 3 applied to both arms, all sheets, CLI captures, D3 and D4. No real X11 result is claimed.

No files were deleted, moved to DELETE_ME or retired. All scratch listed here is retained. Diagnostic runs remain under `artifacts/ps3/iteration_01/` through `iteration_05/`, including both layout proofs. Empty isolated scratch directories are under `artifacts/ps3/home/`. No writes to PS1 or PS2. The worktree’s existing ignore patterns include `tests/`, `*.png` and `*.log`. The lead should include `tests/test_ps3.py` and the evidence when preserving this work. The new tests use `artifacts/ps3/tools/stagekit.py`. No commit was made. The changelog entry below is for the lead to append at merge.

## CHANGELOG.md entry

- 2026-12-14 | PS3 | David requested more detailed fighters and smoother animation. Live rig poses, short blends, eased turns, fading flashes, bounded shake, distance-based gait, tapered limbs, shadows and strike smears are now the default. --sprites selects PS1 and --procedural selects lines. Commit pending lead merge.

## Prior art

**Worktree sources, inspected locally.** Stick Figure Fighter, 2026. [Full_Assets rig](../../Full_Assets/rig.js), [moves](../../Full_Assets/animations.js) and [exporter](../../Full_Assets/app.jsx) supply the skeleton, tracks, palettes, export phases and depth ordering. PS2 [fighter_rig.py](../../fighter_rig.py) supplies the Python solver. PS1 [SpriteSystem](../../sprite_system.py) and [engine](../../game_engine.py) supply attack keys, state clocks, contact coordinates and the original physics. PS1/PS2 match, capture, review and measurement tools supplied the seeded evaluation, frame hashes, reference and comparison approach. PS3 integrates the live solver, bounded retargets, six weights, stance correction, custom vector artwork, actual draw observations, per-tick clocks, matched native crops and separate replays. For the exact combination, no prior art known to me.

**External literature and systems, unverified — lead to check.** The sandbox used no network. The phrases in the last column are search terms. These attributions identify techniques and systems, with no claim of novelty or independent literature verification.

| Author or system and year | Borrowed and adapted in PS3 | Search terms |
|---|---|---|
| Euclid, c. 300 BCE | Plane distances and circle tangents for joint steps and tapered limbs. PS3 uses the authored points and variable radii. | Elements I.47 external tangent circles |
| Perlin 1985, 2002 and Gregory 2018 | Smooth easing and pose cross-fades. PS3 applies the quintic curve to the last shown angles and limits the continuous blend age. | Perlin Improving Noise quintic, Game Engine Architecture blending |
| Oppenheim and Schafer 1975 | Finite impulse response filtering. PS3 selects six weighted signed facings. | Digital Signal Processing FIR |
| Kovar, Schreiner and Gleicher 2002 | Planted-contact idea. PS3 uses the ankle sweep, bounded horizontal root shift, a forward-progress limit and a conditional step diagnostic. | Footskate cleanup 2002 |
| Thomas and Johnston 1981, Jones 1942 | Follow-through, timing and drawn smears. PS3 applies a bounded tint mix, finite recoil and a previous-pose strike trail. | Illusion of Life follow through, Dover Boys smear frames |
| Lambert 1760, Bézier 1960s | Projected lighting and curved paths. PS3 uses limb normals and bowed ink ribbons. | Lambert cosine law, Bézier curves Renault |
| Cairo, Worth and Packard 2005, Porter and Duff 1984 | CPU paths, PNG readback and alpha compositing for PS3 layered inks, silhouettes, highlights and contact shadows. | Cairo arc curve_to image surface PNG, Compositing Digital Images |
| MIT X11 1987 | Upload, copy, readback and sync. PS3 emulates the two copies on CPU when XOpenDisplay fails. | Xlib XPutImage XCopyArea XSync XGetImage |
| Paszke et al. 2019, Harris et al. 2020 | PyTorch tensor archives and NumPy arrays. PS3 reads the supplied eight tensors and evaluates the in-tree architecture. | PyTorch ZIP state_dict, NumPy array programming |
| Hyndman and Fan 1996, NIST 2015 | Type 7 percentiles and SHA-256. PS3 counts late frames per run, retains raw stamps and checks row and raster identities. | sample quantiles type 7, FIPS 180-4 |
| DeMillo, Lipton and Sayward 1978 | Mutation testing. L41 and L104 specify the four PS3 replay changes and required failures. | Hints on test data selection 1978 |
| FFmpeg, Bellard et al. 2000, ITU-T H.264 2003, ISO/IEC 14496-12 and -15, 2022 | Raw video pipe, AVC, MP4 boxes and samples. PS3 feeds game frames and checks sample rates, lengths and slice presence with Python. | FFmpeg rawvideo x264 BT.709, ISO BMFF mdhd stts stsz, AVC sample entry NAL |
| PSF Python 3.12, 2023, pytest project 2024 | AST, tokenization, call observation and parametrization. PS3 verifies parse identity, observes CLI modes and matches test IDs. | Python ast dump tokenize unittest.mock, pytest node id monkeypatch |

## Sheet source appendix

Every path below is a full game capture relative to the worktree root. Each paired row gives BASE then PS3. For repeated use and exact coordinates see [cells.json](final/cells.json) and [motion_examples.json](final/motion_examples.json). [move_reel.json](final/move_reel.json) separately indexes the complete ordered reel inputs in `baseline/` and `final/`.


<details>
<summary>Match examples · 15 pairs of full frames</summary>

```text
artifacts/ps3/baseline/match_frames/0102.png  artifacts/ps3/final/match_frames/0102.png
artifacts/ps3/baseline/match_frames/0103.png  artifacts/ps3/final/match_frames/0103.png
artifacts/ps3/baseline/match_frames/0104.png  artifacts/ps3/final/match_frames/0104.png
artifacts/ps3/baseline/match_frames/0105.png  artifacts/ps3/final/match_frames/0105.png
artifacts/ps3/baseline/match_frames/0106.png  artifacts/ps3/final/match_frames/0106.png
artifacts/ps3/baseline/match_frames/0107.png  artifacts/ps3/final/match_frames/0107.png
artifacts/ps3/baseline/match_frames/0108.png  artifacts/ps3/final/match_frames/0108.png
artifacts/ps3/baseline/match_frames/0109.png  artifacts/ps3/final/match_frames/0109.png
artifacts/ps3/baseline/match_frames/0110.png  artifacts/ps3/final/match_frames/0110.png
artifacts/ps3/baseline/match_frames/0111.png  artifacts/ps3/final/match_frames/0111.png
artifacts/ps3/baseline/match_frames/0112.png  artifacts/ps3/final/match_frames/0112.png
artifacts/ps3/baseline/match_frames/0546.png  artifacts/ps3/final/match_frames/0546.png
artifacts/ps3/baseline/match_frames/0547.png  artifacts/ps3/final/match_frames/0547.png
artifacts/ps3/baseline/match_frames/0548.png  artifacts/ps3/final/match_frames/0548.png
artifacts/ps3/baseline/match_frames/0549.png  artifacts/ps3/final/match_frames/0549.png
```

</details>

<details>
<summary>Overview and detailed sheets · 499 pairs of full frames</summary>

```text
artifacts/ps3/baseline/pair_frames/ivy_pyre_block_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_block_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_block_003.png  artifacts/ps3/final/pair_frames/ivy_pyre_block_003.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_block_006.png  artifacts/ps3/final/pair_frames/ivy_pyre_block_006.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_block_009.png  artifacts/ps3/final/pair_frames/ivy_pyre_block_009.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_block_012.png  artifacts/ps3/final/pair_frames/ivy_pyre_block_012.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_block_014.png  artifacts/ps3/final/pair_frames/ivy_pyre_block_014.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_block_017.png  artifacts/ps3/final/pair_frames/ivy_pyre_block_017.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_block_021.png  artifacts/ps3/final/pair_frames/ivy_pyre_block_021.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hit_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_hit_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hit_003.png  artifacts/ps3/final/pair_frames/ivy_pyre_hit_003.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hit_006.png  artifacts/ps3/final/pair_frames/ivy_pyre_hit_006.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hit_009.png  artifacts/ps3/final/pair_frames/ivy_pyre_hit_009.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hit_012.png  artifacts/ps3/final/pair_frames/ivy_pyre_hit_012.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hit_014.png  artifacts/ps3/final/pair_frames/ivy_pyre_hit_014.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hit_017.png  artifacts/ps3/final/pair_frames/ivy_pyre_hit_017.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hit_021.png  artifacts/ps3/final/pair_frames/ivy_pyre_hit_021.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_002.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_002.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_004.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_004.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_007.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_007.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_009.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_009.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_010.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_010.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_013.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_013.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_014.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_014.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_019.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_019.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_025.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_025.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_027.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_027.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_hook_034.png  artifacts/ps3/final/pair_frames/ivy_pyre_hook_034.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_idle_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_idle_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_idle_022.png  artifacts/ps3/final/pair_frames/ivy_pyre_idle_022.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_idle_042.png  artifacts/ps3/final/pair_frames/ivy_pyre_idle_042.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_idle_060.png  artifacts/ps3/final/pair_frames/ivy_pyre_idle_060.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_idle_077.png  artifacts/ps3/final/pair_frames/ivy_pyre_idle_077.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_idle_095.png  artifacts/ps3/final/pair_frames/ivy_pyre_idle_095.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_idle_115.png  artifacts/ps3/final/pair_frames/ivy_pyre_idle_115.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_idle_140.png  artifacts/ps3/final/pair_frames/ivy_pyre_idle_140.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_002.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_002.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_003.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_003.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_004.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_004.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_005.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_005.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_006.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_006.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_008.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_008.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_009.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_009.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_010.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_010.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_013.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_013.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_014.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_014.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_018.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_018.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_019.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_019.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jab_023.png  artifacts/ps3/final/pair_frames/ivy_pyre_jab_023.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_006.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_006.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_007.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_007.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_012.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_012.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_014.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_014.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_016.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_016.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_020.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_020.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_021.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_021.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_026.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_026.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_031.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_031.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_032.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_032.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_038.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_038.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_041.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_041.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_jump_049.png  artifacts/ps3/final/pair_frames/ivy_pyre_jump_049.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_002.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_002.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_003.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_003.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_004.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_004.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_005.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_005.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_006.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_006.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_007.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_007.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_009.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_009.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_011.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_011.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_012.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_012.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_016.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_016.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_017.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_017.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_022.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_022.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_023.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_023.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_kick_029.png  artifacts/ps3/final/pair_frames/ivy_pyre_kick_029.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_002.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_002.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_004.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_004.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_005.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_005.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_008.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_008.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_010.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_010.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_013.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_013.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_016.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_016.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_018.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_018.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_026.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_026.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_027.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_027.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_039.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_039.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_roundhouse_054.png  artifacts/ps3/final/pair_frames/ivy_pyre_roundhouse_054.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_004.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_004.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_005.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_005.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_008.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_008.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_010.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_010.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_012.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_012.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_014.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_014.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_015.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_015.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_018.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_018.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_019.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_019.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_022.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_022.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_023.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_023.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_026.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_026.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_028.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_028.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_run_032.png  artifacts/ps3/final/pair_frames/ivy_pyre_run_032.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_stance_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_stance_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_stance_017.png  artifacts/ps3/final/pair_frames/ivy_pyre_stance_017.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_stance_031.png  artifacts/ps3/final/pair_frames/ivy_pyre_stance_031.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_stance_045.png  artifacts/ps3/final/pair_frames/ivy_pyre_stance_045.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_stance_058.png  artifacts/ps3/final/pair_frames/ivy_pyre_stance_058.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_stance_071.png  artifacts/ps3/final/pair_frames/ivy_pyre_stance_071.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_stance_086.png  artifacts/ps3/final/pair_frames/ivy_pyre_stance_086.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_stance_105.png  artifacts/ps3/final/pair_frames/ivy_pyre_stance_105.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_000.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_000.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_002.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_002.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_003.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_003.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_004.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_004.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_006.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_006.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_008.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_008.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_009.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_009.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_012.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_012.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_013.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_013.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_017.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_017.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_018.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_018.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_023.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_023.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_025.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_025.png
artifacts/ps3/baseline/pair_frames/ivy_pyre_uppercut_031.png  artifacts/ps3/final/pair_frames/ivy_pyre_uppercut_031.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_003.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_003.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_006.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_006.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_009.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_009.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_010.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_010.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_012.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_012.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_014.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_014.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_017.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_017.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_block_021.png  artifacts/ps3/final/pair_frames/pyre_ivy_block_021.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_003.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_003.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_006.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_006.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_009.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_009.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_010.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_010.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_012.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_012.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_014.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_014.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_017.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_017.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hit_021.png  artifacts/ps3/final/pair_frames/pyre_ivy_hit_021.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_002.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_002.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_004.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_004.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_007.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_007.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_009.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_009.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_010.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_010.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_013.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_013.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_014.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_014.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_019.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_019.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_025.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_025.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_027.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_027.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_hook_034.png  artifacts/ps3/final/pair_frames/pyre_ivy_hook_034.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_022.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_022.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_042.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_042.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_060.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_060.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_070.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_070.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_077.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_077.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_095.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_095.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_115.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_115.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_idle_140.png  artifacts/ps3/final/pair_frames/pyre_ivy_idle_140.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_002.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_002.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_003.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_003.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_004.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_004.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_005.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_005.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_006.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_006.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_008.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_008.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_009.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_009.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_010.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_010.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_013.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_013.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_014.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_014.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_018.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_018.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_019.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_019.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jab_023.png  artifacts/ps3/final/pair_frames/pyre_ivy_jab_023.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_006.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_006.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_007.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_007.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_012.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_012.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_014.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_014.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_016.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_016.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_020.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_020.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_021.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_021.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_026.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_026.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_031.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_031.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_032.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_032.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_038.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_038.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_041.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_041.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_jump_049.png  artifacts/ps3/final/pair_frames/pyre_ivy_jump_049.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_002.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_002.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_003.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_003.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_004.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_004.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_005.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_005.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_006.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_006.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_007.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_007.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_009.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_009.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_011.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_011.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_012.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_012.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_016.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_016.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_017.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_017.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_022.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_022.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_023.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_023.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_kick_029.png  artifacts/ps3/final/pair_frames/pyre_ivy_kick_029.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_002.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_002.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_004.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_004.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_005.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_005.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_008.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_008.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_010.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_010.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_013.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_013.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_016.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_016.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_018.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_018.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_026.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_026.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_027.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_027.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_039.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_039.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_roundhouse_054.png  artifacts/ps3/final/pair_frames/pyre_ivy_roundhouse_054.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_004.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_004.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_005.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_005.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_008.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_008.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_009.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_009.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_010.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_010.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_011.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_011.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_012.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_012.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_014.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_014.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_015.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_015.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_018.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_018.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_019.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_019.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_022.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_022.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_023.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_023.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_026.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_026.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_028.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_028.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_run_032.png  artifacts/ps3/final/pair_frames/pyre_ivy_run_032.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_017.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_017.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_031.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_031.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_045.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_045.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_052.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_052.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_058.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_058.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_071.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_071.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_086.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_086.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_stance_105.png  artifacts/ps3/final/pair_frames/pyre_ivy_stance_105.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_000.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_000.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_002.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_002.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_003.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_003.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_004.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_004.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_006.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_006.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_008.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_008.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_009.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_009.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_012.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_012.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_013.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_013.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_017.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_017.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_018.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_018.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_023.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_023.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_025.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_025.png
artifacts/ps3/baseline/pair_frames/pyre_ivy_uppercut_031.png  artifacts/ps3/final/pair_frames/pyre_ivy_uppercut_031.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_000.png  artifacts/ps3/final/pair_frames/rush_zone_block_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_003.png  artifacts/ps3/final/pair_frames/rush_zone_block_003.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_006.png  artifacts/ps3/final/pair_frames/rush_zone_block_006.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_009.png  artifacts/ps3/final/pair_frames/rush_zone_block_009.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_010.png  artifacts/ps3/final/pair_frames/rush_zone_block_010.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_012.png  artifacts/ps3/final/pair_frames/rush_zone_block_012.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_014.png  artifacts/ps3/final/pair_frames/rush_zone_block_014.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_017.png  artifacts/ps3/final/pair_frames/rush_zone_block_017.png
artifacts/ps3/baseline/pair_frames/rush_zone_block_021.png  artifacts/ps3/final/pair_frames/rush_zone_block_021.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_000.png  artifacts/ps3/final/pair_frames/rush_zone_hit_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_003.png  artifacts/ps3/final/pair_frames/rush_zone_hit_003.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_006.png  artifacts/ps3/final/pair_frames/rush_zone_hit_006.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_009.png  artifacts/ps3/final/pair_frames/rush_zone_hit_009.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_010.png  artifacts/ps3/final/pair_frames/rush_zone_hit_010.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_012.png  artifacts/ps3/final/pair_frames/rush_zone_hit_012.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_014.png  artifacts/ps3/final/pair_frames/rush_zone_hit_014.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_017.png  artifacts/ps3/final/pair_frames/rush_zone_hit_017.png
artifacts/ps3/baseline/pair_frames/rush_zone_hit_021.png  artifacts/ps3/final/pair_frames/rush_zone_hit_021.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_000.png  artifacts/ps3/final/pair_frames/rush_zone_hook_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_002.png  artifacts/ps3/final/pair_frames/rush_zone_hook_002.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_003.png  artifacts/ps3/final/pair_frames/rush_zone_hook_003.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_004.png  artifacts/ps3/final/pair_frames/rush_zone_hook_004.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_005.png  artifacts/ps3/final/pair_frames/rush_zone_hook_005.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_006.png  artifacts/ps3/final/pair_frames/rush_zone_hook_006.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_008.png  artifacts/ps3/final/pair_frames/rush_zone_hook_008.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_010.png  artifacts/ps3/final/pair_frames/rush_zone_hook_010.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_015.png  artifacts/ps3/final/pair_frames/rush_zone_hook_015.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_020.png  artifacts/ps3/final/pair_frames/rush_zone_hook_020.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_021.png  artifacts/ps3/final/pair_frames/rush_zone_hook_021.png
artifacts/ps3/baseline/pair_frames/rush_zone_hook_027.png  artifacts/ps3/final/pair_frames/rush_zone_hook_027.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_000.png  artifacts/ps3/final/pair_frames/rush_zone_idle_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_022.png  artifacts/ps3/final/pair_frames/rush_zone_idle_022.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_042.png  artifacts/ps3/final/pair_frames/rush_zone_idle_042.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_060.png  artifacts/ps3/final/pair_frames/rush_zone_idle_060.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_070.png  artifacts/ps3/final/pair_frames/rush_zone_idle_070.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_077.png  artifacts/ps3/final/pair_frames/rush_zone_idle_077.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_095.png  artifacts/ps3/final/pair_frames/rush_zone_idle_095.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_115.png  artifacts/ps3/final/pair_frames/rush_zone_idle_115.png
artifacts/ps3/baseline/pair_frames/rush_zone_idle_140.png  artifacts/ps3/final/pair_frames/rush_zone_idle_140.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_000.png  artifacts/ps3/final/pair_frames/rush_zone_jab_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_001.png  artifacts/ps3/final/pair_frames/rush_zone_jab_001.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_002.png  artifacts/ps3/final/pair_frames/rush_zone_jab_002.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_003.png  artifacts/ps3/final/pair_frames/rush_zone_jab_003.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_004.png  artifacts/ps3/final/pair_frames/rush_zone_jab_004.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_006.png  artifacts/ps3/final/pair_frames/rush_zone_jab_006.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_009.png  artifacts/ps3/final/pair_frames/rush_zone_jab_009.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_012.png  artifacts/ps3/final/pair_frames/rush_zone_jab_012.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_013.png  artifacts/ps3/final/pair_frames/rush_zone_jab_013.png
artifacts/ps3/baseline/pair_frames/rush_zone_jab_017.png  artifacts/ps3/final/pair_frames/rush_zone_jab_017.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_000.png  artifacts/ps3/final/pair_frames/rush_zone_jump_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_007.png  artifacts/ps3/final/pair_frames/rush_zone_jump_007.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_008.png  artifacts/ps3/final/pair_frames/rush_zone_jump_008.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_013.png  artifacts/ps3/final/pair_frames/rush_zone_jump_013.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_015.png  artifacts/ps3/final/pair_frames/rush_zone_jump_015.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_019.png  artifacts/ps3/final/pair_frames/rush_zone_jump_019.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_021.png  artifacts/ps3/final/pair_frames/rush_zone_jump_021.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_024.png  artifacts/ps3/final/pair_frames/rush_zone_jump_024.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_027.png  artifacts/ps3/final/pair_frames/rush_zone_jump_027.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_029.png  artifacts/ps3/final/pair_frames/rush_zone_jump_029.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_033.png  artifacts/ps3/final/pair_frames/rush_zone_jump_033.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_036.png  artifacts/ps3/final/pair_frames/rush_zone_jump_036.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_040.png  artifacts/ps3/final/pair_frames/rush_zone_jump_040.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_045.png  artifacts/ps3/final/pair_frames/rush_zone_jump_045.png
artifacts/ps3/baseline/pair_frames/rush_zone_jump_050.png  artifacts/ps3/final/pair_frames/rush_zone_jump_050.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_000.png  artifacts/ps3/final/pair_frames/rush_zone_kick_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_001.png  artifacts/ps3/final/pair_frames/rush_zone_kick_001.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_002.png  artifacts/ps3/final/pair_frames/rush_zone_kick_002.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_004.png  artifacts/ps3/final/pair_frames/rush_zone_kick_004.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_005.png  artifacts/ps3/final/pair_frames/rush_zone_kick_005.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_007.png  artifacts/ps3/final/pair_frames/rush_zone_kick_007.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_008.png  artifacts/ps3/final/pair_frames/rush_zone_kick_008.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_011.png  artifacts/ps3/final/pair_frames/rush_zone_kick_011.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_012.png  artifacts/ps3/final/pair_frames/rush_zone_kick_012.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_015.png  artifacts/ps3/final/pair_frames/rush_zone_kick_015.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_017.png  artifacts/ps3/final/pair_frames/rush_zone_kick_017.png
artifacts/ps3/baseline/pair_frames/rush_zone_kick_021.png  artifacts/ps3/final/pair_frames/rush_zone_kick_021.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_000.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_002.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_002.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_005.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_005.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_006.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_006.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_008.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_008.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_010.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_010.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_015.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_015.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_016.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_016.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_019.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_019.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_024.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_024.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_028.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_028.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_034.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_034.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_037.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_037.png
artifacts/ps3/baseline/pair_frames/rush_zone_roundhouse_049.png  artifacts/ps3/final/pair_frames/rush_zone_roundhouse_049.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_000.png  artifacts/ps3/final/pair_frames/rush_zone_run_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_004.png  artifacts/ps3/final/pair_frames/rush_zone_run_004.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_008.png  artifacts/ps3/final/pair_frames/rush_zone_run_008.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_009.png  artifacts/ps3/final/pair_frames/rush_zone_run_009.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_012.png  artifacts/ps3/final/pair_frames/rush_zone_run_012.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_015.png  artifacts/ps3/final/pair_frames/rush_zone_run_015.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_019.png  artifacts/ps3/final/pair_frames/rush_zone_run_019.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_023.png  artifacts/ps3/final/pair_frames/rush_zone_run_023.png
artifacts/ps3/baseline/pair_frames/rush_zone_run_028.png  artifacts/ps3/final/pair_frames/rush_zone_run_028.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_000.png  artifacts/ps3/final/pair_frames/rush_zone_stance_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_017.png  artifacts/ps3/final/pair_frames/rush_zone_stance_017.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_031.png  artifacts/ps3/final/pair_frames/rush_zone_stance_031.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_045.png  artifacts/ps3/final/pair_frames/rush_zone_stance_045.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_052.png  artifacts/ps3/final/pair_frames/rush_zone_stance_052.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_058.png  artifacts/ps3/final/pair_frames/rush_zone_stance_058.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_071.png  artifacts/ps3/final/pair_frames/rush_zone_stance_071.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_086.png  artifacts/ps3/final/pair_frames/rush_zone_stance_086.png
artifacts/ps3/baseline/pair_frames/rush_zone_stance_105.png  artifacts/ps3/final/pair_frames/rush_zone_stance_105.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_000.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_000.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_001.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_001.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_002.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_002.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_004.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_004.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_005.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_005.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_006.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_006.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_008.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_008.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_009.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_009.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_013.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_013.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_018.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_018.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_019.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_019.png
artifacts/ps3/baseline/pair_frames/rush_zone_uppercut_025.png  artifacts/ps3/final/pair_frames/rush_zone_uppercut_025.png
artifacts/ps3/baseline/pair_frames/zone_rush_block_000.png  artifacts/ps3/final/pair_frames/zone_rush_block_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_block_003.png  artifacts/ps3/final/pair_frames/zone_rush_block_003.png
artifacts/ps3/baseline/pair_frames/zone_rush_block_006.png  artifacts/ps3/final/pair_frames/zone_rush_block_006.png
artifacts/ps3/baseline/pair_frames/zone_rush_block_009.png  artifacts/ps3/final/pair_frames/zone_rush_block_009.png
artifacts/ps3/baseline/pair_frames/zone_rush_block_012.png  artifacts/ps3/final/pair_frames/zone_rush_block_012.png
artifacts/ps3/baseline/pair_frames/zone_rush_block_014.png  artifacts/ps3/final/pair_frames/zone_rush_block_014.png
artifacts/ps3/baseline/pair_frames/zone_rush_block_017.png  artifacts/ps3/final/pair_frames/zone_rush_block_017.png
artifacts/ps3/baseline/pair_frames/zone_rush_block_021.png  artifacts/ps3/final/pair_frames/zone_rush_block_021.png
artifacts/ps3/baseline/pair_frames/zone_rush_hit_000.png  artifacts/ps3/final/pair_frames/zone_rush_hit_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_hit_003.png  artifacts/ps3/final/pair_frames/zone_rush_hit_003.png
artifacts/ps3/baseline/pair_frames/zone_rush_hit_006.png  artifacts/ps3/final/pair_frames/zone_rush_hit_006.png
artifacts/ps3/baseline/pair_frames/zone_rush_hit_009.png  artifacts/ps3/final/pair_frames/zone_rush_hit_009.png
artifacts/ps3/baseline/pair_frames/zone_rush_hit_012.png  artifacts/ps3/final/pair_frames/zone_rush_hit_012.png
artifacts/ps3/baseline/pair_frames/zone_rush_hit_014.png  artifacts/ps3/final/pair_frames/zone_rush_hit_014.png
artifacts/ps3/baseline/pair_frames/zone_rush_hit_017.png  artifacts/ps3/final/pair_frames/zone_rush_hit_017.png
artifacts/ps3/baseline/pair_frames/zone_rush_hit_021.png  artifacts/ps3/final/pair_frames/zone_rush_hit_021.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_000.png  artifacts/ps3/final/pair_frames/zone_rush_hook_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_002.png  artifacts/ps3/final/pair_frames/zone_rush_hook_002.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_003.png  artifacts/ps3/final/pair_frames/zone_rush_hook_003.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_004.png  artifacts/ps3/final/pair_frames/zone_rush_hook_004.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_005.png  artifacts/ps3/final/pair_frames/zone_rush_hook_005.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_006.png  artifacts/ps3/final/pair_frames/zone_rush_hook_006.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_008.png  artifacts/ps3/final/pair_frames/zone_rush_hook_008.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_010.png  artifacts/ps3/final/pair_frames/zone_rush_hook_010.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_015.png  artifacts/ps3/final/pair_frames/zone_rush_hook_015.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_020.png  artifacts/ps3/final/pair_frames/zone_rush_hook_020.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_021.png  artifacts/ps3/final/pair_frames/zone_rush_hook_021.png
artifacts/ps3/baseline/pair_frames/zone_rush_hook_027.png  artifacts/ps3/final/pair_frames/zone_rush_hook_027.png
artifacts/ps3/baseline/pair_frames/zone_rush_idle_000.png  artifacts/ps3/final/pair_frames/zone_rush_idle_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_idle_022.png  artifacts/ps3/final/pair_frames/zone_rush_idle_022.png
artifacts/ps3/baseline/pair_frames/zone_rush_idle_042.png  artifacts/ps3/final/pair_frames/zone_rush_idle_042.png
artifacts/ps3/baseline/pair_frames/zone_rush_idle_060.png  artifacts/ps3/final/pair_frames/zone_rush_idle_060.png
artifacts/ps3/baseline/pair_frames/zone_rush_idle_077.png  artifacts/ps3/final/pair_frames/zone_rush_idle_077.png
artifacts/ps3/baseline/pair_frames/zone_rush_idle_095.png  artifacts/ps3/final/pair_frames/zone_rush_idle_095.png
artifacts/ps3/baseline/pair_frames/zone_rush_idle_115.png  artifacts/ps3/final/pair_frames/zone_rush_idle_115.png
artifacts/ps3/baseline/pair_frames/zone_rush_idle_140.png  artifacts/ps3/final/pair_frames/zone_rush_idle_140.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_000.png  artifacts/ps3/final/pair_frames/zone_rush_jab_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_001.png  artifacts/ps3/final/pair_frames/zone_rush_jab_001.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_002.png  artifacts/ps3/final/pair_frames/zone_rush_jab_002.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_003.png  artifacts/ps3/final/pair_frames/zone_rush_jab_003.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_004.png  artifacts/ps3/final/pair_frames/zone_rush_jab_004.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_006.png  artifacts/ps3/final/pair_frames/zone_rush_jab_006.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_009.png  artifacts/ps3/final/pair_frames/zone_rush_jab_009.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_012.png  artifacts/ps3/final/pair_frames/zone_rush_jab_012.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_013.png  artifacts/ps3/final/pair_frames/zone_rush_jab_013.png
artifacts/ps3/baseline/pair_frames/zone_rush_jab_017.png  artifacts/ps3/final/pair_frames/zone_rush_jab_017.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_000.png  artifacts/ps3/final/pair_frames/zone_rush_jump_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_007.png  artifacts/ps3/final/pair_frames/zone_rush_jump_007.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_008.png  artifacts/ps3/final/pair_frames/zone_rush_jump_008.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_013.png  artifacts/ps3/final/pair_frames/zone_rush_jump_013.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_015.png  artifacts/ps3/final/pair_frames/zone_rush_jump_015.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_019.png  artifacts/ps3/final/pair_frames/zone_rush_jump_019.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_021.png  artifacts/ps3/final/pair_frames/zone_rush_jump_021.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_024.png  artifacts/ps3/final/pair_frames/zone_rush_jump_024.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_027.png  artifacts/ps3/final/pair_frames/zone_rush_jump_027.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_029.png  artifacts/ps3/final/pair_frames/zone_rush_jump_029.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_033.png  artifacts/ps3/final/pair_frames/zone_rush_jump_033.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_036.png  artifacts/ps3/final/pair_frames/zone_rush_jump_036.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_040.png  artifacts/ps3/final/pair_frames/zone_rush_jump_040.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_045.png  artifacts/ps3/final/pair_frames/zone_rush_jump_045.png
artifacts/ps3/baseline/pair_frames/zone_rush_jump_050.png  artifacts/ps3/final/pair_frames/zone_rush_jump_050.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_000.png  artifacts/ps3/final/pair_frames/zone_rush_kick_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_001.png  artifacts/ps3/final/pair_frames/zone_rush_kick_001.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_002.png  artifacts/ps3/final/pair_frames/zone_rush_kick_002.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_004.png  artifacts/ps3/final/pair_frames/zone_rush_kick_004.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_005.png  artifacts/ps3/final/pair_frames/zone_rush_kick_005.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_007.png  artifacts/ps3/final/pair_frames/zone_rush_kick_007.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_008.png  artifacts/ps3/final/pair_frames/zone_rush_kick_008.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_011.png  artifacts/ps3/final/pair_frames/zone_rush_kick_011.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_012.png  artifacts/ps3/final/pair_frames/zone_rush_kick_012.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_015.png  artifacts/ps3/final/pair_frames/zone_rush_kick_015.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_017.png  artifacts/ps3/final/pair_frames/zone_rush_kick_017.png
artifacts/ps3/baseline/pair_frames/zone_rush_kick_021.png  artifacts/ps3/final/pair_frames/zone_rush_kick_021.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_000.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_002.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_002.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_005.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_005.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_006.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_006.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_008.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_008.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_010.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_010.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_015.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_015.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_016.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_016.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_019.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_019.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_024.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_024.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_028.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_028.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_034.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_034.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_037.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_037.png
artifacts/ps3/baseline/pair_frames/zone_rush_roundhouse_049.png  artifacts/ps3/final/pair_frames/zone_rush_roundhouse_049.png
artifacts/ps3/baseline/pair_frames/zone_rush_run_000.png  artifacts/ps3/final/pair_frames/zone_rush_run_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_run_004.png  artifacts/ps3/final/pair_frames/zone_rush_run_004.png
artifacts/ps3/baseline/pair_frames/zone_rush_run_008.png  artifacts/ps3/final/pair_frames/zone_rush_run_008.png
artifacts/ps3/baseline/pair_frames/zone_rush_run_012.png  artifacts/ps3/final/pair_frames/zone_rush_run_012.png
artifacts/ps3/baseline/pair_frames/zone_rush_run_015.png  artifacts/ps3/final/pair_frames/zone_rush_run_015.png
artifacts/ps3/baseline/pair_frames/zone_rush_run_019.png  artifacts/ps3/final/pair_frames/zone_rush_run_019.png
artifacts/ps3/baseline/pair_frames/zone_rush_run_023.png  artifacts/ps3/final/pair_frames/zone_rush_run_023.png
artifacts/ps3/baseline/pair_frames/zone_rush_run_028.png  artifacts/ps3/final/pair_frames/zone_rush_run_028.png
artifacts/ps3/baseline/pair_frames/zone_rush_stance_000.png  artifacts/ps3/final/pair_frames/zone_rush_stance_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_stance_017.png  artifacts/ps3/final/pair_frames/zone_rush_stance_017.png
artifacts/ps3/baseline/pair_frames/zone_rush_stance_031.png  artifacts/ps3/final/pair_frames/zone_rush_stance_031.png
artifacts/ps3/baseline/pair_frames/zone_rush_stance_045.png  artifacts/ps3/final/pair_frames/zone_rush_stance_045.png
artifacts/ps3/baseline/pair_frames/zone_rush_stance_058.png  artifacts/ps3/final/pair_frames/zone_rush_stance_058.png
artifacts/ps3/baseline/pair_frames/zone_rush_stance_071.png  artifacts/ps3/final/pair_frames/zone_rush_stance_071.png
artifacts/ps3/baseline/pair_frames/zone_rush_stance_086.png  artifacts/ps3/final/pair_frames/zone_rush_stance_086.png
artifacts/ps3/baseline/pair_frames/zone_rush_stance_105.png  artifacts/ps3/final/pair_frames/zone_rush_stance_105.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_000.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_000.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_001.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_001.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_002.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_002.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_004.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_004.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_005.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_005.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_006.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_006.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_008.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_008.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_009.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_009.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_013.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_013.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_018.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_018.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_019.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_019.png
artifacts/ps3/baseline/pair_frames/zone_rush_uppercut_025.png  artifacts/ps3/final/pair_frames/zone_rush_uppercut_025.png
```

</details>
