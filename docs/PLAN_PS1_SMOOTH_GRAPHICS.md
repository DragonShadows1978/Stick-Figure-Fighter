# PLAN PS1 — smoother gameplay, better graphics

IMMUTABLE. Only David edits this plan. A seat or lead that needs it changed stops and says so.

## Goal (David, 2026-12-13, verbatim)
"I want to make the gameplay smoother, and I want to make it better in graphics."

## Starting point
Branch `ps1` from `wip-sprites-0419` (84af14a): GitHub main 193102f plus the April work in the local checkout (the
sprite system and the `Full_Assets` art reference: 6 palettes x 12 moves x 8 frames of SVG sprites, `rig.js`,
`animations.js`, `arenas.js`, `Stick Figure Fighter.html`).

## Done means: smoother
Measured on a scripted 60-second AI-vs-AI match (fixed seed, default stage, two fighters, the game's default window
size) on display `:2`. The harness times real frame presents (wall clock between successive presents), not the
game's own counter.
- S1 pacing: present interval p50 16.7 ms +/- 1 ms, p99 <= 20 ms, and at most 1% of frames over 33.3 ms.
- S2 same game: gameplay rules, physics constants, hitboxes, damage, and the trained AI's observation/action
  interface are unchanged. A seeded headless match gives the same per-tick fighter-state trace before and after.
- S3 motion: no visible stutter in movement or animation; shown by a frame-by-frame strip of a run and a jump.
- S4 input: a key press acts on the next simulation tick, no later than it does today.

## Done means: better graphics
- G1 Fighters, arenas and hit effects are drawn in the style of the `Full_Assets` art reference, on by default. The
  procedural line renderer stays available behind a flag.
- G2 Every move the game shows, for every palette the game uses, renders in game. Today that is 4 palettes (rush,
  zone, pyre, ivy) x 8 moves (idle, run, jump, jab, roundhouse, hit, block, stance) = 32 pairs; game states newly
  mapped to reference moves join the set. A side-by-side sheet shows each in-game frame next to its reference frame:
  no blank or missing frames, feet on the ground line, correct facing when flipped.
- G3 The arena(s) render to match `arenas.js`.
- G4 S1 still holds with the new graphics on.
- Acceptance of the look is David's: before/after sheets and a short capture go to him.

## Constraints
- Python with numpy and ctypes calls to system libraries (X11, cairo, librsvg) only. No game engines or frameworks
  and no new compiled code.
- No lowering of resolution, frame rate target, or visual features to meet S1.
- All existing tests stay green; new behaviour gets tests.
- The trained checkpoints load and play.
- Display `:2` only, never `:0`.

## Does not cover
AI training, new characters or moves, the unused palettes (ghost, void), balance, audio, menu layout, the
`claude/focused-noether-y9rs8w` theme branch, packaging.
