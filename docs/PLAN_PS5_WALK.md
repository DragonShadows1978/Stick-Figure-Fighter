# PLAN PS5 — fighters that walk like stick skeletons

IMMUTABLE. Only David edits this plan. A seat or lead that needs it changed stops and says so.

## Goal (David, verbatim)
2026-12-14, after the PS4 clip: "The models don't "walk" They just glide... It's disconcerting"

2026-12-14, answering the lead's options (1 fix the slide in the game, or 2 hide it in the animation; A retrain the
AI, B a hand-coded edge guard, or C leave it):
"Yes, we can retrain that's not a problem

I don't know what the graphics card is currently being used for, but that would be interesting. Either way I really
want to get the animation on the walking on the stick. Figure fighters to be far more smooth and animated.

Right now, they just kinda float and just kinda it doesn't look very realistic as real realistic as one can be while
being a stick figure. It's really hard to explain.

Instead of having a skeletal structure like a regular skeleton, it should just be sticks, but should still have the
physicality of the stick figure of a skeleton type movement. Do you know what I'm saying?"

The lead reads this as A (retrain), together with 1 (fix the slide in the game; retraining is what 1 needed), plus a
new walk: sticks, not bones, that move with a skeleton's weight and joints.

## What is wrong today (lead diagnosis, 2026-12-14, branch `ps2` 01ae1be)
- Attacks carry walking speed. During an attack the game skips its ground movement step, and that step is the only
  place floor friction (`CONFIG.friction` 0.85 per tick, `game_engine.py:1011`) applies. A forward tilt at RUSH's walk
  speed (4 px a tick, 22 ticks) slides about 88 px while the legs hold a planted attack pose.
- On the seeded match (lead probe, 12-14), 90% of on-ground travel happens during attacks: forward tilt 48%, up tilt
  21%, jab 13%, down tilt 8%. Idle sliding is 5%, and walking only 2.5%. PS3's "feet don't slide" (M5) was measured
  only in the WALKING state, which is 112 of 7,200 fighter-frames.
- The shipped AI policies (`checkpoints/char_variety`) were trained before the PS4 floor fix. On the PS4 game, stock
  losses without a hit (walk-offs) rose from 2 to 70 of 106.
- Walking starts and stops in one tick (`game_engine.py:991-1013` sets the full walk speed), and the drawn walk is the
  rig's cycle with no weight: the lead's reading of David's "float". The seat measures the current walk before
  changing it.

## Done means: the game
- P1 No glide: a fighter on the ground loses carried horizontal speed to the same floor friction every tick, attacks
  included. Moves that set their own speed (the roll at `game_engine.py:1139`, the dash attack at `:1272`) keep it.
- P2 Nothing else moves: rules, attacks, hitboxes, damage, knockback, jumps, landing, the PS4 floor, blast zones,
  timers and the AI's observation/action interface are unchanged. Measured on seeded headless matches: per-tick
  traces are identical to `ps2` up to the first tick at which a grounded fighter in an attack has carried speed.

## Done means: the AI
- T1 Retrained: the character policies the game ships (`checkpoints/char_variety`) are retrained by the recipe that
  produced them (`train_character_variety.py`), on the fixed game (PS4 floor plus P1). The new policies ship as the
  default; the old ones stay on disk.
- T2 They still fight: against the random policy on the fixed game, each retrained policy wins at least as often as
  the shipped policy does on the same game and seeds.
- T3 Fewer walk-offs: on PS4's 21 seeded matches, stock losses without a hit (PS4 F5's count) are fewer with the
  retrained policies than with the shipped ones on the same fixed game.
- T4 Reported, no bar: the share of on-ground travel while walking or running, and head-to-head results of retrained
  against shipped policies.
- Training runs on the CPU, or on the GPU only through `forge-gpu-run` and its queue. It never takes the GPU from a
  run that holds it.

## Done means: the walk
- W1 Sticks on a skeleton: fighters are drawn as sticks (tapered lines with joint caps, as PS3 D1), with no bone or
  skull art, on an articulated body: pelvis, spine, neck and head; thigh and shin per leg; upper arm and forearm per
  arm. Knees and elbows bend only the natural way.
- W2 Planted feet: whenever a fighter is on the ground and its body travels (walking, running, starting, stopping,
  turning, or carried speed after an attack), the legs step. A foot in contact stays fixed on the ground while the
  other swings to its next plant, and stride length and cadence follow speed. Measured on the seeded match: while a
  foot is planted it drifts at most 1 px, and at least 95% of on-ground travel happens with a foot planted.
- W3 Weight: the pelvis rises and falls as it passes over the planted foot, the stance knee gives on contact, the
  arms swing opposite the legs, and the torso leans into speed changes. Measured and reported per character and speed
  (pelvis bob, knee range, arm-leg phase, lean). The bar is David's look.
- W4 Starts, stops and turns take steps: starting to walk shifts weight first, stopping takes a settling step, and a
  turn plants and pivots (PS3 M3 kept: no instant mirror).
- W5 Attacks keep their rig poses (PS3 M1) from the pelvis up. Their legs follow W2 while the body travels.
- W6 Smoothness holds: PS3 D3's bars (present interval p50 16.7 ms +/- 1 ms, p99 <= 20 ms, at most 1% of frames over
  33.3 ms) on PS1's harness, seed and window size, on `:2`.
- W7 Clips for David, each Current and Proposed:
  - the seeded 60-second match;
  - a walk reel: each character walking, running, starting, stopping, turning and coming out of an attack, at normal
    and quarter speed.
  Acceptance of the look is David's.

## Constraints
- Python with numpy and ctypes calls to system libraries, as PS3. No game engines or frameworks, no new compiled code.
- The PS3 renderer and the older renderers stay available behind flags.
- All existing tests stay green; new behaviour gets tests. Old checkpoints still load and play.
- Display `:2` only, never `:0`.

## Does not cover
New moves, characters or stages; balance beyond retraining; changing the AI's network, observations or actions;
walking physics beyond P1 (walk speed still starts and stops in one tick; the walk shows the weight); audio; menus;
merging `ps1`, `ps2` or later branches into main (David's call).
