# PLAN PS4 — a floor that behaves

IMMUTABLE. Only David edits this plan. A seat or lead that needs it changed stops and says so.

## Goal (David, 2026-12-14, verbatim, after the PS3 clips)
"The floor is inconsistent LOL... They walk off the edge, but don't fall until they get hit... Or just randomly fall.
LOL"

## What is wrong today (lead diagnosis, 2026-12-14, branch `ps2` 58d6505; `main` has the same code)
- `Fighter.grounded` is set when a fighter lands (`game_engine.py` `_check_platform_landing`) and cleared only by a
  hit (knockback), a jump or a respawn. Nothing clears it when the fighter walks past a platform's edge, and gravity
  applies only when it is clear (`_apply_physics`). So a fighter who walks off an edge stands on air until it is hit
  or jumps; to the viewer it then "randomly" falls.
- Fighters start the match with `grounded` set at y = 500, 10 px above the floor's standing height (main platform
  top 550 minus `FOOT_OFFSET` 40 = 510), and hover there until their first hit or jump.
- On the seeded 60-second PS1/PS3 match (trace `artifacts/ps3/final/trace.jsonl`): P1 is grounded with no platform
  under it for 830 ticks in 15 episodes, P2 for 326 ticks in 5 (one episode walks across the gap between the side
  platforms at their height), and both hover above the floor from tick 0 (539 and 70 ticks).

## Done means
- F1 Walking off falls: a grounded fighter whose hurtbox no longer overlaps the platform it stands on (the same
  horizontal test `_check_platform_landing` uses to land) stops being grounded on that tick and falls under the
  existing gravity: an idle or walking fighter enters the existing FALLING state, and a move in progress continues as
  the game already plays moves in the air. It then lands on whatever is below or reaches the blast zone as today. This holds at both edges of the main platform and of each of the three soft platforms.
- F2 Start on the floor: at match start each fighter stands with its feet on the main platform's surface.
- F3 No standing on air: a fighter is grounded only while a platform is under it (hurtbox overlap, feet on that
  platform's standing height). Measured on the seeded match and on further seeded AI-vs-AI matches.
- F4 Nothing else moves: rules, attacks, hitboxes, damage, knockback, jumps, landing, drop-through behaviour,
  blast zones, timers, the AI's observation/action interface and the renderer are unchanged. Measured against the
  current game started from the same standing height: per-tick traces are identical up to the first tick at which the
  current game holds a fighter grounded with no platform under it.
- F5 The AI still plays: the trained checkpoints load and play. Because the AI was trained with the bug, how often a
  fighter loses a stock without being hit (walking off) is counted before and after and reported; it has no bar.
- F6 Clip: the same seeded 60-second match with the fix, recorded from the game on `:2`, for David's look.

## Constraints
- Python and numpy only, as today. No game engines or frameworks, no new compiled code.
- All existing tests stay green; new behaviour gets tests.
- Display `:2` only, never `:0`.

## Does not cover
Retraining or changing the AI (its play style and any walk-offs it now makes are reported, not fixed); dropping
through soft platforms on down (the landing code intends it, but it is a new mechanic for the AI); ledge grabs or
edge teeter animations; new moves, stages or physics constants; the fighter art and animation (PS3); balance; audio;
menus; merging `ps1`, `ps2` or later branches into main.
