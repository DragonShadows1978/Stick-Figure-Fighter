# ORDER PS5_G — a walk with a skeleton's weight, drawn in sticks (persistent mode)

YOUR WRITABLE TARGET is this worktree, `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps5g` (branch `ps5g`) —
edits, test runs, renders, captures on `:2` and clip encoding here are AUTHORIZED. Everything outside it is read-only.

Work toward the plan's W checks until every one passes, or stop blocked with evidence. The plan is
`docs/PLAN_PS5_WALK.md`, sha256 `8b0f1bcbb450471668c405064dcf93b1f544ed322657773879d9187e9aebace9`. It is immutable:
never edit, move or replace it. If it cannot be met as written, stop and say which line and why. Your part is W1-W7.
P1, P2 and T1-T4 belong to another seat in another worktree, so `game_engine.py`, `characters.py`, the training code and
`checkpoints/` are read-only to you.

David's words are the goal; read them in the plan first. In short: today the fighters float and glide. He wants the
walk "far more smooth and animated", with sticks instead of a bone skeleton, but with "the physicality of the stick
figure of a skeleton type movement".

Context:
- PS3 (`orders/PS3_ANIMATION.md`, 58d6505) made the live-rig renderer the default: `fighter_rig.py` (port of
  `Full_Assets/rig.js`), `fighter_animation.py` (`Animator`: blends, eased turns, distance-driven gait),
  `fighter_art.py` (`FighterArt.draw`: tapered limbs, joint caps, outline, shadow, smear). Its harness is in
  `artifacts/ps3/tools/` (capture, stagekit, the D3 pacing harness), yours to copy.
- Lead diagnosis (plan): 90% of on-ground travel happens during attacks. The game carries walking speed through a move
  (up to about 88 px for a forward tilt) while the legs hold an attack pose. Walking starts and stops in one tick.
  PS3's distance gait only runs in the WALKING and RUNNING states.
- Never write under `artifacts/ps1/` through `artifacts/ps4/` or `artifacts/ps5/` (the other seat's). Yours is
  `artifacts/ps5_walk/`.

ID reuse: PS5_PT and PS5_G are two parallel orders under the one plan PS5 (sibling PS5_PT)

## Mechanism & scope
- Measures: the plan's W1 (sticks on a skeleton), W2 (planted feet), W3 (weight, reported), W4 (starts, stops and
  turns step), W5 (attacks keep rig poses above the pelvis), W6 (smoothness) and W7 (clips).
- Mechanism doc: docs/PLAN_PS5_WALK.md
- Exercises: a new gait animator (a new module, for example `fighter_gait.py`) that produces the same joint set
  `FighterArt.draw` paints; the renderer's default pose source; the seeded match and a scripted walk reel on `:2`.
- Does not cover: P1-P2 and T1-T4 (the physics fix and retraining); everything in the plan's "Does not cover" list.
- Required evidence: under `artifacts/ps5_walk/`: `baseline/` and `final/` gait readings on the seeded match;
  `w2_contacts.json`; `w3_weight.json`; `w4_events.json`; `w5_upper_body.json`; `w6_pacing/`; the clips in `clips/`;
  test logs; and `REPORT.md`.
- Operand census:
  - W2-W5 use the seeded 60-second match on Battlefield: RUSH vs ZONE, seed 20261213, the shipped char_variety
    policies, 3600 ticks x 2 fighters, PS3 rematch semantics, on this branch's physics (which still glides).
  - The walk reel covers each of the four characters (RUSH, ZONE, GRAB, FLEX) under scripted input: walk, run, start
    from idle, stop, turn, and come out of a forward tilt started from walking.
- Baseline isolation: before changing any renderer code, record the gait readings (W2 contact drift and planted
  share, W3 metrics) of the current default renderer on the seeded match into `artifacts/ps5_walk/baseline/`.
- Forbidden configuration: display `:0`; network; the GPU; edits to the plan, `game_engine.py`, `characters.py`,
  training code or `checkpoints/`; editing or deleting PS3's `Animator`, or any existing test; lowering resolution,
  frame rate or visual features to meet W6; game engines or frameworks; new compiled code.

## Gates
- W1: the default renderer draws each fighter as tapered sticks with joint caps over pelvis, spine, neck, head, thigh,
  shin, upper arm and forearm, with no bone or skull art. On every drawn frame of the seeded match, every knee bends
  forward of its hip-ankle line and every elbow bends the natural way (a signed-angle check per frame). 0 violations
  out of all drawn frames.
- W2: on the seeded match, a foot is "planted" from the frame it touches the ground line until it lifts. While
  planted, its world position drifts at most 1 px. At least 95% of on-ground body travel (pelvis x distance while
  grounded) happens with at least one foot planted. Both are read per fighter from the drawn joints.
- W3: report, per character, at walk and run speed: pelvis bob (peak-to-peak px per step), stance-knee flexion range
  (degrees), arm-leg swing phase (degrees), torso lean against acceleration. No bar; David judges the look.
- W4: in the reel, every start from idle shows a weight shift before the first foot lifts; every stop ends with a
  settling step (a final plant within 12 frames of the body's speed reaching 0); every turn plants and pivots over at
  least 3 frames (PS3 M3). Counted per event: all events pass.
- W5: during attacks on the seeded match, outside PS3's blend windows, the joints above the pelvis relative to the
  pelvis equal `fighter_rig.pose_at(move, phase)` within 0.01 rig units.
- W6: PS3 D3's bars on PS1's harness, seed and window size, on `:2`: present interval p50 16.7 ms +/- 1 ms, p99 <= 20
  ms, at most 1% of frames over 33.3 ms. Each reading records the 1-minute load average. A reading taken while the
  current renderer (the control, same window) also misses the bars is "loaded, deferred" and not RED; the lead
  re-reads it at a quiet window, as PS3.
- W7: clips in `artifacts/ps5_walk/clips/`, recorded from the game on `:2`, 1280x720 at 60 FPS, each with Current
  (2ac8a88's default renderer) and Proposed side by side and labelled exactly "Current" and "Proposed":
  - `match_seed20261213.mp4`: the seeded 60-second match;
  - `walk_reel.mp4` and `walk_reel_quarter.mp4`: the reel at normal and quarter speed.
- FLAGS: a command-line flag restores PS3's `Animator` as the pose source (report its name). `--sprites` and
  `--procedural` work as before.
- TESTS: every test that passes at BASE still passes; new behaviour has tests. BASE (lead receipt
  `artifacts/ps5/lead/base_tests.txt`; command `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests
  test_characters.py test_effects_comprehensive.py test_visual_effects.py`): 126 passed and 11 failed. Nine of the
  failures are `Cannot open display: :99`. The other two are `tests/test_ps1.py::test_interpoll_tap_acts_once_and_late_events_do_not_extend_a_press` and
  `tests/test_ps3.py::test_command_line_renderer[args2-procedural]`, timing flakes under load 22 that pass alone in 2 of 3
  runs (`artifacts/ps5/lead/base_two_alone.txt`). A failure of those two that passes when re-run alone (up to 2
  re-runs) is reported, not RED. `tests/test_ps3.py` must pass unchanged: its default case expects the `rig` paint
  path (`FighterArt.draw`), so the new gait feeds `FighterArt`.
- PLAN: `sha256sum docs/PLAN_PS5_WALK.md` equals the hash above at the end.

## Working rules
1. First, record the baseline (Baseline isolation) before changing renderer code. Your harness lives in
   `artifacts/ps5_walk/tools/` and is used for both baseline and final.
2. Look at your own frames. Render stills and short sequences of the walk and the reel and view them (the Read tool
   shows PNGs). Iterate on the look as well as the numbers. Append each iteration to `artifacts/ps5_walk/ITERATIONS.md`:
   what changed, what the readings and your own look showed, the next step.
3. Display: `DISPLAY=:2` (Xvfb, already running, owned by the lead). Never `:0`.
4. Lean code: no comments that explain what code does or why; docstrings one line at most. The why goes in a
   `CHANGELOG.md` entry (date, order PS5_G, what changed) that you put in your final report.
5. Slips (a missing log, a wrong cwd): record under Deviations in REPORT.md, re-run into a fresh path, continue. Your
   harness may be repaired at most 5 times before its first gate reading, each repair logged in ITERATIONS.md; no
   repair changes a gate line or the plan. A gate that reads RED is iterated on in renderer code. The STOP list is
   exhaustive:
   - the plan cannot be met as written;
   - a forbidden configuration would be needed;
   - an existing test that passes at BASE can only pass by breaking a plan line (name both);
   - the baseline already meets W2 (the diagnosis would not hold);
   - PS3's own WALKING and RUNNING frames at baseline drift more than 1 px while planted (W2's bar would not sit
     between the defect and the natural family; L15).
6. Long commands (captures, pacing runs, the test suite) run in the foreground with an explicit Bash timeout of up to
   600000 ms. Never start background jobs you then poll.

## Registration checklist
- L01: gates run `python3`, `python3 -m pytest` and `sha256sum`, all present (BASE test receipt `artifacts/ps5/lead/base_tests.txt`); `ffmpeg` (/usr/bin/ffmpeg) encodes the clips; Xvfb `:2` is running (the lead's, pid 2331197); PS3's capture, stagekit and pacing tools exist in `artifacts/ps3/tools/`; the joint readers, contact detector, reel script and side-by-side compositor are your code (requirements on new code)
- L03: W2's 95% is over on-ground travel only (pelvis x distance while grounded; airborne travel is excluded), which the gait can act on in every grounded state; the residual (for example grounded knockback skids) is reported by state, not gated; no coupled budgets
- L07: form gates: W1's joint-bend check per drawn frame, W2's contact drift and planted share, W4's per-event counts; W3's weight metrics are reported; the look is David's from W7
- L15: defect family: the current renderer on all on-ground travel (baseline step; it must miss W2, STOP otherwise); natural family: PS3's own WALKING and RUNNING frames, where M5 already ties the stride to distance (`tests/test_ps3.py:57`), read at baseline (STOP if they drift more than 1 px). The bar sits between the two. No outline feature is added to move a measure
- L43: natural family source: the new gait's own development frames. Before W2's first reading on the match, probe planted-foot drift on your first working gait over the reel's walk and run segments and report it; PS3's WALKING frames are a secondary reference only. The 1 px bar is a contact definition (a planted foot does not move) with rendering tolerance, not a value carried from an earlier product
- L16: cheapest passes and what excludes them: feet pinned by freezing the legs while the body slides (W2's planted share needs the body to travel over a planted foot, and W3/W4 report steps and plants); a gait only in WALKING (W2 reads all on-ground travel, attacks included); sticks drawn but rigid, with no bob, knee give or arm swing (W3 reports them, and the look is David's); smoothness met by dropping detail (Forbidden configuration)
- L16 calibration: references: BASE must miss W2 (baseline step, STOP on a pass); look control: David on the W7 Current/Proposed clips
- L17: none: David reviews before merge
- L18: shipped default: the new gait is the default pose source; PS3's Animator stays behind FLAGS' flag
- L30: no lead receipt holds the gait baseline; it is bound by reproduction (baseline step). The PLAN hash is in `artifacts/ps5/lead/plan.sha256` (line 1)
- L34: seat Claude Agent-tool subagent (opus55-high); X11 `:2` is reachable from the lead's shell; no GPU -> none staged for the lead
- L38: inherited pins: `tests/test_ps3.py:22-45` expects the default paint path `rig` (`FighterArt.draw`) and the `--sprites`/`--procedural` paths; `:57` onward pin PS3's `Animator` (distance phase, blends, turns, flashes, freeze, smear, stride). The new gait feeds `FighterArt`, and `Animator` stays unchanged, so all stay green unchanged (TESTS), or STOP per working rule 5
- L40: default writes: PS3's `stagekit.py:21` roots its outputs at `artifacts/ps3`, so your copies in `artifacts/ps5_walk/tools/` must point at `artifacts/ps5_walk/` (grep your copies for `artifacts/ps3` before the first run and list the hits in REPORT.md); pytest runs with `-p no:cacheprovider` and `PYTHONDONTWRITEBYTECODE=1`; everything is inside the writable worktree
- L47: BASE TESTS `126 passed, 11 failed` is `artifacts/ps5/lead/base_tests.txt`; the two flakes passing alone 2 of 3 are `artifacts/ps5/lead/base_two_alone.txt`; the inputs (122 files) are `artifacts/ps5/lead/inputs_check.txt`. "must pass unchanged" names `tests/test_ps3.py`, which is inside that BASE run
- L56: slips and harness repairs as in working rule 5; the STOP list there is exhaustive
- L64: the gates run the game, the tests and your harness inside this worktree on `:2`; none reads `~/.claude/projects/`, `*.key` or RCFT files
- L104: W2's units: drift is per planted contact (max over its frames; every contact must pass); the 95% share is per fighter over the whole seeded match (two fighters, each must pass); W1 is per drawn frame per joint; W4 per reel event
- L124: timing assertions in TESTS's suite: lead grep `grep -n -E "perf_counter|monotonic\(\)|time\.time\(\)|timeout=" tests/*.py test_characters.py test_effects_comprehensive.py test_visual_effects.py` -> 2 lines (`test_characters.py:150`, `:164`, an elapsed print). BASE load 22 at the lead's run; 3 BASE runs of the two flaky rows (2 pass). Rule: re-run alone up to 2 times for those two rows (TESTS); W6 is deferred when the control also misses under load
- L126: n/a (no live run writes to roots the suites read: the other PS5 seat trains in its own worktree; display tests open their own windows on `:2`)
- L174: PS3's D3 harness reads the PS3 renderer on `:2` -> p50 16.67 ms, p99 18.25 and 18.05 ms, 1 and 2 of 3600 over 33.3 ms at a quiet window (SystemOps ledger volume 1, line 37227; `artifacts/ps3/REPORT.md:18` offscreen). The new case is another pose source behind the same painter; your baseline step runs the copied harness on the current renderer before any change
- L179: gitignored test inputs: provisioned from `WorkTree/sff_wt_ps2` by copy and checked (122 files, aggregate sha256 4752167f…, equal in ps2, ps5pt and ps5g: `artifacts/ps5/lead/inputs_check.txt`); expected missing-receipt failures: none

## House rules
- No deletes: never rm, rmdir, unlink, git rm, git clean, truncate or shred anything. To retire a file, leave it and
  list it in the report.
- No git commands; the lead commits. No subagents. No formatters.
- Never walk `/`, `/mnt` or `/mnt/Shared`; search only inside this worktree. Never read `~/.claude/projects/`, `*.key`
  files or anything named RCFT. Never signal a process you did not start.
- Report honestly: a check that fails is RED with its numbers, never rounded into a pass.

## Done
Your final message gives, verbatim: the W1-W7, FLAGS, TESTS and PLAN gate lines with their numbers (baseline ->
final), the W3 table, the clip paths, the flag name, the CHANGELOG entry, and `PS5_G DONE` or
`PS5_G BLOCKED: <reason>`.
