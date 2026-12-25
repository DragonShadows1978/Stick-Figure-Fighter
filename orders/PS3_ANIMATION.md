# ORDER PS3 — animation that looks good (persistent mode)

YOUR WRITABLE TARGET is this worktree, `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps2` — edits, test runs,
renders, captures and clip encoding here are AUTHORIZED. Everything outside it is read-only.

You run in Codex persistent mode. Work toward the plan until every check in it passes, or stop blocked with
evidence. The plan is `docs/PLAN_PS3_ANIMATION.md`, sha256 `7d61646cb3c6010437ac00751fcf874227b6ecc2c53400573852684aa533854c`. It is immutable: never edit, move or
replace it. If it cannot be met as written, stop and say which line and why. Do not go beyond its scope.

Context: order PS2 (`orders/PS2_PROCGEN_FIDELITY.md`) was stopped by the lead after David looked at the current clips;
PS3 supersedes it. The PS2 seat left `fighter_rig.py` (a Python port of the rig, not yet wired into the game) and a
harness in `artifacts/ps2/tools/` (commit be48562). They are yours to keep, change or replace. Never write under
`artifacts/ps1/` or `artifacts/ps2/`.

## Mechanism & scope
- Measures: the plan's checks M1-M6 (rig poses, no pops, turns, no strobing or jitter, feet, same game) and D1-D4
  (detail, default on, pacing with the new art, clips), on display `:2`.
- Mechanism doc: docs/PLAN_PS3_ANIMATION.md
- Exercises: the game in this worktree (main.py, renderer.py, sprite_system.py, art_surface.py, game_engine.py,
  fighter_rig.py), the reference rig `Full_Assets/rig.js` and `Full_Assets/animations.js` (run under `node` as the M1
  reference), the scripted seeded AI-vs-AI match, the existing tests in `tests/` and the root `test_*.py`.
- Does not cover: everything in the plan's "Does not cover" list.
- Required evidence: under `artifacts/ps3/`: `baseline/` and `final/` pacing JSON (all present intervals, p50, p99,
  share over 33.3 ms), the before/after per-tick trace hashes, `final/m1_parity.json`, and for the seeded match per
  fighter-frame: the drawn joints (rig units, pelvis-relative), facing scale, tint/opacity and shake offset
  (`baseline/motion.jsonl`, `final/motion.jsonl`), with `m2.json`, `m3.json`, `m4.json` readings for both; test logs
  before and after; before/after sheets (PNG) for every pair; `final/clip_match.mp4`, `final/move_reel.mp4`; and
  `REPORT.md`.
- Operand census: M1 covers all 12 moves in `animations.js` (lead probe `artifacts/ps2/lead/node_rig_probe.txt`: 12
  moves), 72 times each (8 reference sample times plus 64 evenly spaced). M2-M4 cover every fighter-frame of the
  seeded match (3600 ticks x 2 fighters = 7200). The sheets and the move reel cover PS1's 44 move x palette pairs
  (`artifacts/ps1/final/g2.json`, key `pairs`, 44 entries).
- Baseline isolation: the seat measures and saves the baseline (pacing, trace, motion record, M2-M4 readings, tests)
  on the untouched game code (identical to `ps1` 74ac8aa; `fighter_rig.py` is not imported by the game at be48562)
  before any game-code edit; the final numbers come from the same harness, seed and window size.
- Forbidden configuration: display `:0`; GPU; network; lowering resolution, frame-rate target or visual features to
  meet D3; edits to the plan; game engines or frameworks; new compiled code; `node` or `ffmpeg` inside the game;
  changing game state, timers or AI to meet M2-M5.

## Gates
- M1: max joint error of `fighter_rig.py` against `rig.js` under `node` <= 0.01 rig units over 12 moves x 72 times;
  and every drawn skeleton outside a blend window is within 0.01 rig units of the port's pose for that tick's phase
  (plan M1).
- M2: T = the largest per-tick step of any pelvis-relative joint inside the 12 rig tracks played at the game's timing
  (computed by your harness from `fighter_rig.py` and the game's move timing; report T and how it was computed).
  Over the 7200 fighter-frames, the largest pelvis-relative joint step between consecutive drawn frames <= T; blend
  windows longer than 8 frames = 0 (plan M2).
- M3: facing changes drawn as an instant mirror (horizontal scale from +1 to -1, or back, in one frame) = 0; every
  turn spans at least 3 frames (plan M3).
- M4: largest per-frame change of a fighter's tint or opacity <= 0.25 of its full range; largest per-frame move of
  the hit-freeze shake offset <= 3 px (plan M4).
- M5: a test shows the walk and run phase advance per tick equals the ground distance moved that tick divided by the
  stride length of the rig's run track; report the stance-foot slip in the seeded match, baseline and final (plan
  M5).
- M6: per-tick fighter-state trace hashes of the seeded headless match equal the baseline's, 3600 of 3600, and the
  whole-trace sha256 is equal (plan M6).
- D3: present interval p50 16.7 ms +/- 1 ms, p99 <= 20 ms, at most 1% of frames over 33.3 ms, per run, with the new
  renderer on (plan D3).
- TESTS: every test that passes at BASE still passes; new behaviour has tests. BASE (lead receipt
  `artifacts/ps2/lead/base_tests.log`, command `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests
  test_characters.py test_effects_comprehensive.py test_visual_effects.py`): 71 passed, 9 failed. All 9 fail with
  `RuntimeError: Cannot open display: :99` (8 in test_effects_comprehensive.py, 1 in test_visual_effects.py); you may
  change only their display choice to read `$DISPLAY`, and then they join the gate. Leave `test_quick_effects.py` out
  (no `vision_tool` module).
- PLAN: `sha256sum docs/PLAN_PS3_ANIMATION.md` equals the hash above at the end.

## Working rules
1. First, write the baseline (pacing, seeded trace, motion record, M2-M4 readings, test run) to
   `artifacts/ps3/baseline/` before changing game code. Your harness lives in `artifacts/ps3/tools/` and is used for
   both baseline and final.
2. Between iterations, append to `artifacts/ps3/ITERATIONS.md`: what changed, what the measurements showed, the next
   step.
3. Display: `DISPLAY=:2` (Xvfb, already running). If X11 is unreachable from your sandbox, say so in the report,
   render offscreen to arrays and PNGs, and build the D4 clips from offscreen frames at 60 FPS; D3 then states that it
   was measured offscreen. The lead re-runs D3 and re-records the clips on `:2`.
4. Flags: the new renderer is the default; `--sprites` gives PS1's 8-frame renderer and `--procedural` the line
   renderer. Each flag has a test.
5. Lean code: no comments that explain what code does or why; docstrings one line at most. The why goes in a
   `CHANGELOG.md` entry (date, order PS3, what changed) that you put in your final report.
6. The trained checkpoints in `checkpoints/` load and play; they are read-only inputs.
7. Slips (a missing log, a wrong cwd): record under Deviations in REPORT.md, re-run into a fresh path, continue. Your
   own harness may be repaired at most 5 times before its first gate reading, each repair logged in ITERATIONS.md; no
   repair changes a gate line or the plan. A gate that reads RED is iterated on in game code, per persistent mode. The
   STOP list is exhaustive: the plan cannot be met as written; a forbidden configuration would be needed; neither X11
   on `:2` nor offscreen rendering works; `node` cannot run the reference rig; the checkpoints fail to load at BASE.

## Registration checklist
- L01: gates run `python3`, `python3 -m pytest`, `node` and `sha256sum`, all present (BASE test receipt above; `node`
  ran the reference rig in `artifacts/ps2/lead/node_rig_probe.txt`); `ffmpeg` (/usr/bin/ffmpeg) encodes the clips;
  Xvfb `:2` is running; the parity runner, motion recorder, M2-M4 readers, pacing harness, trace recorder, sheet
  builder and clip recorder are your code (requirements on new code).
- L07: no form gate: the look of D1 and of the motion is accepted by David from the before/after sheets and clips
  (plan D1, D4)
- L08: n/a (no copied harness is gated as-is: the PS2 seat's tools are a starting point you own; every PS3 reading,
  baseline and final, comes from your `artifacts/ps3/tools/`)
- L09: clock files none: M6 compares per-tick sha256 values of trace rows, not files; timer keys from the writer:
  `grep -n -E 'elapsed|seconds|time|_us|_ms' <your trace writer>` must show only the game's own `time_remaining`
  (game ticks) inside trace rows, cited in REPORT.md. Per-run ids none: masked by key none, excluded n/a (trace rows
  hold fighter state, projectiles and frame counters only); null pair artifacts/ps1/final/trace.json vs
  artifacts/ps1/lead_recheck/trace.json (PS1 worktree) -> pass, 3600 of 3600 ticks and trace_sha256 equal (lead
  check 2026-12-13). Line 34: compare rule `git diff --stat 74ac8aa be48562 -- . ':!artifacts' ':!logs' ':!orders'
  ':!docs'` lists only `fighter_rig.py` (lead check), and no game module imports it at be48562.
- L10: n/a (no image pipeline with deterministic and adaptive stages is gated; "palette" is a sprite colour set)
- L14: n/a (no gain gate; '+1' at line 48 is a horizontal scale)
- L15: n/a (no art or shape bar; M1/M2 are joint-position bars, M4 tint and pixel steps, D3 frame timings)
- L16: cheapest passes and what excludes them: M2 met by freezing or slowing poses (M1 requires the rig's pose outside
  blend windows, and windows over 8 frames count against M2); M2 met by blending everything forever (same); M3 met by
  hiding the fighter during turns (M4 caps opacity steps at 0.25 per frame); M4 met by deleting flashes or shake (a
  lowered visual feature: forbidden configuration); M5 met by slowing the run cycle (the test binds phase to distance
  and the rig's stride); D3 met by dropping detail (forbidden configuration); motion that measures well but looks bad
  (David's look); a sheet that shows the reference twice (each cell is cut from a game frame capture whose path the
  report lists).
- L16 calibration: seat step baseline; stand-ins built wholesale and cheapest: n/a (M1-M4 are readings, not defect
  counts); look control n/a; arms n/a (no product setting moved); references: BASE must miss M2 (it snaps between
  moves; PS2 BASE read worst 68 rig units against the rig), M3 (instant mirrors) and M4 (on/off every 4 frames,
  `renderer.py:1479`; +/-3 px every frame, `renderer.py:1506`), gated at the baseline step on the BASE run, STOP on
  pass
- L16 delivered: M1-M4 read from the renderer's draw inputs on the delivered game in the seeded match; D3 by
  wall-clock timestamps of real X11 presents on `:2`; model reading none; disagreements listed in
  artifacts/ps3/REPORT.md
- L17: none: David reviews before merge
- L18: shipped default: the new renderer (D2); `--sprites` and `--procedural` are the options. David's requirement is
  the default, so there is nothing to tell him about an option.
- L30: no lead receipt holds the BASE trace hash; it is bound by reproduction: you record it in
  `artifacts/ps3/baseline/` before any edit, and the final trace is compared with that file
- L40: none outside the lists (lead BASE test run, `artifacts/ps2/lead/base_status_after_tests.txt`: only the lead's
  log and the gitignored inputs appeared); your harnesses write under `artifacts/ps3/`
- L41: mutants are replays of the final motion record into the M2-M4 readers before their final readings: one
  fighter-frame's wrist moved by T + 1 rig units (M2 must fail), one turn mirrored in a single frame (M3 must fail),
  one tint stepped by 0.5 (M4 must fail); show each reader's count lines; no other test or mutant is relied on
- L56: slips and harness repairs as in working rule 7; the STOP list there is exhaustive
- L57: raster outputs: the game window frames on `:2` (fighters with the new renderer, and the `--sprites` and
  `--procedural` paths), the before/after sheets `artifacts/ps3/final/sheet_*.png`, `final/clip_match.mp4` and
  `final/move_reel.mp4`; each is covered by its sheet pair and David's look
- L104: D3 over-33.3 ms share per run (dedup: no shared objects), N = 3600, slack 1% = 36 events; mutant: 37 frames
  slowed past 33.3 ms in one replayed run must fail; replay units per run only
- L149: n/a (no bar is justified by a quoted measured value: M2's T is computed by your harness from the rig tracks
  at run time and reported; 0.01, 0.25 and 3 px are the plan's; 71/9 and 44 are censuses)
- L179: gitignored test inputs: provisioned from /home/vader/Stick Figure Fighter by sha-checked copy (tests/,
  checkpoints/, rde_data/, replays/; artifacts/ps2/lead/inputs_check.txt, 119 files identical); expected
  missing-receipt failures: none

## House rules
- No deletes: never rm, rmdir, unlink, git rm, git clean, truncate or shred anything. To retire a file, leave it and
  list it in the report.
- No git commands; the lead commits. No subagents. Do not idle on monitors.
- Never walk `/`, `/mnt` or `/mnt/Shared`; search only inside this worktree.
- Report honestly: a check that fails is RED with its numbers, never rounded into a pass.

## Done
Your final message gives, verbatim: the M1-M6/D3/TESTS/PLAN gate lines with their numbers (baseline -> final), T and
how it was computed, the paths of the sheets and both clips, the CHANGELOG entry, and `PS3 DONE` or
`PS3 BLOCKED: <reason>`.
