# ORDER PS5_G_A2 — W4: a stop inside an attack takes its closing step on time

Follows: PS5_G_STICK_SKELETON_WALK.md
ID reuse: PS5_PT, PS5_G, PS5_I and their amendments are orders under the one plan PS5

YOUR WRITABLE TARGET is `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps5ga2` (branch `ps5ga2`, from ps2 at the
commit carrying this order). Edits there are AUTHORIZED in `fighter_gait.py`, `gait_tuning.py` and
`tests/test_ps5_walk.py` (new rows only). Captures on `:2` and receipts go under `artifacts/ps5_ga2/`. Everything
else is read-only, including the plan, ruling R1, game code, `fighter_art.py`, `fighter_animation.py`,
`fighter_rig.py`, the other tests and the checkpoints.

**Case.** PS5_I (`artifacts/ps5_final/`, ps2 20e36a5) read W4 stops at 16/20 on the merged game. The four misses are
the reel's `out_of_tilt` stop for RUSH, ZONE, GRAB and FLEX: the final plant lands 15, 16, 24 and 16 frames after the
body's speed reaches 0, and the bar is 12 (plan W4; PS5_G Gates). Under P1 the body stops inside the forward tilt,
held by friction, and the gait takes its closing step only after the attack ends. On the old physics, where the body
slid past the end of the attack, the offsets were 8, 9, 8 and 7.

## Required
1. When the body's speed reaches 0 while an attack is playing, the legs take the settling step within 12 frames, as
   on any other stop. W2 lets the legs step during attacks, and W5 keeps everything above the pelvis on the rig's
   attack pose. The step may land during the attack.
2. Nothing else regresses. On the merged game, with PS5_I's harness (`artifacts/ps5_final/tools/`, copied), these
   stay as PS5_I read them:
   - W1: 0 violations;
   - W2: drift at most 1 px, planted share at least 0.95 per fighter;
   - W4: starts 20/20 and turns 20/20;
   - W5: 0 frames over 0.01.
   W4 stops must now read 20/20.
3. New rows in `tests/test_ps5_walk.py`, one per character: a stop inside a forward tilt started from a walk plants
   its closing step within 12 frames of the body's speed reaching 0.

## Gates
- G0: on the untouched worktree, PS5_I's W4 reader on the reel gives stops 16/20, with the four `out_of_tilt` misses
  (`artifacts/ps5_ga2/g0_w4.json`).
- G1: after the change, W1, W2, W4 and W5 on the seeded match and the reel: W4 20/20 for starts, stops and turns, and
  the rest as Required 2.
- TESTS: `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests test_characters.py test_effects_comprehensive.py test_visual_effects.py`.
  Expected: 9 `Cannot open display: :99` failures only, plus the new rows passing. Timing class as PS5_I: a failure
  whose message shows a wall-clock bound, an FPS bar or a refused `:2` connection is re-run alone, up to 2 times, and
  counts as passed if a re-run passes. Lead census: 2 `time.time()` lines plus `test_headless_match`'s FPS bar (PS5_I
  registration).
- CLIP: `artifacts/ps5_ga2/clips/walk_reel_quarter.mp4`, Current | Proposed as PS5_I, with Proposed on this branch.
- PLAN and RULING hashes unchanged.

## Mechanism & scope
- Measures: W4 stops on the merged game, and no regression in W1, W2, W4 starts and turns, or W5.
- Mechanism doc: docs/PLAN_PS5_WALK.md
- Exercises: the gait during attacks on the fixed physics.
- Does not cover: W6 (the lead reads it at a quiet window); the look (David's; his Ember answer may add changes);
  arms, run flight phase and attack stance (reported weak spots, not in scope).
- Required evidence: sha256 of the changed files before and after; G0, G1, TESTS and CLIP receipts with exit codes;
  the full diff.
- Operand census: the four `out_of_tilt` stop events (PS5_I `w4_events.json`); the seeded match and the reel as
  PS5_I.
- Baseline isolation: G0 on the untouched worktree.
- Forbidden configuration: changing W4's 12-frame bar or its reader; editing game code, the painter or PS3's
  Animator; lowering resolution, frame rate or features; skip, xfail or deselect.

## House rules
No deletes (leave and list). No git except read-only `git diff`/`git status`. No subagents. No formatters. No network.
Display `:2` only. Never walk `/` or `/mnt`; never read `~/.claude/projects/`, `*.key` files or anything named RCFT.
Never signal a process you did not start. Long commands in the foreground with an explicit timeout of up to 600000 ms.
If the Bash write guard blocks a redirect, write receipts with the Write tool or a Python runner and say so.

## Done
Your final message gives, verbatim: the sha256s before and after; G0, G1 (each W line, PS5_I -> now), TESTS with any
timing re-runs, and CLIP with its path; the full diff; a CHANGELOG.md entry; numbered deviations; and `PS5_G_A2 DONE`
or `PS5_G_A2 BLOCKED: <reason>`.

## Registration checklist
- L01: the gates run `python3`, `python3 -m pytest` and `ffmpeg`, all present; Xvfb `:2` is running; PS5_I's harness exists at `artifacts/ps5_final/tools/`
- L07: form gates: W1's bend check, W2's drift and planted share, W4's per-event counts; the look is David's
- L16: cheapest passes: loosening the W4 reader or its bar (Forbidden configuration); faking a plant by snapping a foot without a step (W2's drift at most 1 px, and W1's natural bends); dropping the attack pose to free the legs (W5 0 over 0.01)
- L16 calibration: references: G0 must show 16/20 with the four out_of_tilt misses (PS5_I); STOP if G0 does not reproduce
- L17: none: David reviews before merge
- L34: seat Claude Agent-tool subagent (opus55-high); X11 `:2` reachable; no GPU -> none staged for the lead
- L40: default writes: PS5_I's copied harness roots its outputs at `artifacts/ps5_final/` (its `stagekit.py:22`); the copy in `artifacts/ps5_ga2/tools/` must point at `artifacts/ps5_ga2/` (grep the copy for `ps5_final` before the first run and list the hits); pytest runs with `-p no:cacheprovider`; everything is inside the writable worktree
- L57: raster outputs: the game window frames on `:2` and `artifacts/ps5_ga2/clips/walk_reel_quarter.mp4`; covered by David's look (his PS5 Ember look question names the reel and match clips he saw)
- L64: the gates run the merged game, the test suite and the copied harness inside the worktree on `:2`; none reads `~/.claude/projects/`, `*.key` or RCFT files
- L104: units: W4 per reel event (20 stops, all must pass); W2 share per fighter over the seeded match; W2 drift per planted contact; W1 per drawn frame per joint; W5 per attack frame
- L47: PS5_I's W4 16/20 and its offsets are `artifacts/ps5_final/w4_events.json` (ps2 20e36a5); BASE TESTS is `artifacts/ps5/lead/base_tests.txt`
- L56: (a) slips: record under Deviations, re-run into a fresh path, continue. (b) at most 3 repairs to the copied harness, each listed. STOP list (exhaustive): G0 not reproducing; a forbidden configuration needed; a W1, W2 or W5 regression that the gait cannot avoid (report it); a non-timing test failure that is not new code's
- L124: timing assertions in TESTS's suite: as PS5_I (2 lines plus the FPS bar); BASE load 22-27 today; rule: re-run alone up to 2 times
- L127: Claude seat: the final message is the report
- L179: gitignored test inputs: the lead provisions checkpoints/, rde_data/, replays/ and the ignored tests from sff_wt_ps2 by copy and checks them (aggregate sha256 listed in `artifacts/ps5_ga2/inputs_check.txt`)
