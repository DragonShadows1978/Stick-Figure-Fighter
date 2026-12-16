# ORDER PS5_G_A1 — one PS5_G test re-based on the fixed physics (lead error: parallel orders)

Follows: PS5_G_STICK_SKELETON_WALK.md
ID reuse: PS5_PT, PS5_G, PS5_I and their amendments are orders under the one plan PS5

YOUR WRITABLE TARGET is `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps2` (branch `ps2`). Only
`tests/test_ps5_walk.py`'s function `test_attack_from_a_walk_keeps_the_rig_above_the_pelvis_and_steps` (:157-178) may
change. Scratch and receipts go in `/tmp/ps5ga1/`. Everything else is read-only.

**Case.** PS5_I stopped at TESTS on `tests/test_ps5_walk.py::test_attack_from_a_walk_keeps_the_rig_above_the_pelvis_and_steps`,
which reads `assert travel > 40` and got 18.63, the same alone (`artifacts/ps5_final/tests/diagnostic_alone_test_attack_from_a_walk.txt`).
PS5_G wrote the test on the old physics, where a forward tilt from a walk carried RUSH about 88 px. The plan's P1
(merged at 72903dc) makes that speed decay by `CONFIG.friction` each tick, so the travel is now bounded by
`walk_speed * f / (1 - f)` (about 22.7 px for RUSH). The two orders ran in parallel and the lead did not check PS5_G's
tests against P1: a lead error.

## Required
1. **Travel.** Replace `assert travel > 40` with a bar derived from the fixed physics, read from the game's own
   values (`CONFIG.friction`, RUSH's `stats.walk_speed`), never typed: `0 < travel <= walk_speed * f / (1 - f) + 1`.
2. **Steps.** Keep `assert lifts >= 1` if it holds on the fixed physics. If it does not, replace it with the plan's W2
   rule for this case: while the body travels during the attack, a foot is planted on every frame, and each planted
   foot drifts at most 1 px. Your report says which branch held and why (the gait's step-trigger distance in
   `gait_tuning.py` against the travel).
3. **The rig assertions above the pelvis, and `checked >= 10`, stay exactly as written.**

## Gates
- G0: on ps2 as it stands, the function fails with `18.63... > 40` (`/tmp/ps5ga1/g0.txt`).
- G1: `DISPLAY=:2 python3 -m pytest -q -p no:cacheprovider tests/test_ps5_walk.py tests/test_ps5_pt.py`, twice:
  0 failed.
- G2: `git diff --stat HEAD` (HEAD = the commit carrying this order, unchanged during the run) shows only `tests/test_ps5_walk.py`, and the diff touches only that function.
- G3: `~/.claude/scripts/order-lint --lessons-mode enforce orders/PS5_G_A1.md` exits 0.

## Mechanism & scope
- Measures: whether the walk test checks the walk on the fixed physics rather than the removed glide.
- Mechanism doc: docs/PLAN_PS5_WALK.md
- Exercises: one test function on the merged ps2 game.
- Does not cover: gait code (unchanged); the other PS5 tests.
- Required evidence: sha256 of the test file before and after; G0-G3 receipts with exit codes; the full diff.
- Operand census: the one function named above. The lead's re-read of PS5_G's other tests for physics pins found no
  other bar on attack travel (`grep -n "travel" tests/test_ps5_walk.py`: :97 is a walking-travel bar, passing on the merged game in PS5_I's run; :173 is this case).
- Baseline isolation: G0 on ps2 as it stands.
- Forbidden configuration: a typed number in place of the physics-derived bar; editing gait code, other tests or
  game code; skip, xfail or deselect.

## House rules
No deletes (leave and list). No git except read-only `git diff`. No subagents. No formatters. Display `:2` only. Never
walk `/` or `/mnt`; never read `~/.claude/projects/`, `*.key` files or anything named RCFT. If the Bash write guard
blocks a redirect, write receipts with the Write tool and say so.

## Done
Your final message gives, verbatim: the sha256s before and after; G0-G3 with summary lines and exit codes; which
branch of Required 2 held and why; the full diff; a CHANGELOG.md entry; numbered deviations; and `PS5_G_A1 DONE` or
`PS5_G_A1 BLOCKED: <reason>`.

## Registration checklist
- L01: G0/G1 run `python3 -m pytest` (present); the test reads `CONFIG.friction` from game_engine.py and RUSH's stats from characters.py (present); G3 runs `~/.claude/scripts/order-lint` (present)
- L16: cheapest passes: a typed lower number (Forbidden configuration); deleting the step check (Required 2 keeps it or replaces it with W2's rule)
- L16 calibration: n/a (no visual or experiential objective)
- L34: seat Claude Agent-tool subagent (sonnet55-high); X11 `:2` reachable; no GPU -> none staged for the lead
- L56: (a) slips: record under Deviations, re-run into a fresh path, continue. STOP list (exhaustive): G0 not reproducing; Required 2 holding in neither branch (the gait would need a code change: report it)
- L06: n/a (`checked >= 10` is an existing assertion kept as written; this order sets no new count threshold)
- L64: the gates run the two PS5 test files on `:2` inside the worktree; none reads `~/.claude/projects/`, `*.key` or RCFT files
- L80: G2 diffs against HEAD, the commit carrying this order; nothing moves ps2 during the run (the lead holds it)
- L139: n/a (no planted control; G0 is the real failing case on ps2)
- L127: Claude seat: the final message is the report
