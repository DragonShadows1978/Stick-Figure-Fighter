# ORDER PS5_PT — no glide, and the AI retrained on the fixed game (persistent mode)

YOUR WRITABLE TARGET is this worktree, `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps5pt` (branch `ps5pt`) —
edits, test runs, training runs and captures here are AUTHORIZED. Everything outside it is read-only.

You run in Codex persistent mode. Work toward the plan's P and T checks until every one passes, or stop blocked with
evidence. The plan is `docs/PLAN_PS5_WALK.md`, sha256 `8b0f1bcbb450471668c405064dcf93b1f544ed322657773879d9187e9aebace9`.
It is immutable: never edit, move or replace it. If it cannot be met as written, stop and say which line and why. Your
part is P1, P2 and T1-T4. The walk (W1-W7) is another seat's, in another worktree; do not touch `renderer.py` or
`fighter_rig.py`.

Context: PS4 (`orders/PS4_FLOOR.md`, merged at 01ae1be) built the seeded-match harness in `artifacts/ps4/tools/` (from
PS3's `artifacts/ps3/tools/`). It is yours to copy into `artifacts/ps5/tools/`. Never write under `artifacts/ps1/`
through `artifacts/ps4/`. Lead receipts are in `artifacts/ps5/lead/`.

ID reuse: PS5_PT and PS5_G are two parallel orders under the one plan PS5 (sibling PS5_G)

## Mechanism & scope
- Measures: the plan's P1 (no glide), P2 (nothing else moves), T1 (retrained by the shipped recipe), T2 (still beat
  random), T3 (fewer walk-offs) and T4 (reported).
- Mechanism doc: docs/PLAN_PS5_WALK.md
- Exercises: `game_engine.py` (the per-tick movement and attack update, `CONFIG.friction`), `train_character_variety.py`
  and the policy/PPO code it calls, the seeded AI-vs-AI harness, and the existing tests.
- Does not cover: W1-W7, and everything in the plan's "Does not cover" list.
- Required evidence: under `artifacts/ps5/`: `baseline/` and `final/` traces for the 21 seeds; `final/p1_moves.json`;
  `p2_prefix.json`; `travel_by_state.json` (baseline and final); `t1_training/` (the command, seeds, logs and the
  sha256 of every new policy); `t2_vs_random.json`; `t3_walkoffs.json`; `t4_report.json`; test logs; and `REPORT.md`.
- Operand census:
  - P1 covers every grounded move in `characters.py` for every character in the roster, each started from walking at
    that character's walk speed, in both directions.
  - P2, T3 and T4 use PS4's 21 seeded 60-second matches: Battlefield, RUSH vs ZONE, seeds 20261213 through 20261233,
    3600 ticks each, PS3 rematch semantics.
  - T2 uses 100 seeded games per character against `RandomPolicy`, seeds 1 through 100. The same seeds serve the
    shipped and the retrained policy.
- Baseline isolation: before any game-code edit, record the baseline on the untouched game (2ac8a88): the 21 traces,
  travel by state, walk-off counts with the shipped policies, T2 for the shipped policies on the untouched game, and a
  test run. After the P1 edit, record the shipped policies' T2 and T3 on the fixed game. Those are the bars T2 and T3
  compare against.
- Forbidden configuration: display `:0`; network; the GPU (your sandbox has none, and the plan allows the CPU); edits
  to the plan; changing physics constants, walk or run speeds, attacks, hitboxes, the AI's network, observations or
  actions, or the training recipe's hyperparameters and game counts; overwriting or editing any file in
  `checkpoints/`; game engines or frameworks; new compiled code.

## Gates
- P1: for each grounded move x character x direction, a scripted fighter walks at its walk speed and starts the move.
  - On every tick of the move while grounded, its x speed is the previous tick's times `CONFIG.friction` (to 1e-9),
    zeroed below 0.1 as the walk code does.
  - The roll (`game_engine.py:1139`) and the dash attack (`:1272`) keep their set speeds: their rows equal the
    untouched game's.
  - Report each move's travel distance before and after. All moves must pass.
- P2: for each of the 21 seeds, run the untouched game (a pinned 2ac8a88 copy) and the fixed game from the same
  harness setup with the shipped policies. Let t* be the first tick at which, in the untouched run, a grounded
  fighter in an attack has nonzero x speed carried from before the move. Per-tick trace rows are identical before
  t*, and the first differing row is t* or later. With no t*, the whole traces are identical. 21 of 21 seeds.
- GLIDE: on-ground travel by state, baseline and final, for the 21 seeds. The share travelled during attacks must
  fall (report both; the lead's 12-14 probe read 90% on seed 20261213).
- T1: `train_character_variety.py`'s recipe (`train_character`: 400 games, `RandomPolicy` opponent, its
  TrainingConfig) run unchanged on the fixed game, on the CPU, with `OMP_NUM_THREADS=4` and torch threads at 4.
  - Wrap it so the outputs go to `checkpoints/char_variety_ps5/`. Never write to `checkpoints/char_variety/`.
  - Record the command, every seed and the sha256 of each new `.npz`.
  - Every character the recipe trains is retrained (FLEX, RUSH, ZONE, GRAB).
- T2: on the fixed game, over seeds 1-100, the retrained policy's win rate against `RandomPolicy` is at least the
  shipped policy's, per character. GRAB has no shipped policy; report it with no bar.
- T3: on the fixed game, over the 21 seeds, stock losses with no damage taken in the 180 ticks before (PS4 F5's rule)
  are fewer for the retrained RUSH and ZONE than for the shipped RUSH and ZONE.
- T4: report, no bar: the on-ground travel share while walking or running (shipped vs retrained, fixed game); and
  retrained vs shipped head to head over the 21 seeds (wins, stocks).
- DEFAULT: PS5's harness (`artifacts/ps5/tools/`) loads `checkpoints/char_variety_ps5/` by default, with a flag for
  the shipped set. No game code hard-codes a checkpoint (the lead's grep shows none outside training scripts, reports
  and frozen artifacts).
- TESTS: every test that passes at BASE still passes; new behaviour (P1) has tests. BASE (lead receipt
  `artifacts/ps5/lead/base_tests.txt`; command `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests
  test_characters.py test_effects_comprehensive.py test_visual_effects.py`): 126 passed and 11 failed. Nine of the
  failures are `Cannot open display: :99`. The other two are `tests/test_ps1.py::test_interpoll_tap_acts_once_and_late_events_do_not_extend_a_press` and
  `tests/test_ps3.py::test_command_line_renderer[args2-procedural]`, timing flakes under load 22 that pass alone in 2 of 3
  runs (`artifacts/ps5/lead/base_two_alone.txt`). A failure of those two that passes when re-run alone (up to 2
  re-runs) is reported, not RED.
- PLAN: `sha256sum docs/PLAN_PS5_WALK.md` equals the hash above at the end.

## Working rules
1. First write the baseline (Baseline isolation) to `artifacts/ps5/baseline/` before changing game code. Your harness
   lives in `artifacts/ps5/tools/` and is used for both baseline and final.
2. Between iterations, append to `artifacts/ps5/ITERATIONS.md`: what changed, what the measurements showed, the next
   step.
3. Training is long. Run it in the foreground of your own shell with a generous timeout, log to
   `artifacts/ps5/t1_training/`, and do not idle on monitors. Check the log yourself after the run ends. If it would
   take more than 3 hours of wall clock, stop before starting and report the measured time per game.
4. Lean code: no comments that explain what code does or why; docstrings one line at most. The why goes in a
   `CHANGELOG.md` entry (date, order PS5_PT, what changed) that you put in your final report.
5. Slips (a missing log, a wrong cwd): record under Deviations in REPORT.md, re-run into a fresh path, continue. Your
   harness may be repaired at most 5 times before its first gate reading, each repair logged in ITERATIONS.md; no
   repair changes a gate line or the plan. A gate that reads RED is iterated on in game code, per persistent mode.
   The STOP list is exhaustive:
   - the plan cannot be met as written;
   - a forbidden configuration would be needed;
   - an existing test that passes at BASE can only pass by breaking a plan line (name both);
   - T2 or T3 RED after the recipe ran unchanged (report the numbers; the lead decides on more training);
   - the training time limit in rule 3;
   - the GLIDE baseline share of on-ground travel during attacks is 50% or below (the diagnosis would not hold).

## Registration checklist
- L01: gates run `python3`, `python3 -m pytest` and `sha256sum`, all present (BASE test receipt `artifacts/ps5/lead/base_tests.txt`); torch on the CPU, as `train_character_variety.py` imports it (present: PS4 F5 loaded all 49 checkpoints); Xvfb `:2` is running; the move scripts, trace recorder, prefix comparer, travel census, walk-off counter, win-rate runner and training wrapper are your code (requirements on new code)
- L07: no form gate in this order: the walk's look is the other seat's (W1-W7) and David's; "visual" here names `test_visual_effects.py`
- L09: clock files none: P2 compares per-tick trace rows, not files; timer keys from the writer: `grep -n -E 'elapsed|seconds|time|_us|_ms' <your trace writer>` must show only the game's own `time_remaining` (game ticks), as PS3's writer did (`artifacts/ps3/REPORT.md` line 119). Per-run ids none (rows hold fighter state, projectiles and frame counters only). Line 53 ("Per-tick trace rows are identical before t*") and line 54 ("the whole traces are identical"): compare rule = sha256 of each row's sorted compact JSON, no key masked, as PS4 F4
- L16: cheapest passes and what excludes them: P1 met by zeroing all speed in attacks (P1 requires the friction decay each tick, and the roll and dash rows must equal the untouched game); P2 met by applying friction only in the harness (P1 reads the game loop's own state); T2/T3 met by weaker opponents or fewer games (the recipe, its opponent and game counts are a Forbidden configuration to change, and T2/T3 compare on the same seeds); T3 met by a passive AI that never moves (T2 must hold against random, and T4 reports travel)
- L16 calibration: references: BASE must glide (GLIDE baseline share during attacks above 50% on the 21 seeds; the lead probe read 90% on seed 20261213), gated at the baseline step, STOP on a BASE below 50%
- L17: none: David reviews before merge
- L18: shipped default: P1 is unconditional; the retrained set is the harness default with a flag for the shipped set
- L22: the 3-hour training limit in working rule 3 is a budget, not a rail: it stops before training starts, from the measured time per game, and training logs per game to `artifacts/ps5/t1_training/`
- L30: no lead receipt holds the BASE traces; they are bound by reproduction (baseline step, pinned 2ac8a88 copy). The PLAN hash is recorded in `artifacts/ps5/lead/plan.sha256` (line 1)
- L34: seat Codex; no GPU, ptrace or sockets needed (CPU training, headless matches) -> none staged for the lead
- L38: inherited pins: `tests/test_ps3.py:72` and `:273` drive `_apply_physics` with set speeds in the WALKING and RUNNING states and assert the rig phase follows distance; `tests/test_ps4.py:80` steps a fighter off an edge at speed 1. P1 changes only attack ticks, so all three stay green unchanged (TESTS), or STOP per working rule 5
- L40: default writes: your harness and wrapper write under `artifacts/ps5/` and `checkpoints/char_variety_ps5/`; `train_character_variety.py`'s `run_character_variety_experiment` defaults to `checkpoints/char_variety` (`:170`), so T1 calls `train_character` through your wrapper and saves to `checkpoints/char_variety_ps5/`; pytest runs with `-p no:cacheprovider` and `PYTHONDONTWRITEBYTECODE=1`; everything is inside the writable worktree
- L47: BASE TESTS `126 passed, 11 failed` is `artifacts/ps5/lead/base_tests.txt` (last line before rc); the two flakes passing alone 2 of 3 are `artifacts/ps5/lead/base_two_alone.txt`; the inputs (122 files) are `artifacts/ps5/lead/inputs_check.txt`. "All moves must pass" is P1's requirement on new code, not a BASE value. The 90% glide figure is the lead's 12-14 session probe with no receipt file, so the seat's baseline step measures it and GLIDE's bar is relative
- L56: slips and harness repairs as in working rule 5; the STOP list there is exhaustive
- L69: per-tick game state -> the pinned 2ac8a88 copy (P2, and P1's roll and dash rows); excluded from TESTS. Test outcomes -> BASE receipt `artifacts/ps5/lead/base_tests.txt` (TESTS); excluded from P2
- L75: no file moves; the policies' path changes only for PS5's harness. Readers of `checkpoints/char_variety` (lead grep): `train_character_variety.py`, `generate_matchup_matrix.py`, `generate_cycle3_report.py`, `generate_final_report.py`, `artifacts/ps3/tools/match.py`. The old path stays readable and unchanged, so none needs an edit
- L124: timing assertions in TESTS's suite: lead grep `grep -n -E "perf_counter|monotonic\(\)|time\.time\(\)|timeout=" tests/*.py test_characters.py test_effects_comprehensive.py test_visual_effects.py` -> 2 lines (`test_characters.py:150`, `:164`, an elapsed print). BASE load 22 at the lead's run; 3 BASE runs of the two flaky rows (2 pass). Rule: re-run alone up to 2 times for those two rows (TESTS); no other exception
- L149: n/a (no bar is justified by a quoted measured value: T2 and T3 compare against the shipped policies measured by the seat on the same game and seeds)
- L174: PS4's harness reads the shipped char_variety policies on Battlefield seeds 20261213-20261233 -> 21 traces (`artifacts/ps4/final/`, PS4 F3-F5 readings). The new cases (another checkpoint folder, the friction fix) are a path argument and a game-code change; the baseline step re-runs the copied harness on the shipped set before any edit
- L179: gitignored test inputs: provisioned from `WorkTree/sff_wt_ps2` by copy and checked (122 files, aggregate sha256 4752167f…, equal in ps2, ps5pt and ps5g: `artifacts/ps5/lead/inputs_check.txt`); expected missing-receipt failures: none

## House rules
- No deletes: never rm, rmdir, unlink, git rm, git clean, truncate or shred anything. To retire a file, leave it and
  list it in the report.
- No git commands; the lead commits. No subagents. Do not idle on monitors.
- Never walk `/`, `/mnt` or `/mnt/Shared`; search only inside this worktree.
- Report honestly: a check that fails is RED with its numbers, never rounded into a pass.

## Done
Your final message gives, verbatim: the P1, P2, GLIDE, T1-T4, DEFAULT, TESTS and PLAN gate lines with their numbers
(baseline -> final), the T2 and T3 tables, the training wall time, the new policies' sha256s, the CHANGELOG entry, and
`PS5_PT DONE` or `PS5_PT BLOCKED: <reason>`.
