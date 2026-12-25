# ORDER PS5_I — integration readings and David's clips for PS5 on ps2

ID reuse: PS5_PT, PS5_PT_A1, PS5_G and PS5_I are orders under the one plan PS5

YOUR WRITABLE TARGET is `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps2` (branch `ps2`, at ddbf09a). Captures on
`:2` and clip encoding there are AUTHORIZED, under `artifacts/ps5_final/` only. Everything else is read-only, including
every source file, test, checkpoint, the plan (`docs/PLAN_PS5_WALK.md`, sha256 8b0f1bcb…) and the ruling
(`docs/PLAN_PS5_RULING_T3.md`, sha256 ab8d4822…).

**Context.** ps2 now carries both PS5 parts:
- PS5_PT: P1 and P2, the glide fix (merge 72903dc). The retraining ran to its 3 h budget, and under David's ruling R1
  the shipped policies stay the default, because retrained FLEX missed T2.
- PS5_G: W1-W7, the stick-skeleton gait as the default pose source (merge ddbf09a).
PS5_G read W2 and recorded its clips on the old, gliding physics. This order re-reads on the merged game and records the
clips David will judge. It writes no code.

## Mechanism & scope
- Measures: TESTS on the merged tree; W1, W2, W4 and W5 re-read on the merged game; W6 if the machine allows; and the
  W7 clips for David.
- Mechanism doc: docs/PLAN_PS5_WALK.md
- Exercises: the merged game on `:2`, with PS5_G's harness (`artifacts/ps5_walk/tools/`, used read-only; copy it into
  `artifacts/ps5_final/tools/` if it needs path changes).
- Does not cover: new code; retraining; the look (David's).
- Required evidence: under `artifacts/ps5_final/`:
  - test logs;
  - `w1.json`, `w2_contacts.json`, `w4_events.json`, `w5_upper_body.json`;
  - the `w6_pacing/` readings with load averages;
  - `clips/` and `REPORT.md`.
- Operand census: the seeded match (Battlefield, RUSH vs ZONE, seed 20261213, shipped char_variety policies, 3600 ticks,
  PS3 rematch semantics) and PS5_G's walk reel script.
- Baseline isolation: "Current" is the default renderer and game at 2ac8a88, the plan's commit, before any PS5 code.
  Build it from a pinned `git show` copy under `/tmp/ps5i/current/`. "Proposed" is ps2 at ddbf09a.
- Forbidden configuration: display `:0`; editing any source, test or checkpoint; lowering resolution, frame rate or
  features; skip, xfail or deselect.

## Gates
- TESTS: `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests test_characters.py test_effects_comprehensive.py test_visual_effects.py`
  on ps2. BASE (`artifacts/ps5/lead/base_tests.txt`): 126 passed, 11 failed. Every test that passes at BASE passes, and
  every new PS5 test passes.
  - Expected failures: the 9 `Cannot open display: :99` failures.
  - Timing class: a failure whose message shows a wall-clock or speed bound or a refused `:2` connection is re-run
    alone, up to 2 times, each with its own receipt. If a re-run passes, the row is listed and counted as passed. This
    covers `test_characters.py::test_headless_match`'s FPS bar and PS5_G's four `:2` refusals.
  - Lead census for this class: `grep -n -E "perf_counter|monotonic\(\)|time\.time\(\)|timeout=" tests/*.py test_characters.py test_effects_comprehensive.py test_visual_effects.py`
    -> 2 lines at BASE, plus the FPS bar in `test_headless_match`.
- W1, W2, W4, W5: PS5_G's rules exactly (`orders/PS5_G_STICK_SKELETON_WALK.md`, Gates), read on the merged game.
- W6: PS5_G's rule, including "loaded, deferred" when the control misses too. Record the 1-minute load with each
  reading.
- W7: clips in `artifacts/ps5_final/clips/`, recorded from the game on `:2` at 1280x720 and 60 FPS, Current and
  Proposed side by side, labelled exactly "Current" and "Proposed":
  - `match_seed20261213.mp4`: the seeded 60-second match;
  - `walk_reel.mp4` and `walk_reel_quarter.mp4`: PS5_G's reel.
- PLAN and RULING: both sha256s unchanged at the end.

## House rules
- No deletes: never rm, rmdir, unlink, git rm, git clean, truncate or shred anything. Leave anything that should go and
  list it.
- No git except `git show 2ac8a88:<path>` to build Current. No subagents. No formatters. No network.
- Never walk `/`, `/mnt` or `/mnt/Shared`. Never read `~/.claude/projects/`, `*.key` files or anything named RCFT.
  Never signal a process you did not start.
- Long commands run in the foreground with an explicit Bash timeout of up to 600000 ms.
- Report honestly: a check that fails is RED with its numbers.

## Done
Your final message gives, verbatim:
- the TESTS line, with every listed timing re-run;
- the W1, W2, W4, W5 and W6 lines (PS5_G's reading -> merged reading);
- the clip paths and sha256s;
- PLAN and RULING;
- numbered deviations;
- `PS5_I DONE` or `PS5_I BLOCKED: <reason>`.

## Registration checklist
- L01: the gates run `python3`, `python3 -m pytest` and `ffmpeg` (/usr/bin/ffmpeg), all present; Xvfb `:2` is running (the lead's); PS5_G's harness exists at `artifacts/ps5_walk/tools/`
- L16: cheapest passes: re-using PS5_G's clips (excluded: W7 needs new recordings of the merged game, and the report gives their sha256s against PS5_G's); a Current side built from ps2 (excluded: Baseline isolation pins 2ac8a88)
- L16 calibration: n/a (readings follow PS5_G's registered rules; the look is David's)
- L17: none: David reviews before merge
- L34: seat Claude Agent-tool subagent (opus55-high); X11 `:2` is reachable from the lead's shell; no GPU -> none staged for the lead
- L07: form gates: W1's bend check, W2's contact drift and planted share, W4's per-event counts (PS5_G's rules); the look is David's from W7
- L36: n/a (no no-worse gate on a census total; 'speed bound' names test_headless_match's own FPS bar, handled by the timing class)
- L40: default writes: PS5_G's harness roots its outputs at `artifacts/ps5_walk/`; the copy in `artifacts/ps5_final/tools/` must point at `artifacts/ps5_final/` (grep the copy for `ps5_walk` before the first run and list the hits); the Current build lives under `/tmp/ps5i/current/`; pytest runs with `-p no:cacheprovider`
- L64: the gates run the merged game, the test suite and the copied harness inside the worktree on `:2`, and `git show` for Current; none reads `~/.claude/projects/`, `*.key` or RCFT files
- L85: n/a (no order-dependent allocation; 'Every test that passes at BASE passes' is TESTS's identity rule)
- L47: BASE TESTS `126 passed, 11 failed` is `artifacts/ps5/lead/base_tests.txt`; PS5_G's readings are in `artifacts/ps5_walk/REPORT.md`
- L56: (a) slips: record under Deviations, re-run into a fresh path, continue. (b) at most 3 repairs to a copied harness, each listed. STOP list (exhaustive): a source edit would be needed; a non-timing test failure; the plan or ruling hash changes
- L124: timing assertions in TESTS's suite: lead grep (TESTS) -> 2 lines plus `test_headless_match`'s FPS bar; BASE load 22-37 today; rule: re-run alone up to 2 times
- L127: Claude seat: the final message is the report; the lead files it

## Preflight

  - writable: /home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps2/artifacts/ps5_final/
  - creates: /tmp/ps5i/
  - ignore: .txt
  - ignore: .json
