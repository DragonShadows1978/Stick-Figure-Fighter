# ORDER PS1 — smoother gameplay, better graphics (persistent mode)

YOUR WRITABLE TARGET is this worktree, `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps1` — edits, test runs,
renders and captures here are AUTHORIZED. Everything outside it is read-only.

You run in Codex persistent mode. Work toward the plan until every check in it passes, or stop blocked with
evidence. The plan is `docs/PLAN_PS1_SMOOTH_GRAPHICS.md`, sha256
`4b1a464f43991e6a963c9d0e7826dfa9f9f7af16f7b4692b8836fcdb5edd867c`. It is immutable: never edit, move or replace it.
If it cannot be met as written, stop and say which line and why. Do not go beyond its scope.

## Mechanism & scope
- Measures: the plan's checks S1-S4 (frame pacing, same game, motion, input) and G1-G4 (art-reference graphics), on
  display `:2`.
- Mechanism doc: docs/PLAN_PS1_SMOOTH_GRAPHICS.md
- Exercises: the game in this worktree (main.py, renderer.py, sprite_system.py, game_engine.py), a scripted seeded
  AI-vs-AI match, the `Full_Assets` reference, the existing tests in `tests/` and the root `test_*.py`.
- Does not cover: everything in the plan's "Does not cover" list.
- Required evidence: under `artifacts/ps1/`: `baseline/` and `final/` pacing JSON (all present intervals, p50, p99,
  share over 33.3 ms), the before/after per-tick trace hashes, test logs before and after, the G2 side-by-side
  sheets (PNG), the S3 strips, `final/capture/` (a short frame sequence), and `REPORT.md`.
- Operand census: G2 covers every reachable move x palette pair. Lead census at BASE
  (`artifacts/ps1/lead/sprite_census.txt`): 4 palettes (ivy, pyre, rush, zone) x 8 moves (block, hit, idle, jab,
  jump, roundhouse, run, stance) = 32 pairs. Pairs the seat newly maps join the set; the report lists every pair.
- Baseline isolation: the seat measures and saves the baseline (pacing, trace, tests) on the untouched branch tip
  before any edit; the final numbers come from the same harness, seed and window size.
- Forbidden configuration: display `:0`; GPU; network; lowering resolution, frame-rate target or visual features to
  meet S1; edits to the plan; game engines or frameworks; new compiled code.

## Gates
- S1: present interval p50 16.7 ms +/- 1 ms, p99 <= 20 ms, at most 1% of frames over 33.3 ms, per run (plan S1).
- S2: per-tick fighter-state trace hash of the seeded headless match equals the baseline's (plan S2).
- S4: a key press acts on the next simulation tick, no later than baseline (plan S4).
- G2: every reachable pair (at least the 32 above) in the sheets, none blank (plan G2).
- G4: S1 holds with the new graphics on (plan G4).
- TESTS: every test that passes at BASE still passes; new behaviour has tests. BASE (lead receipt
  `artifacts/ps1/lead/base_tests.log`, command `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests
  test_characters.py test_effects_comprehensive.py test_visual_effects.py`): 56 passed, 9 failed. All 9 fail with
  `RuntimeError: Cannot open display: :99` (8 in test_effects_comprehensive.py, test_visual_effects.py); you may
  change only their display choice to read `$DISPLAY`, and then they join the gate. `test_quick_effects.py` fails
  to collect at BASE (`No module named 'vision_tool'`, `artifacts/ps1/lead/base_quick_effects.log`); leave it out.
- PLAN: `sha256sum docs/PLAN_PS1_SMOOTH_GRAPHICS.md` equals the hash above at the end.

## Working rules
1. First, write the baseline (pacing harness, seeded trace, test run) to `artifacts/ps1/baseline/` before changing
   game code.
2. Between iterations, append to `artifacts/ps1/ITERATIONS.md`: what changed, what the measurements showed, the next
   step.
3. Display: `DISPLAY=:2` (Xvfb, already running). If X11 is unreachable from your sandbox, say so in the report and
   render offscreen to arrays and PNGs for G2/S3; S1 then states that it was measured offscreen.
4. Lean code: no comments that explain what code does or why; docstrings one line at most. The why goes in a
   `CHANGELOG.md` entry (date, order PS1, what changed) that you put in your final report.
5. The trained checkpoints in `checkpoints/` load and play; they are read-only inputs.
6. Slips (a missing log, a wrong cwd): record under Deviations in REPORT.md, re-run into a fresh path, continue.
   Your own harness (pacing timer, trace recorder, sheet builder) may be repaired at most 5 times before its first
   gate reading, each repair logged in ITERATIONS.md; no repair changes a gate line or the plan. A gate that reads
   RED is iterated on in game code, per persistent mode. The STOP list is exhaustive: the plan cannot be met as
   written; a forbidden configuration would be needed; neither X11 on `:2` nor offscreen rendering works; the
   checkpoints fail to load at BASE.

## Registration checklist
- L01: gates run `python3`, `python3 -m pytest` and `sha256sum`, all present (BASE run receipt above); Xvfb `:2` is
  running; the pacing harness, trace recorder and sheet builder are new code you write (requirements on new code).
- L03: n/a (no coverage bar; the only bars are timing, identity and set membership)
- L07: no form gate: the look of G1/G3 is accepted by David from the before/after sheets and capture (plan G1-G4)
- L08: n/a (no copied harness; you write the harness once and use it for baseline and final)
- L10: n/a (no image pipeline with deterministic and adaptive stages is gated; "palette" is a sprite colour set)
- L15: n/a (no art or shape bar; p50/p99 are frame timings)
- L16: cheapest passes and what excludes them: S1 met by dropping effects, resolution or the 60 FPS target
  (forbidden configuration); S1 read from the game's own FPS counter instead of presents (plan S1: present timing;
  the lead re-runs the harness); S2 met by leaving the game untouched (G1 requires the art); sprites pasted in that
  look worse (David's look); a sheet that shows the reference twice (each sheet cell is cut from a game frame capture
  whose path the report lists).
- L16 calibration: seat step baseline; stand-ins built wholesale and cheapest: n/a (S1 is a timing reading, not a
  defect count); look control n/a (no look-found defect); arms n/a (no product setting moved); references: BASE
  must miss S1 (it paces with time.sleep(1/60)), gated at the baseline step on the BASE run, STOP on pass
- L16 delivered: S1 read on the delivered output by wall-clock timestamps of real X11 presents on `:2`; model reading
  none; disagreements listed in artifacts/ps1/REPORT.md
- L17: none: David reviews before merge
- L30: no lead receipt holds the BASE trace hash; it is bound by reproduction: you record it in
  `artifacts/ps1/baseline/` before any edit, and the final trace is compared with that file
- L40: none outside the lists (lead BASE test run, `artifacts/ps1/lead/base_status_after_tests.txt`: only
  `__pycache__/` and the lead's logs appeared; your harnesses write under `artifacts/ps1/`)
- L41: the one mutant is the S1 replay (37 slowed frames); before the final S1 reading you show the S1 checker read
  that replayed interval list (its frame-count and over-33.3 ms lines) and failed it; no other test or mutant is
  relied on
- L47: the 32 pairs cite `artifacts/ps1/lead/sprite_census.txt`; the BASE test counts cite
  `artifacts/ps1/lead/base_tests.log`; S1-S4 and G2 numbers are requirements on new code
- L56: slips and harness repairs as in working rule 6; the STOP list there is exhaustive
- L57: raster outputs: the game window frames on `:2` (fighters, arena, effects), `artifacts/ps1/final/g2_*.png`,
  the S3 strips and `final/capture/`; each is covered by its G2 sheet pair and David's look
- L104: S1 over-33.3 ms share per run (dedup: no shared objects), N = 3600, slack 1% = 36 events; mutant: 37 frames
  slowed past 33.3 ms in one replayed run must fail; replay units per run only
- L179: gitignored test inputs: provisioned from /home/vader/Stick Figure Fighter by sha-checked copy (tests/,
  checkpoints/, rde_data/, replays/; artifacts/ps1/lead/inputs_check.txt, 119 files identical); expected
  missing-receipt failures: none

## House rules
- No deletes: never rm, rmdir, unlink, git rm, git clean, truncate or shred anything. To retire a file, leave it and
  list it in the report.
- No git commands; the lead commits. No subagents. Do not idle on monitors.
- Never walk `/`, `/mnt` or `/mnt/Shared`; search only inside this worktree.
- Report honestly: a check that fails is RED with its numbers, never rounded into a pass.

## Done
Your final message gives, verbatim: the S1/S2/S4/G2/G4/TESTS/PLAN gate lines with their numbers (baseline -> final),
the paths of the G2 sheets, S3 strips and capture, the CHANGELOG entry, and `PS1 DONE` or `PS1 BLOCKED: <reason>`.
