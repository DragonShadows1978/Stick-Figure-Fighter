# PS5 ruling R1: T3 restated after the glide fix (David, 2026-12-14)

David's ruling on `docs/PLAN_PS5_WALK.md`. The plan file is unchanged (sha256
`8b0f1bcbb450471668c405064dcf93b1f544ed322657773879d9187e9aebace9`). This ruling replaces its T3 line (plan lines
50-51) and adds one shipping condition. Like the plan, only David edits it.

## Why
PS5_PT found that the glide fix alone removed every walk-off. On the 21 seeded matches the shipped policies went from
70 walk-offs and 106 stocks lost to 0 and 0, and every match ran to the timer. So T3 ("fewer with the retrained
policies than with the shipped ones") could not be met. The lead asked David via Ember
(`20261214-162719_System-Claude_ps5-retrain-after-glide-fix.md`).

## The question's options, verbatim
"A) Retrain. The walk-off line becomes "no more walk-offs than today's AI (0)". The new AI ships only if it beats
random at least as often as today's.
B) Don't retrain. Ship the glide fix with today's AI: no walk-offs, but no knockouts."

## David's answer (Discord via Ember, 2026-12-14 21:40:32 UTC, verbatim)
"A we can re-train"

## In force from this ruling
- T3 (replaces plan lines 50-51): on PS4's 21 seeded matches on the fixed game, stock losses without a hit (PS4 F5's
  count) with the retrained policies are no more than with the shipped policies (0 when this ruling was made).
- Shipping condition: the retrained policies become the default only if T2 holds for each retrained character that has
  a shipped counterpart. Otherwise the shipped policies stay the default, and the result is reported.
- Everything else in the plan stands.
