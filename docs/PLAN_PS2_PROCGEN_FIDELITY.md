# PLAN PS2 — higher-fidelity procedural art

IMMUTABLE. Only David edits this plan. A seat or lead that needs it changed stops and says so.

## Goal (David, 2026-12-13, verbatim)
"I'd like the fidelity of the procgen art in Stick Figure Fighter to increase... If you know what I mean. I'd like a
video clip of the current animations and a more detailed animation sent my way..."

## Starting point
Branch `ps2` from `ps1` (74ac8aa, PS1: Full_Assets art on by default, not yet merged to main). Today the fighters are
drawn from 8 pre-baked SVG frames per move (`sprite_system.py`), blended bone by bone between neighbouring frames on
the game's state timers. The art reference
is procedural: `Full_Assets/rig.js` is a forward-kinematic skeleton (`solvePose`, `renderFigureSVG`, `lerpPose`,
`sampleTrack`) and `Full_Assets/animations.js` holds keyframe tracks for 12 moves. The current clips (60-second
seeded AI-vs-AI match, sprite art and `--procedural` line art) were sent to David on 2026-12-13.

## Done means: the rig drives the fighters
- R1 Rig port: the fighters' skeleton comes from a Python port of `rig.js` (`solvePose`, `lerpPose`, `sampleTrack`)
  and the tracks in `animations.js`. For every move, at its 8 reference sample times and at 64 further evenly spaced
  times, every joint position equals the one `rig.js` gives when run under `node`, within 0.01 rig units.
- R2 Every displayed frame is the rig's own pose: the move phase of each fighter is computed each tick from the same
  game timers as today and sampled from the track continuously (not blended between baked frames), so the drawn
  skeleton equals the R1 pose for that phase and a pose is never held for more than one displayed frame while the
  track is moving. Moves the game maps today (PS1's 44 move x palette pairs) all play through the rig.
- R3 Same game: gameplay rules, physics, hitboxes, damage, timers and the AI's observation/action interface are
  unchanged. A seeded headless match gives the same per-tick fighter-state trace as `ps1`.

## Done means: more detail
- D1 Fighters are drawn from the rig's pose with more detail than the 8-frame sprites: anti-aliased tapered limbs with
  joint caps, a darker outline in each palette's colours, a contact shadow on the ground, the rig's own squash and
  stretch, and a smear on fast strikes drawn from the previous tick's pose. Feet stay on the ground line and facing
  is correct when flipped.
- D2 The rig renderer is on by default. The PS1 sprite renderer and the procedural line renderer stay available behind
  flags.
- D3 Smoothness holds with the new art on: present interval p50 16.7 ms +/- 1 ms, p99 <= 20 ms, at most 1% of frames
  over 33.3 ms, on PS1's harness, seed and window size, on display `:2`.
- D4 Clips: the same 60-second seeded match as the current clips, and a move reel (every mapped move for each of the 4
  palettes, at normal speed and at quarter speed), each recorded from the game on `:2`.
- Acceptance of the look is David's: the clips and before/after sheets go to him.

## Constraints
- Python with numpy and ctypes calls to system libraries (X11, cairo, librsvg) only. No game engines or frameworks
  and no new compiled code. `node` only as the R1 reference; `ffmpeg` only to encode the D4 clips.
- No lowering of resolution, frame rate target, or visual features to meet D3.
- All existing tests stay green; new behaviour gets tests.
- The trained checkpoints load and play.
- Display `:2` only, never `:0`.

## Does not cover
Gameplay, physics or balance; AI training; new characters, moves or keyframes; the arenas, HUD and hit effects
outside the fighters; the unused palettes (ghost, void); audio; menu layout; the `claude/focused-noether-y9rs8w` theme
branch; packaging; merging `ps1` or `ps2` into main.
