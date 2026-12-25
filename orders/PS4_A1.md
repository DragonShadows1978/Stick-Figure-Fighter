# PS4 amendment A1 (lead, 2026-12-14): per-fighter hurtboxes in the support rule; the start-height test

Follows: orders/PS4_FLOOR.md

YOUR WRITABLE TARGET is this worktree, `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps2` — edits, test runs,
renders, captures and clip encoding here are AUTHORIZED. Everything outside it is read-only. Every rule of
`orders/PS4_FLOOR.md` holds unless this file changes it: the plan `docs/PLAN_PS4_FLOOR.md` (sha256
`ae10840bfc3a4d7e71add53e33878c55bf542e33fe962e3d5b07c96ab38bb87b`, immutable), persistent mode, the forbidden
configuration, lean code, no git, no subagents, no deletes. Continue from your round-1 state: keep the baseline and
your game edit; write new readings under `artifacts/ps4/a1/`.

## Ruling on the round-1 STOP
Round 1 stopped correctly (working rule 6). Two of its RED readings come from the lead's registration, not your code:
- F3/F4: the lead probe `artifacts/ps4/lead/f3_probe.py` used a fixed 22.5 px half-width for both fighters; ZONE's
  hurtbox is 50 px wide (offset -25; lead check `artifacts/ps4/lead/hurtbox_widths.txt`). The plan's F3 says "hurtbox overlap", so your actual-hurtbox reading is the
  plan's rule. The lead's corrected probe is `artifacts/ps4/lead/f3_probe_v2.py`.
- TESTS: `tests/test_ps1.py::test_hit_flash_dodge_and_projectile_paths` gets its air dodge from the 10 px hover at
  match start that plan F2 removes. You report that the untouched game started at y = 510 fails it the same way;
  the lead has not re-run that, so A1.2 (a) checks it first, and if (a) does not hold, A1.2 is deferred (leave the
  test unchanged, report it) rather than a STOP. A test's
  input timing yields to David's plan (orchestrator rule 1).

## Requirements
- **A1.1.** F3 and F4 use the rule of `artifacts/ps4/lead/f3_probe_v2.py` (each fighter's own hurtbox offset and
  width from its trace row). Run that file itself over the 21 BASE and 21 final traces and report its lines.
- **A1.2.** You may change that one test's inputs or setup so its scenario (hit flash, invincible dodge with
  afterimage, projectile paths) happens from the y = 510 start. Its assertion lines stay byte-identical. Show: (a) the
  unchanged test fails on the pinned untouched game started at y = 510, at the same line as on your final game; (b)
  the changed test passes on the final game; (c) its diff in the report.
- **A1.3.** Record F6 as working rule 3 allows (offscreen frames if X11 `:2` is unreachable); the lead re-records on
  `:2`.
- **A1.4.** F1, F2 and F5 stand as read in round 1 unless your code changes; if it changes, re-read them.

## Mechanism & scope
- Measures: F3 and F4 under the per-fighter hurtbox rule, TESTS with the one start-height test re-timed, and F6.
- Mechanism doc: docs/PLAN_PS4_FLOOR.md
- Exercises: the lead probe v2 on the 42 traces; the F4 prefix comparer; the full test command; the clip recorder.
- Does not cover: the plan's "Does not cover" list; the AI's walk-offs (F5 reports them; changing the AI is out of
  scope).
- Required evidence: under `artifacts/ps4/a1/`: probe v2 output per trace, `f4_prefix.json`, the test logs, the test
  diff, the (a)/(b) runs, `clip_match.mp4`, and `REPORT.md`.
- Operand census: the 21 seeds and 151,200 fighter-ticks of `orders/PS4_FLOOR.md`; one changed test. Ruling
  premises: hurtbox widths RUSH 45, ZONE 50 (`artifacts/ps4/lead/hurtbox_widths.txt`, command inside); the
  start-height failure is the seat check A1.2 (a).
- Baseline isolation: round 1's `artifacts/ps4/baseline/` stands; the pinned 58d6505 copy is F4's untouched arm.
- Forbidden configuration: as in `orders/PS4_FLOOR.md`; changing any other test, or that test's assertions.

## Gates
- F3: probe v2 over the 21 final traces: 0 past an edge and 0 off standing height, both fighters (plan F3).
- F4: with t* from probe v2 on the untouched arm: 21 of 21 seeds identical before t* and first difference at t*, or
  identical throughout when there is no t* (plan F4).
- TESTS: 96 BASE passes kept (`test_hit_flash_dodge_and_projectile_paths` in its A1.2 form) plus your new tests; the
  same 9 `:99` failures only.
- F6: `artifacts/ps4/a1/clip_match.mp4`, seed 20261213, 60 s, 1280x720, 60 FPS (plan F6).
- PLAN: the plan's sha256 equals the hash above at the end.

## Registration checklist
- L01: probe v2 runs under `python3` (lead receipts `artifacts/ps4/lead/f3_probe_v2.txt`: BASE clips' match P1 830
  past an edge plus 539 off standing height, P2 316 plus 70); the rest as in `orders/PS4_FLOOR.md`
- L07: no form gate: how the falls look is David's, from the clip (plan F6)
- L09: clock files none: line 27: "Its assertion lines stay byte-identical" compared byte for byte, no mask; line 50:
  "identical before t*" compared by sha256 of each trace row's sorted compact JSON, masked by key none (rows hold no
  clock or run id); line 51: "identical throughout" the same rule; null pair artifacts/ps3/final/trace.jsonl vs
  artifacts/ps3/lead_x11/m6/trace.jsonl -> pass, equal sha256 (`artifacts/ps4/lead/null_pair.sha256` lines 1-2)
- L30: the PLAN hash is quoted in this file's header and in `orders/PS4_FLOOR.md` line 7; the null pair's hashes are
  `artifacts/ps4/lead/null_pair.sha256` lines 1-2; BASE traces are bound by reproduction (round 1's
  `artifacts/ps4/baseline/`)
- L12: changed state: match start at y 510. Pin: `tests/test_ps1.py::test_hit_flash_dodge_and_projectile_paths`
  (round 1 failure at line 255), re-timed under A1.2 with assertions unchanged; no other test changes
- L16: cheapest passes and what excludes them: TESTS met by weakening the test (assertion lines must stay
  byte-identical); F3 met by a probe that skips ZONE (the lead's v2 file is run as-is); the rest as in
  `orders/PS4_FLOOR.md`
- L16 calibration: as in `orders/PS4_FLOOR.md`; probe v2's BASE reading must stay RED on the BASE traces
- L16 delivered: as in `orders/PS4_FLOOR.md`
- L17: none: David reviews before merge
- L41: the round-1 replays repeated with probe v2: one final trace with one grounded tick moved 30 px past an edge
  (probe v2 must count 1), one F4 row changed before t* (F4 must fail); show the count lines
- L56: slips and harness repairs as in `orders/PS4_FLOOR.md` working rule 6; its STOP list stands
- L69: per-tick game state -> the untouched 58d6505 copy started at y 510 (F4); excluded from TESTS. Test outcomes ->
  `artifacts/ps4/lead/base_tests.log` with the one A1.2 test (TESTS); excluded from F4
- L99: ruling premises: (1) the hurtbox widths, lead command and output in `artifacts/ps4/lead/hurtbox_widths.txt`
  (RUSH 45, ZONE 50); (2) the start-height failure on the untouched game, not lead-checked: seat check A1.2 (a) runs
  first, and its failure defers A1.2 (test left unchanged and reported), not a STOP
- L149: n/a (no bar is justified by a quoted measured value: 0 is the plan's; the probe numbers are BASE references)
- L174: probe v2 reads a hand-made 5-tick trace with both hurtbox widths (45 and 50 px) at and just past the main
  platform's right edge, on a soft platform, in the gap, off standing height and airborne -> P1 1 past an edge and 1
  off standing height (tick 2), P2 3 past an edge in 2 episodes, exactly as built
  (`artifacts/ps4/lead/l174_f3_hand_v2.jsonl`, `l174_f3_hand_v2.txt`)
- L179: as in `orders/PS4_FLOOR.md`

## Done
Your final message gives, verbatim: the F1-F6/TESTS/PLAN gate lines (baseline -> final), the probe v2 lines, the test
diff, the F5 walk-off table, the clip path, the CHANGELOG entry, and `PS4 DONE` or `PS4 BLOCKED: <reason>`.
