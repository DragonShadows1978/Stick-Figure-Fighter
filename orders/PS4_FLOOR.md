# ORDER PS4 — a floor that behaves (persistent mode)

YOUR WRITABLE TARGET is this worktree, `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps2` — edits, test runs,
renders, captures and clip encoding here are AUTHORIZED. Everything outside it is read-only.

You run in Codex persistent mode. Work toward the plan until every check in it passes, or stop blocked with
evidence. The plan is `docs/PLAN_PS4_FLOOR.md`, sha256 `ae10840bfc3a4d7e71add53e33878c55bf542e33fe962e3d5b07c96ab38bb87b`. It is immutable: never edit, move or replace it.
If it cannot be met as written, stop and say which line and why. Do not go beyond its scope.

Context: PS3 (`orders/PS3_ANIMATION.md`, commit 58d6505) made the live-rig renderer the default; its harness is in
`artifacts/ps3/tools/` and is yours to reuse or copy. Never write under `artifacts/ps1/`, `artifacts/ps2/` or
`artifacts/ps3/`.

## Mechanism & scope
- Measures: the plan's checks F1-F6 (walking off falls, start on the floor, no standing on air, nothing else moves,
  the AI still plays, clip), on display `:2`.
- Mechanism doc: docs/PLAN_PS4_FLOOR.md
- Exercises: `game_engine.py` (`Fighter`, `_apply_physics`, `_handle_platform_collision`, `_check_platform_landing`,
  the stage spawn points), the scripted seeded AI-vs-AI match, the existing tests in `tests/` and the root `test_*.py`.
- Does not cover: everything in the plan's "Does not cover" list.
- Required evidence: under `artifacts/ps4/`: `baseline/` and `final/` per-tick traces and support readings for the 21
  seeds, `final/f1_edges.json`, `f4_prefix.json`, `f5_walkoffs.json`, test logs before and after,
  `final/clip_match.mp4`, and `REPORT.md`.
- Operand census: F1 covers 8 edges (both edges of the main platform and of the three soft platforms in
  `Stage.create_basic`, `game_engine.py:374-379`), each walked off once while idle or walking and once during a move.
  F3, F4 and F5 cover 21 seeded 60-second AI-vs-AI matches on Battlefield (RUSH vs ZONE, `checkpoints/char_variety/rush_policy.npz` and `zone_policy.npz`, the
  setup of `artifacts/ps3/tools/stagekit.py`): seed 20261213 (the
  clips' match) and 20261214 through 20261233; 3600 ticks x 2 fighters each.
- Baseline isolation: the seat records the baseline (traces, support readings, walk-off counts, tests) on the untouched
  game code (58d6505) before any game-code edit; the final numbers come from the same harness and seeds.
- Forbidden configuration: display `:0`; GPU; network; edits to the plan; changing physics constants, platform
  geometry, attacks, the AI or its checkpoints; game engines or frameworks; new compiled code.

## Gates
- F1: for each of the 8 edges x 2 cases (idle/walking, move in progress), a scripted fighter standing on the platform
  moves past its edge: on the first tick its hurtbox no longer overlaps that platform, `grounded` is False, and on
  the following ticks its y increases under gravity until it lands on a platform below or reaches the blast zone;
  an idle or walking fighter is in FALLING, and a move in progress keeps its move. 16 of 16 (plan F1).
- F2: at tick 0 of each of the 21 matches both fighters are grounded with y equal to the main platform top minus
  `FOOT_OFFSET` (550 - 40 = 510) and x over the main platform. 42 of 42 (plan F2).
- F3: support reading over the 21 matches: ticks at which a fighter is grounded and no platform has both its standing
  height (top - `FOOT_OFFSET`, within 1 px) at the fighter's y and horizontal overlap with its hurtbox = 0 of 151,200
  fighter-ticks. Use the rule of the lead probe `artifacts/ps4/lead/f3_probe.py` (reading on the clips' match, BASE:
  P1 830 past an edge plus 539 off standing height, P2 326 plus 70: `artifacts/ps4/lead/f3_probe.txt`) (plan F3).
- F4: for each seed, run the untouched game (58d6505 sources, a pinned copy) and the final game from the same harness
  setup with both fighters placed at y = 510 at tick 0. Let t* be the first tick at which the untouched run has a
  fighter grounded with no platform under it (F3's rule). The per-tick trace rows are identical for every tick before
  t*, and the first differing row is t* itself; with no t*, the whole traces are identical. 21 of 21 seeds (plan F4).
- F5: the 49 checkpoints in `checkpoints/` load and each plays a 600-tick match; report, per seed and in total, stocks
  lost with no damage taken in the 180 ticks before, baseline and final. No bar (plan F5).
- F6: `final/clip_match.mp4`, seed 20261213, 60 seconds, 1280x720 at 60 FPS, the default renderer (plan F6).
- TESTS: every test that passes at BASE still passes; new behaviour has tests. BASE (lead receipt
  `artifacts/ps4/lead/base_tests.log`, command `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests
  test_characters.py test_effects_comprehensive.py test_visual_effects.py`): 96 passed, 9 failed, all 9
  `RuntimeError: Cannot open display: :99`. Leave `test_quick_effects.py` out.
- PLAN: `sha256sum docs/PLAN_PS4_FLOOR.md` equals the hash above at the end.

## Working rules
1. First, write the baseline (21 traces, support readings, walk-off counts, test run) to `artifacts/ps4/baseline/`
   before changing game code. Your harness lives in `artifacts/ps4/tools/` and is used for both baseline and final.
2. Between iterations, append to `artifacts/ps4/ITERATIONS.md`: what changed, what the measurements showed, the next
   step.
3. Display: `DISPLAY=:2` (Xvfb, already running). If X11 is unreachable from your sandbox, say so in the report and
   build the F6 clip from offscreen frames at 60 FPS, as PS3 did; the lead re-records it on `:2`.
4. Lean code: no comments that explain what code does or why; docstrings one line at most. The why goes in a
   `CHANGELOG.md` entry (date, order PS4, what changed) that you put in your final report.
5. The trained checkpoints in `checkpoints/` are read-only inputs.
6. Slips (a missing log, a wrong cwd): record under Deviations in REPORT.md, re-run into a fresh path, continue. Your
   own harness may be repaired at most 5 times before its first gate reading, each repair logged in ITERATIONS.md; no
   repair changes a gate line or the plan. A gate that reads RED is iterated on in game code, per persistent mode. The
   STOP list is exhaustive: the plan cannot be met as written; a forbidden configuration would be needed; an existing
   test that passes at BASE can only pass by breaking a plan line (name both); the checkpoints fail to load at BASE.

## Registration checklist
- L01: gates run `python3`, `python3 -m pytest` and `sha256sum`, all present (BASE test receipt above); `ffmpeg`
  (/usr/bin/ffmpeg) encodes the clip; Xvfb `:2` is running; the edge scripts, support reader, trace recorder, prefix
  comparer, walk-off counter and clip recorder are your code (requirements on new code)
- L07: no form gate: how the falls look is accepted by David from the clip (plan F6)
- L08: n/a (no copied harness is gated as-is: PS3's tools are a starting point you own; every PS4 reading, baseline
  and final, comes from your `artifacts/ps4/tools/`)
- L09: clock files none: F4 compares per-tick trace rows, not files; timer keys from the writer: `grep -n -E
  'elapsed|seconds|time|_us|_ms' <your trace writer>` must show only the game's own `time_remaining` (game ticks)
  inside trace rows, cited in REPORT.md (PS3's writer showed only that key: `artifacts/ps3/REPORT.md` line 119). Per-run
  ids none: masked by key none, excluded n/a (trace rows hold fighter state, projectiles and frame counters only);
  null pair artifacts/ps3/final/trace.jsonl vs artifacts/ps3/lead_x11/m6/trace.jsonl -> pass, file sha256 equal
  (4893b2d3, lead check 2026-12-14). Line 47: "The per-tick trace rows are identical for every tick before t*" and line
  48: "with no t*, the whole traces are identical": compare rule = sha256 of each row's sorted compact JSON, no key masked (the rows hold no clock or run id; the null
  pair above shows two runs of one game give equal rows)
- L10: n/a (no image pipeline is gated)
- L12: changed states: a fighter past an edge now falls, and match start stands at y 510. Pins: tests that place
  fighters at y = 500 (10 px above standing height): `tests/test_adversarial_properties.py:145-146` and
  `test_effects_comprehensive.py:53-54, 113-114, 166-167, 219-220, 286-287, 342-343, 394-395, 452-453` (the latter
  fail at BASE on display `:99`); the first must stay green (TESTS), or STOP per working rule 6
- L14: n/a (no gain gate)
- L15: n/a (no art or shape bar)
- L16: cheapest passes and what excludes them: F3 met by never setting `grounded` (F2 and F4 require grounded fighters
  and identical traces before t*); F3 met by snapping fighters back onto the platform at its edge (F1 requires the
  fall); F1 met only in the scripted harness (F3 reads the AI matches); F4 met by weakening the AI or physics so no
  fighter reaches an edge (forbidden configuration: AI and physics constants are read-only); falls that measure well
  but look wrong (David's look on F6)
- L16 calibration: seat step baseline; stand-ins built wholesale and cheapest: n/a (F1-F4 are readings, not defect
  counts); look control n/a; arms n/a (no product setting moved); references: BASE must miss F1 (no fall at any edge),
  F2 (y 500 at tick 0) and F3 (lead probe above), gated at the baseline step on the BASE run, STOP on pass
- L16 delivered: F1-F4 read from the delivered game's own state each tick; model reading none; disagreements listed
  in artifacts/ps4/REPORT.md
- L17: none: David reviews before merge
- L18: shipped default: the fix is unconditional; no option
- L30: no lead receipt holds the BASE traces; they are bound by reproduction: you record them in
  `artifacts/ps4/baseline/` before any edit, and F4's untouched arm is re-run from the pinned 58d6505 copy
- L40: none outside the lists (lead BASE receipts: `artifacts/ps4/lead/base_status.txt` shows only the new plan
  untracked outside artifacts and logs); your harnesses write under `artifacts/ps4/`
- L41: mutants are replays into the F3 reader and the F4 comparer before their final readings: one final trace with
  one grounded tick moved 30 px past an edge (F3 must count 1), and one with a row changed before t* (F4 must fail);
  show each reader's count lines; no other test or mutant is relied on
- L69: per-tick game state -> the untouched 58d6505 copy started at y 510 (F4); excluded from TESTS. Test outcomes ->
  BASE receipt `artifacts/ps4/lead/base_tests.log` (TESTS); excluded from F4
- L174: the lead probe `artifacts/ps4/lead/f3_probe.py` (F3's rule) reads a hand-made 4-tick trace covering the new
  input kinds (on the main platform, on a soft platform, in the gap at soft-platform height, off standing height,
  airborne past an edge, hurtbox still overlapping at the edge, on the top platform) -> P1 0 past an edge and 1 off
  standing height (tick 2), P2 2 past an edge in 1 episode, exactly as built (`artifacts/ps4/lead/l174_f3_hand.jsonl`,
  `l174_f3_hand.txt`); every other instrument is the seat's new code (L01)
- L56: slips and harness repairs as in working rule 6; the STOP list there is exhaustive
- L57: raster outputs: the game window frames on `:2` and `final/clip_match.mp4`; covered by David's look
- L149: n/a (no bar is justified by a quoted measured value: 0 is the plan's; 510, 8 edges and 49 checkpoints are
  geometry and censuses; the lead probe numbers are BASE references that must read RED)
- L179: gitignored test inputs: provisioned from /home/vader/Stick Figure Fighter by sha-checked copy (tests/,
  checkpoints/, rde_data/, replays/; artifacts/ps2/lead/inputs_check.txt, 119 files identical; PS3 re-verified all
  119); expected missing-receipt failures: none

## House rules
- No deletes: never rm, rmdir, unlink, git rm, git clean, truncate or shred anything. To retire a file, leave it and
  list it in the report.
- No git commands; the lead commits. No subagents. Do not idle on monitors.
- Never walk `/`, `/mnt` or `/mnt/Shared`; search only inside this worktree.
- Report honestly: a check that fails is RED with its numbers, never rounded into a pass.

## Done
Your final message gives, verbatim: the F1-F6/TESTS/PLAN gate lines with their numbers (baseline -> final), the F5
walk-off table, the clip path, the CHANGELOG entry, and `PS4 DONE` or `PS4 BLOCKED: <reason>`.
