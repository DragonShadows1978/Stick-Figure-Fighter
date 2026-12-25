# PLAN PS3 — animation that looks good

IMMUTABLE. Only David edits this plan. A seat or lead that needs it changed stops and says so.

## Goal (David, 2026-12-13, verbatim)
"I'd like the fidelity of the procgen art in Stick Figure Fighter to increase... If you know what I mean. I'd like a
video clip of the current animations and a more detailed animation sent my way..."

After seeing the current clips: "Both of those Clips... Honestly... Look like ASS... the framerate is good... But the
animation looks like total garbage."

## What is wrong today (lead diagnosis, 2026-12-13)
On the seeded 60-second AI-vs-AI match (`ps1` 74ac8aa):
- Poses snap. Each fighter changes state about 300-360 times a minute (median state 2-3 ticks; attacks separated by
  1-tick idle or walk states), and the drawn pose jumps to the new move's pose in one frame.
- Poses are wrong between the baked frames. PS1 blends 8 baked frames per move; against the reference rig only 108
  of 864 sampled phases are within 0.01 rig units, worst 68 rig units (PS2 BASE reading,
  `artifacts/ps2/baseline/r1_parity.json`).
- Turns are instant: the figure mirrors in one frame (76 and 55 times a minute).
- Flashes strobe and hits jitter: invincibility switches the figure on and off every 4 frames (`renderer.py:1479`),
  and during hit freeze the figure jumps between +3 and -3 px every frame (`renderer.py:1506`).
- Figures are uniform sticks with no weight or depth.

## Done means: motion
- M1 Rig poses: within a move, the pose comes from the reference rig (`Full_Assets/rig.js`, `animations.js`) through
  the Python port `fighter_rig.py`, sampled at each tick's phase. The port matches `rig.js` run under `node` within
  0.01 rig units for all 12 moves at 72 times each.
- M2 No pops: when the state or move changes, the drawn pose blends from the last drawn pose to the new move over a
  short window (at most 8 frames), and a state that lasts one or two ticks does not restart a move. Measured on the
  seeded match as each joint's step between consecutive drawn frames, relative to the pelvis, in rig units: the
  largest step is no larger than the largest per-tick step inside the rig's own tracks played at the game's timing.
- M3 Turns: a facing change turns over at least 3 frames; no instant mirror.
- M4 No strobing or jitter: flashes fade in and out (a fighter's tint or opacity changes by at most a quarter of its
  full range per frame), and the hit-freeze shake moves the figure by at most 3 px per frame.
- M5 Feet: walk and run cycles advance with the ground distance travelled, so feet do not slide.
- M6 Same game: gameplay rules, physics, hitboxes, damage, timers and the AI's observation/action interface are
  unchanged. A seeded headless match gives the same per-tick fighter-state trace as `ps1`.

## Done means: detail
- D1 Fighters are drawn from the rig's pose with more detail than the 8-frame sprites: anti-aliased tapered limbs with
  joint caps, a darker outline in each palette's colours, a contact shadow on the ground, the rig's own squash and
  stretch, and a smear on fast strikes drawn from the previous frame's pose. Feet stay on the ground line and facing
  is correct.
- D2 The new renderer is on by default. The PS1 sprite renderer and the procedural line renderer stay available
  behind flags.
- D3 Smoothness holds: present interval p50 16.7 ms +/- 1 ms, p99 <= 20 ms, at most 1% of frames over 33.3 ms, on
  PS1's harness, seed and window size, on display `:2`.
- D4 Clips: the same 60-second seeded match as the current clips, and a move reel (every mapped move for each of the 4
  palettes, at normal speed and at quarter speed), each recorded from the game on `:2`.
- Acceptance of the look is David's: the clips and before/after sheets go to him.

## Constraints
- Python with numpy and ctypes calls to system libraries (X11, cairo, librsvg) only. No game engines or frameworks
  and no new compiled code. `node` only as the M1 reference; `ffmpeg` only to encode the D4 clips.
- No lowering of resolution, frame rate target, or visual features to meet D3.
- All existing tests stay green; new behaviour gets tests.
- The trained checkpoints load and play.
- Display `:2` only, never `:0`.

## Does not cover
How the AI plays (its attack spam and turnarounds are the trained policy's; training is out of scope); gameplay,
physics or balance; new characters, moves or keyframes; the arenas, HUD and hit effects outside the fighters; the
unused palettes (ghost, void); audio; menu layout; the `claude/focused-noether-y9rs8w` theme branch; packaging;
merging `ps1`, `ps2` or `ps3` into main.
