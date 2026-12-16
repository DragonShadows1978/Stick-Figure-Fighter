# ORDER PS5_PT_A1 — retrain under David's T3 ruling (persistent mode)

Follows: PS5_PT_NO_GLIDE_RETRAIN.md
ID reuse: PS5_PT, PS5_PT_A1 and PS5_G are parallel orders under the one plan PS5

YOUR WRITABLE TARGET is this worktree, `/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps5pt` (branch `ps5pt`) —
edits, test runs, training runs and captures here are AUTHORIZED. Everything outside it is read-only.

Your PS5_PT run stopped correctly at T3: the shipped policies lose 0 stocks on the fixed game. David has ruled. Read
`docs/PLAN_PS5_RULING_T3.md` (sha256 in the Gates below) before anything else. Its T3 replaces plan lines 50-51, and it
adds a shipping condition. The plan file itself is unchanged and still immutable.

Continue PS5_PT from where it stopped. Your P1 and P2 work, its tests and your `artifacts/ps5/` receipts stay as they
are and count. Every PS5_PT gate, rule and boundary holds except as changed here.

## Changes
1. **T3 (ruling).** On the fixed game, over the 21 seeds, stock losses with no damage taken in the 180 ticks before
   (PS4 F5's rule) for the retrained RUSH and ZONE are no more than for the shipped RUSH and ZONE. That is 0 in your
   r1 reading (`artifacts/ps5/final/stock_audit.json`).
2. **T2 first on the shipped set.** Before training, measure the shipped policies' T2 on the fixed game (seeds 1-100
   against `RandomPolicy`). This is the bar.
3. **Shipping condition (ruling).** DEFAULT points PS5's harness at `checkpoints/char_variety_ps5/` only if T2 holds
   for FLEX, RUSH and ZONE. If T2 fails for any of them, the default stays the shipped set. The retrained policies
   still stay on disk and are reported. A T2 miss is then a reported result, not RED and not a STOP.
4. **T4 adds stocks lost.** Report stocks lost per fighter and per match, shipped vs retrained, on the 21 seeds (fixed
   game), and in the head-to-head.
5. **STOP list.** The T2/T3 STOP item in PS5_PT working rule 5 is replaced: a T3 miss after the recipe ran unchanged
   is a STOP (report the numbers). A T2 miss is handled by change 3. Every other STOP item stands, the 3-hour training
   budget included.

## Mechanism & scope
- Measures: T1-T4 and DEFAULT under the ruling; P1, P2, GLIDE and TESTS as r1 left them (re-run TESTS once at the
  end).
- Mechanism doc: docs/PLAN_PS5_RULING_T3.md
- Exercises: as PS5_PT.
- Does not cover: as PS5_PT.
- Required evidence: as PS5_PT, plus `t2_shipped_fixed.json` and the T4 stocks-lost table.
- Operand census: as PS5_PT.
- Baseline isolation: r1's baseline and final receipts in `artifacts/ps5/`, and change 2's shipped T2 on the fixed
  game.
- Forbidden configuration: as PS5_PT, plus editing the ruling.

## Gates
- RULING: `sha256sum docs/PLAN_PS5_RULING_T3.md` equals
  `ab8d482247516f6a387ff14fad50284614a40a098f2eb9bb35059ec35067526f`.
- PLAN: as PS5_PT.
- T1-T4, DEFAULT and TESTS: as PS5_PT, with changes 1-4.

## Registration checklist
- L01: as PS5_PT (python3, pytest, sha256sum present; torch on the CPU; your harness and wrapper are new code)
- L16: cheapest passes: as PS5_PT; plus a retrained set that never moves (T3 0 by passivity): excluded by T2 against random under change 3, and by T4's stocks-lost and travel report; and a T2 miss shipped anyway: excluded by change 3 (default stays shipped)
- L16 calibration: references: r1's fixed-game readings (0 stocks lost, 0 walk-offs) are the T3 bar; change 2's shipped T2 on the fixed game is the T2 bar, measured before training
- L30: the RULING hash is recorded in this order (Gates) and by the lead in `artifacts/ps5/lead/ruling.sha256` (line 1); the PLAN hash in `artifacts/ps5/lead/plan.sha256` (line 1); the T3 bar of 0 is bound by r1's `artifacts/ps5/final/stock_audit.json` (fixed: losses 0, walkoffs 0)
- L40: default writes as PS5_PT's L40 answer: your harness and wrapper write under `artifacts/ps5/` and `checkpoints/char_variety_ps5/`; `train_character_variety.py`'s experiment runner defaults to `checkpoints/char_variety` (`:170`), so T1 calls `train_character` through your wrapper; everything is inside the writable worktree
- L56: slips and harness repairs as PS5_PT working rule 5, with change 5's STOP list
- L174: your r1 harness reads the shipped char_variety policies on the fixed game, seeds 20261213-20261233 -> 21 traces and the stock audit (`artifacts/ps5/final/stock_audit.json`: 151,200 observations, 0 losses). The new case (the retrained folder) is a path argument already exercised by r1's `--shipped` flag

## House rules
As PS5_PT: no deletes (leave and list), no git, no subagents, no monitor-idling, never walk `/` or `/mnt`, honest
RED.

## Done
As PS5_PT's Done, plus the T2 shipped-vs-retrained table on the fixed game, the T4 stocks-lost table and which policy
set is the default. End with `PS5_PT DONE` or `PS5_PT BLOCKED: <reason>`.
