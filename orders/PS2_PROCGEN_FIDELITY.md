# ORDER PS2 — higher-fidelity procedural art (persistent mode)

YOUR WRITABLE TARGET is this worktree, `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps2` — edits, test runs,
renders, captures and clip encoding here are AUTHORIZED. Everything outside it is read-only.

You run in Codex persistent mode. Work toward the plan until every check in it passes, or stop blocked with
evidence. The plan is `docs/PLAN_PS2_PROCGEN_FIDELITY.md`, sha256 `105a60ae56bfee9c3bbd5216808f4f215992d7b3894cfc06f43863d9b08bf8d6`. It is immutable: never edit, move or
replace it. If it cannot be met as written, stop and say which line and why. Do not go beyond its scope.

## Mechanism & scope
- Measures: the plan's checks R1-R3 (rig port parity, a fresh pose every frame, same game) and D1-D4 (detail, default
  on, pacing with the new art, clips), on display `:2`.
- Mechanism doc: docs/PLAN_PS2_PROCGEN_FIDELITY.md
- Exercises: the game in this worktree (main.py, renderer.py, sprite_system.py, art_surface.py, game_engine.py), the
  reference rig `Full_Assets/rig.js` and `Full_Assets/animations.js` (run under `node` as the R1 reference), a
  scripted seeded AI-vs-AI match, the existing tests in `tests/` and the root `test_*.py`.
- Does not cover: everything in the plan's "Does not cover" list.
- Required evidence: under `artifacts/ps2/`: `baseline/` and `final/` pacing JSON (all present intervals, p50, p99,
  share over 33.3 ms), the before/after per-tick trace hashes, `final/r1_parity.json` (every move, every sampled time,
  max joint error), `final/r2_fresh.json` (per fighter, frames where the track moved but the drawn pose repeated), test
  logs before and after, before/after sheets (PNG) for every pair, `final/clip_match.mp4`, `final/move_reel.mp4`, and
  `REPORT.md`.
- Operand census: R1 covers all 12 moves in `animations.js` (lead probe `artifacts/ps2/lead/node_rig_probe.txt`: rig
  API PROP, DEFAULT_POSE, solvePose, renderFigureSVG, lerpPose, sampleTrack; 12 moves), 72 times each (8 reference
  sample times plus 64 evenly spaced). R2 and the sheets cover PS1's 44 move x palette pairs
  (`artifacts/ps1/final/g2.json`, key `pairs`, 44 entries).
- Baseline isolation: the seat measures and saves the baseline (pacing, trace, tests) on the untouched branch tip
  (`ps1` 74ac8aa) before any edit; the final numbers come from the same harness, seed and window size.
- Forbidden configuration: display `:0`; GPU; network; lowering resolution, frame-rate target or visual features to
  meet D3; edits to the plan; game engines or frameworks; new compiled code; `node` or `ffmpeg` inside the game.

## Gates
- R1: max joint error against `rig.js` under `node` <= 0.01 rig units over 12 moves x 72 times (plan R1).
- R2: in the seeded 60-second match (3600 ticks, both fighters): (a) every drawn skeleton, read back from the
  renderer's draw inputs in rig units, is within 0.01 rig units of the R1 port's pose for that tick's phase, 7200 of
  7200 fighter-frames; (b) frames where a fighter's track moved but its drawn pose equals the previous frame's = 0;
  (c) every one of the 44 pairs plays through the rig (plan R2).
- R3: per-tick fighter-state trace hashes of the seeded headless match equal the baseline's, 3600 of 3600, and the
  whole-trace sha256 is equal (plan R3).
- D3: present interval p50 16.7 ms +/- 1 ms, p99 <= 20 ms, at most 1% of frames over 33.3 ms, per run, with the rig
  renderer on (plan D3).
- TESTS: every test that passes at BASE still passes; new behaviour has tests. BASE (lead receipt
  `artifacts/ps2/lead/base_tests.log`, command `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests
  test_characters.py test_effects_comprehensive.py test_visual_effects.py`): 71 passed, 9 failed. All 9 fail with
  `RuntimeError: Cannot open display: :99` (8 in test_effects_comprehensive.py, 1 in test_visual_effects.py); you may
  change only their display choice to read `$DISPLAY`, and then they join the gate. Leave `test_quick_effects.py` out
  (no `vision_tool` module).
- PLAN: `sha256sum docs/PLAN_PS2_PROCGEN_FIDELITY.md` equals the hash above at the end.

## Working rules
1. First, write the baseline (pacing, seeded trace, R2 reading, test run) to `artifacts/ps2/baseline/` before
   changing game code. The PS2 harness is new code you write under `artifacts/ps2/tools/` and use for both baseline
   and final. PS1's tools in `artifacts/ps1/tools/` show how PS1 timed presents and built sheets; read them as
   examples only. Never write under `artifacts/ps1/`.
2. Between iterations, append to `artifacts/ps2/ITERATIONS.md`: what changed, what the measurements showed, the next
   step.
3. Display: `DISPLAY=:2` (Xvfb, already running). If X11 is unreachable from your sandbox, say so in the report,
   render offscreen to arrays and PNGs, and build the D4 clips from offscreen frames at 60 FPS; D3 then states that it
   was measured offscreen. The lead re-runs D3 and re-records the clips on `:2`.
4. Flags: the rig renderer is the default; `--sprites` gives PS1's 8-frame renderer and `--procedural` the line
   renderer. Each flag has a test.
5. Lean code: no comments that explain what code does or why; docstrings one line at most. The why goes in a
   `CHANGELOG.md` entry (date, order PS2, what changed) that you put in your final report.
6. The trained checkpoints in `checkpoints/` load and play; they are read-only inputs.
7. Slips (a missing log, a wrong cwd): record under Deviations in REPORT.md, re-run into a fresh path, continue. Your
   own harness (parity runner, fresh-pose counter, clip recorder) may be repaired at most 5 times before its first gate
   reading, each repair logged in ITERATIONS.md; no repair changes a gate line or the plan. A gate that reads RED is
   iterated on in game code, per persistent mode. The STOP list is exhaustive: the plan cannot be met as written; a
   forbidden configuration would be needed; neither X11 on `:2` nor offscreen rendering works; `node` cannot run the
   reference rig; the checkpoints fail to load at BASE.

## Registration checklist
- L01: gates run `python3`, `python3 -m pytest`, `node` and `sha256sum`, all present (BASE test receipt above; `node`
  ran the reference rig in `artifacts/ps2/lead/node_rig_probe.txt`); `ffmpeg` (/usr/bin/ffmpeg) encodes the clips;
  Xvfb `:2` is running; the parity runner, pose read-back, pacing harness, trace recorder, sheet builder and clip
  recorder are new code you write (requirements on new code).
- L07: no form gate: the look of D1 is accepted by David from the before/after sheets and clips (plan D1, D4)
- L08: n/a (no copied harness; you write the PS2 harness once and use it for baseline and final)
- L10: n/a (no image pipeline with deterministic and adaptive stages is gated; "palette" is a sprite colour set)
- L15: n/a (no art or shape bar; R1/R2 are joint-position tolerances, D3 frame timings)
- L16: cheapest passes and what excludes them: R1 met by a port the game never calls (R2(a) reads the skeleton the
  renderer actually draws, and R2(c) needs all 44 pairs through the rig); R2(b) met by PS1's blending between baked
  frames or by jitter (R2(a) requires the rig's own pose each frame); D3 met by dropping detail, resolution or the
  60 FPS target (forbidden configuration; the D1 detail list is the plan's); detail that looks worse (David's look);
  a sheet that shows the reference twice (each sheet cell is cut from a game frame capture whose path the report
  lists).
- L16 calibration: seat step baseline; stand-ins built wholesale and cheapest: n/a (R1/R2 are parity readings, not
  defect counts); look control n/a (no look-found defect); arms n/a (no product setting moved); references: BASE
  must miss R2(a) (it blends 8 baked frames per move, which does not reproduce the track between samples), gated at
  the baseline step on the BASE run, STOP on pass
- L16 delivered: R2 and D3 read on the delivered output: R2 from the renderer's draw inputs in the seeded match, D3
  by wall-clock timestamps of real X11 presents on `:2`; model reading none; disagreements listed in
  artifacts/ps2/REPORT.md
- L17: none: David reviews before merge
- L30: no lead receipt holds the BASE trace hash; it is bound by reproduction: you record it in
  `artifacts/ps2/baseline/` before any edit, and the final trace is compared with that file
- L40: none outside the lists (lead BASE test run, `artifacts/ps2/lead/base_status_after_tests.txt`: only the lead's
  log and the gitignored inputs appeared); your harnesses write under `artifacts/ps2/`
- L41: the one mutant is an R2 replay: before the final R2 reading, you feed the R2 checker the final read-back with
  one fighter-frame's wrist moved by 0.02 rig units, and with one moving frame's pose repeated, and show it fails each
  (its count lines); no other test or mutant is relied on
- L56: slips and harness repairs as in working rule 7; the STOP list there is exhaustive
- L57: raster outputs: the game window frames on `:2` (fighters with the rig renderer, and the `--sprites` and
  `--procedural` paths), the before/after sheets `artifacts/ps2/final/sheet_*.png`, `final/clip_match.mp4` and
  `final/move_reel.mp4`; each is covered by its sheet pair and David's look
- L104: D3 over-33.3 ms share per run (dedup: no shared objects), N = 3600, slack 1% = 36 events; mutant: 37 frames
  slowed past 33.3 ms in one replayed run must fail; replay units per run only
- L147: n/a (no delivered file or page output is predicted; "skeleton" here is the fighter rig drawn on screen)
- L149: n/a (no bar is justified by a measured value: R1/R2's 0.01 rig units is a float-port tolerance set by the
  plan, D3's bars are the plan's, and 71/9 and 44 are censuses, not bars)
- L174: n/a (no earlier instrument is reused; the PS2 harness is new code, and PS1's tools are read as examples only)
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
Your final message gives, verbatim: the R1/R2/R3/D3/TESTS/PLAN gate lines with their numbers (baseline -> final), the
paths of the sheets and both clips, the CHANGELOG entry, and `PS2 DONE` or `PS2 BLOCKED: <reason>`.
